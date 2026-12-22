"""
research_price_paths.py

Research question
-----------------
Once a game starts, how far do Kalshi prices move away from their pregame
("opening") price, and does that movement look like fair game volatility or
like crowd overreaction that tends to snap back?

That decides whether a convergence strategy (enter when Kalshi disagrees with
the sharp line, exit when Kalshi comes back to it) can work at all.

Data
----
Kalshi keeps 1-minute candlesticks for finished games, free and without auth:
  live tier:       GET /series/{series}/markets/{ticker}/candlesticks
  historical tier: GET /historical/markets/{ticker}/candlesticks
(markets that settled more than ~3 months ago move to the historical tier).
Game start times come from the Kalshi ticker when it has an HHMM time, and
otherwise from ESPN's public scoreboard. Outcomes come from Kalshi's own
settled `result` field. No Odds API credits are used.

Price used: the bid/ask midpoint at each minute's close (minutes with a
missing side or a spread wider than MAX_SPREAD are skipped). Using minute
closes slightly understates how deep intra-minute dips went.

The core tests (sections 1-3 of the summary)
--------------------------------------------
1. Descriptive: how often does a team drop 3/5/10/15
   points below its opening price, how often does it never drop below at all,
   and how often do eventual WINNERS dip along the way.

2. Dip rate vs. a fair market. If prices were fair (no overreaction), the
   chance of ever touching level L from opening price p0 is at most
       (1 - p0) / (1 - L)
   It is exact for smooth paths and an upper bound when prices jump (a
   touchdown can skip past L). So real dip rates ABOVE this bound are strong
   evidence of overreaction; rates below it are inconclusive by themselves.

3. Snap-back test (the cleanest one). In a fair market, a team whose price
   first touches a dip level wins exactly as often as the price it touched
   at. So among games that touched each dip level we compare:
       actual win rate   vs.   average price at first touch
   Win rate higher than the touch price = dips overshoot and come back
   (buy-the-dip / convergence edge). Lower = momentum (dips keep going).
   We also report the hold-to-settlement P&L of buying at the ASK at first
   touch, which is what a real trade would have earned before fees.

Because each game has two mirrored markets (team A's dip is team B's rally),
favorites and underdogs are analysed as separate sets with one market per
game in each, so no game is double counted inside a set.

Optional: for signals already in data/scan_log.csv that carry a
kalshi_ticker, it checks whether Kalshi ever reached the book's fair price
after the scan, and compares selling there against holding to settlement.

Outputs (data/research/):
  market_summary.csv    one row per market (team contract) studied
  research_summary.md   all tables plus a plain-language read
  dip_rate_vs_fair.png, snapback.png, opening_calibration.png, example_paths.png,
  when_prices_move.png, comebacks.png, pregame_open_vs_start.png,
  comebacks_by_score.png, score_reaction.png
  debug.txt             counts of what was skipped and why
  Uploaded as an Actions artifact, not committed, to keep the repo small:
  paths.csv.gz          minute-by-minute mids
  pregame_points.csv, score_events.csv.gz

Section 4 checks whether the last pregame price is well calibrated, and
section 5 checks the scanner's own logged signals.

Preseason and exhibition games are excluded (ESPN season type; NFL games in
July/August when ESPN can't be matched).

Sections 6-8 (timing and comebacks): when in the game prices move, how often
a team that pulled ahead falls back to its opening price compared with a fair
market, and how often teams that reached 80/90/95/98 cents still lost.
Sections 9-11:
  9.  True opening price: hourly quotes from the moment Kalshi listed the game
      (market open_time) to the start. Is the first price worse calibrated
      than the last? Plus how the line moves between the two.
  10. Comebacks by score: ESPN play-by-play (score, game clock, and each
      play's real-world "wallclock" time) lined up with Kalshi minute prices.
      Trailing team's price at end of Q1/half/Q3/5 min left vs. how often
      trailing teams in that spot actually won.
  11. Score volatility: for every score change, the scoring team's price
      jump, whether teams then win as often as the new price says (outcome
      slope), and whether the price drifts back (follow-through slope).

Config via environment variables (the workflow sets these from its inputs):
  RESEARCH_SPORTS        default "nba,nhl,nfl"
  MAX_GAMES_PER_SPORT    default 500 (random sample, fixed seed)
  LOOKBACK_DAYS          default 450
  RESEARCH_END_DATE      YYYY-MM-DD, default today. Fixes the end of the
                         lookback window so a re-run studies the same games.
  RESEARCH_SEED          default 42
"""

import bisect
import csv
import gzip
import math
import os
import random
import re
import time
import traceback
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import requests

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from kalshi_client import KalshiClient  # noqa: E402

# ---------------------------------------------------------------- config

SERIES_TICKERS = {"nfl": "KXNFLGAME", "nba": "KXNBAGAME", "nhl": "KXNHLGAME"}
ESPN_PATHS = {"nfl": "football/nfl", "nba": "basketball/nba", "nhl": "hockey/nhl"}

SPORTS = [s.strip().lower() for s in os.environ.get("RESEARCH_SPORTS", "nba,nhl,nfl").split(",") if s.strip()]
MAX_GAMES_PER_SPORT = int(os.environ.get("MAX_GAMES_PER_SPORT", "500"))
LOOKBACK_DAYS = int(os.environ.get("LOOKBACK_DAYS", "450"))
SEED = int(os.environ.get("RESEARCH_SEED", "42"))
# Fixes the end of the lookback window so a re-run studies the same games.
# Blank = today. The published 3,475-game sample uses end date 2026-11-05
# with MAX_GAMES_PER_SPORT=2000.
END_DATE = os.environ.get("RESEARCH_END_DATE", "").strip()

PREGAME_MINUTES = 60          # look this far before start for the opening price
GAME_WINDOW_HOURS = {"nfl": 4.5, "nba": 3.5, "nhl": 3.5}
MAX_SPREAD = 0.10             # skip minutes with a wider bid/ask than this
MIN_INGAME_MINUTES = 30       # skip markets with too few usable in-game minutes
DIPS = [0.03, 0.05, 0.10, 0.15, 0.20]
NEVER_BELOW_TOL = 0.01        # "never went below open" allows a 1-cent wobble
EXCLUDED_SEASON_TYPES = {1, 4}           # ESPN: 1 = preseason, 4 = off-season/exhibition
CHECKPOINTS = [0.25, 0.50, 0.75]          # fractions of a typical game for the comeback tables
GAIN_BINS = [(0.10, 0.20), (0.20, 0.30), (0.30, 0.40), (0.40, 1.00)]
PAIR_SUM_MIN, PAIR_SUM_MAX = 0.90, 1.10  # both teams' opening prices must add to about $1
REQUEST_PAUSE = 0.12          # ~8 requests/sec, well under Kalshi's basic tier

ET = ZoneInfo("America/New_York")
MONTHS = {m: i for i, m in enumerate(
    ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"], start=1)}

# ESPN abbreviation -> the code Kalshi most likely uses. Matching only needs ONE
# of the two teams to line up (a team plays at most once a day), so a missing
# entry here rarely matters.
ESPN_TO_KALSHI = {
    "nba": {"GS": "GSW", "NY": "NYK", "SA": "SAS", "NO": "NOP", "UTAH": "UTA", "WSH": "WAS"},
    "nhl": {"NJ": "NJD", "SJ": "SJS", "TB": "TBL", "LA": "LAK", "UTAH": "UTA"},
    "nfl": {"WSH": "WAS"},
}

OUT_DIR = Path(__file__).parent / "data" / "research"
LOG_PATH = Path(__file__).parent / "data" / "scan_log.csv"

debug = []


def log(msg):
    print(msg, flush=True)
    debug.append(msg)


# ---------------------------------------------------------------- API helpers

kalshi = KalshiClient()
http = requests.Session()


def kget(path, params=None):
    """Kalshi GET with pacing. Returns None on 404/400 so callers can fall back
    from the live tier to the historical tier."""
    time.sleep(REQUEST_PAUSE)
    try:
        return kalshi._get(path, params=params)
    except requests.HTTPError as e:
        code = e.response.status_code if e.response is not None else None
        if code in (400, 404):
            return None
        raise


def paginate(path, params, key):
    out, cursor = [], None
    while True:
        p = dict(params)
        if cursor:
            p["cursor"] = cursor
        data = kget(path, p)
        if not data:
            break
        out.extend(data.get(key, []) or [])
        cursor = data.get("cursor")
        if not cursor:
            break
    return out


def dollars(obj, key):
    """Price in dollars from a candle sub-object, or None.

    Kalshi is inconsistent here, confirmed against real data (Nov 2026):
    the live tier returns '<key>_dollars' strings, but the historical tier
    returns DOLLARS under the plain '<key>' field (e.g. close: "0.2400"),
    which an earlier version of this script divided by 100 by mistake.
    Rule: a '_dollars' field is dollars; a plain field is dollars if it has a
    decimal point (string) or a fractional value (float), and cents only if
    it is a whole number (e.g. 24)."""
    if not obj:
        return None
    v = obj.get(f"{key}_dollars")
    if v not in (None, ""):
        return float(v)
    v = obj.get(key)
    if v is None or v == "":
        return None
    if isinstance(v, str):
        return float(v) if "." in v else float(v) / 100.0
    if isinstance(v, float) and not v.is_integer():
        return v
    return float(v) / 100.0


# ---------------------------------------------------------------- tickers & start times

TICKER_RE = re.compile(r"^(\d{2})([A-Z]{3})(\d{2})(\d{4})?([A-Z]+)$")


def parse_event_segment(event_ticker):
    """'KXNBAGAME-26OCT20BOSDET' -> (date, 'HHMM' or None, 'BOSDET')."""
    seg = event_ticker.split("-", 1)[1] if "-" in event_ticker else event_ticker
    m = TICKER_RE.match(seg)
    if not m or m.group(2) not in MONTHS:
        return None
    yy, mon, dd, hhmm, teams = m.groups()
    try:
        d = date(2000 + int(yy), MONTHS[mon], int(dd))
    except ValueError:
        return None
    return d, hhmm, teams


_espn_cache = {}


def espn_games(sport, d):
    key = (sport, d)
    if key in _espn_cache:
        return _espn_cache[key]
    games = []
    try:
        resp = http.get(f"https://site.api.espn.com/apis/site/v2/sports/{ESPN_PATHS[sport]}/scoreboard",
                        params={"dates": d.strftime("%Y%m%d")}, timeout=15)
        resp.raise_for_status()
        for ev in resp.json().get("events", []):
            comp = (ev.get("competitions") or [{}])[0]
            abbrs = set()
            for c in comp.get("competitors", []):
                a = ((c.get("team") or {}).get("abbreviation") or "").upper()
                if a:
                    abbrs.add(ESPN_TO_KALSHI.get(sport, {}).get(a, a))
                    abbrs.add(a)
            start = ev.get("date")
            stype = (ev.get("season") or {}).get("type")
            if start:
                games.append({"id": ev.get("id"), "abbrs": abbrs, "season_type": stype,
                              "start": datetime.fromisoformat(start.replace("Z", "+00:00"))})
    except Exception as e:
        log(f"[{sport}] ESPN scoreboard {d} failed: {e}")
    _espn_cache[key] = games
    return games


def resolve_start(sport, event_ticker, team_codes):
    """Returns (start_utc, source, espn_id, espn_season_type), or
    (None, reason, None, None). ESPN season types: 1 preseason, 2 regular,
    3 postseason, 4 off-season (e.g. all-star), 5 play-in."""
    parsed = parse_event_segment(event_ticker)
    if not parsed:
        return None, "ticker_unparsed", None, None
    d, hhmm, _ = parsed
    espn_id, stype = None, None
    hits = [g for g in espn_games(sport, d) if g["abbrs"] & set(team_codes)]
    if len(hits) == 1:
        espn_id, stype = hits[0]["id"], hits[0]["season_type"]
    if hhmm:
        local = datetime(d.year, d.month, d.day, int(hhmm[:2]), int(hhmm[2:]), tzinfo=ET)
        return local.astimezone(timezone.utc), "ticker", espn_id, stype
    if len(hits) == 1:
        return hits[0]["start"], "espn", espn_id, stype
    return None, ("espn_ambiguous" if hits else "espn_no_match"), None, None


def is_exhibition(sport, event_ticker, stype):
    """Preseason / exhibition games are excluded: starters barely play, so
    prices behave differently. ESPN's season type decides when the game was
    matched; for an unmatched NFL game, July/August means preseason."""
    if stype in EXCLUDED_SEASON_TYPES:
        return True
    if stype is None and sport == "nfl":
        parsed = parse_event_segment(event_ticker)
        return bool(parsed and parsed[0].month in (7, 8))
    return False


# ---------------------------------------------------------------- data collection

def sample_events(sport, series):
    events = paginate("/events", {"series_ticker": series, "status": "settled", "limit": 200}, "events")
    today = date.fromisoformat(END_DATE) if END_DATE else datetime.now(timezone.utc).date()
    keep = []
    for ev in events:
        t = ev.get("event_ticker", "")
        p = parse_event_segment(t)
        if p and today - timedelta(days=LOOKBACK_DAYS) <= p[0] < today:
            keep.append(t)
    keep = sorted(set(keep))
    rng = random.Random(f"{SEED}-{sport}")
    sampled = keep if len(keep) <= MAX_GAMES_PER_SPORT else rng.sample(keep, MAX_GAMES_PER_SPORT)
    log(f"[{sport}] {len(events)} settled events listed, {len(keep)} in lookback window, sampling {len(sampled)}")
    return sorted(sampled)


def event_markets(event_ticker):
    data = kget("/markets", {"event_ticker": event_ticker, "limit": 100})
    mk = (data or {}).get("markets") or []
    if not mk:
        data = kget("/historical/markets", {"event_ticker": event_ticker, "limit": 100})
        mk = (data or {}).get("markets") or []
    return mk


_raw_logged = set()


def _log_raw(tier, cs):
    if cs and tier not in _raw_logged:
        _raw_logged.add(tier)
        mid = cs[len(cs) // 2]
        log(f"raw {tier} candle sample: yes_bid={mid.get('yes_bid')} yes_ask={mid.get('yes_ask')}")


def candles(series, ticker, start_ts, end_ts, period=1):
    params = {"start_ts": start_ts, "end_ts": end_ts, "period_interval": period,
              "include_latest_before_start": "true"}
    data = kget(f"/series/{series}/markets/{ticker}/candlesticks", params)
    cs = (data or {}).get("candlesticks") or []
    if cs:
        _log_raw("live", cs)
        return cs
    data = kget(f"/historical/markets/{ticker}/candlesticks", params)
    cs = (data or {}).get("candlesticks") or []
    _log_raw("historical", cs)
    return cs


def to_path(cs, max_spread=MAX_SPREAD):
    """[(ts, mid, bid, ask)] for candles with a usable two-sided quote."""
    out = []
    for c in cs:
        ts = c.get("end_period_ts")
        bid = dollars(c.get("yes_bid"), "close")
        ask = dollars(c.get("yes_ask"), "close")
        if ts is None or bid is None or ask is None:
            continue
        if bid <= 0 or ask >= 1 or ask < bid or ask - bid > max_spread:
            continue
        out.append((int(ts), (bid + ask) / 2, bid, ask))
    out.sort()
    return out


def summarize(path, start_ts):
    pre = [p for p in path if start_ts - PREGAME_MINUTES * 60 <= p[0] <= start_ts]
    game = [p for p in path if p[0] > start_ts]
    if not pre:
        return None, "no_pregame_quote"
    if len(game) < MIN_INGAME_MINUTES:
        return None, "thin_ingame"
    p0 = pre[-1][1]
    mids = [g[1] for g in game]
    row = {
        "p0": round(p0, 4),
        "open_spread": round(pre[-1][3] - pre[-1][2], 4),
        "p0_ask": round(pre[-1][3], 4),
        "n_ingame_min": len(game),
        "min_mid": round(min(mids), 4),
        "max_mid": round(max(mids), 4),
        "max_dip": round(p0 - min(mids), 4),
        "max_rise": round(max(mids) - p0, 4),
        "pct_min_below_open": round(sum(m < p0 - NEVER_BELOW_TOL for m in mids) / len(mids), 4),
        "last_ingame_min": round((game[-1][0] - start_ts) / 60),
        "never_below_open": int(min(mids) >= p0 - NEVER_BELOW_TOL),
    }
    for d in DIPS:
        lvl = p0 - d
        k = f"d{int(round(d * 100)):02d}"
        first = next((g for g in game if g[1] <= lvl), None) if lvl > 0 else None
        row[f"hit_{k}"] = int(first is not None)
        row[f"touch_mid_{k}"] = round(first[1], 4) if first else ""
        row[f"touch_ask_{k}"] = round(first[3], 4) if first else ""
        row[f"touch_min_{k}"] = round((first[0] - start_ts) / 60) if first else ""
    return row, None


def collect():
    rows, paths_out, skips = [], [], defaultdict(int)
    for sport in SPORTS:
        series = SERIES_TICKERS.get(sport)
        if not series:
            log(f"Unknown sport '{sport}', skipping")
            continue
        try:
            events = sample_events(sport, series)
        except Exception as e:
            log(f"[{sport}] event listing FAILED: {e}")
            continue
        for i, ev in enumerate(events, 1):
            if i % 50 == 0:
                log(f"[{sport}] {i}/{len(events)} events processed")
            try:
                mk = [m for m in event_markets(ev) if (m.get("result") or "").lower() in ("yes", "no")]
            except Exception as e:
                skips[f"{sport}:market_fetch_error"] += 1
                log(f"[{sport}] {ev} market fetch error: {e}")
                continue
            if len(mk) != 2 or {m["result"].lower() for m in mk} != {"yes", "no"}:
                skips[f"{sport}:not_two_settled_markets(tie/void)"] += 1
                continue
            codes = [m["ticker"].rsplit("-", 1)[-1] for m in mk]
            start, src, espn_id, stype = resolve_start(sport, ev, codes)
            if is_exhibition(sport, ev, stype):
                skips[f"{sport}:preseason_or_exhibition"] += 1
                continue
            if start is None:
                skips[f"{sport}:start_time_{src}"] += 1
                continue
            s_ts = int(start.timestamp())
            e_ts = s_ts + int(GAME_WINDOW_HOURS[sport] * 3600)
            pair, pair_paths, bad = [], [], None
            for m in mk:
                try:
                    path = to_path(candles(series, m["ticker"], s_ts - PREGAME_MINUTES * 60 - 60, e_ts))
                except Exception as e:
                    bad = "candle_error"
                    log(f"[{sport}] {m['ticker']} candle error: {e}")
                    break
                summ, why = summarize(path, s_ts)
                if summ is None:
                    bad = why
                    break
                pair.append({"sport": sport, "event_ticker": ev, "ticker": m["ticker"],
                             "team": m["ticker"].rsplit("-", 1)[-1],
                             "start_utc": start.isoformat(), "start_source": src, "espn_id": espn_id or "",
                             "espn_season_type": stype if stype is not None else "",
                             "open_time": m.get("open_time") or "",
                             "won": int(m["result"].lower() == "yes"), **summ})
                pair_paths += [(m["ticker"], ts, round((ts - s_ts) / 60), round(mid, 4))
                               for ts, mid, bid, ask in path]
            # Safety check: the two teams' opening prices must roughly add to $1.
            # If they don't, prices were mis-parsed or the start time is wrong.
            if bad is None and not (PAIR_SUM_MIN <= pair[0]["p0"] + pair[1]["p0"] <= PAIR_SUM_MAX):
                bad = "pair_prices_dont_sum_to_1"
                if skips[f"{sport}:{bad}"] < 5:
                    log(f"[{sport}] {ev} opening prices {pair[0]['p0']} + {pair[1]['p0']} don't sum to ~1, skipped")
            if bad:
                skips[f"{sport}:{bad}"] += 1
                continue
            rows.extend(pair)
            paths_out.extend(pair_paths)
    for k, v in sorted(skips.items()):
        log(f"skipped {k}: {v}")
    return rows, paths_out


# ---------------------------------------------------------------- stats helpers

def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return c - h, c + h


def mean(xs):
    return sum(xs) / len(xs) if xs else float("nan")


def se(xs):
    if len(xs) < 2:
        return float("nan")
    m = mean(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1) / len(xs))


def pct(x):
    return "—" if x != x else f"{100 * x:.1f}%"


def split_sides(rows):
    """One favorite and one underdog market per game."""
    by_ev = defaultdict(list)
    for r in rows:
        by_ev[r["event_ticker"]].append(r)
    fav, dog = [], []
    for ev, rs in by_ev.items():
        if len(rs) != 2:
            continue
        a, b = sorted(rs, key=lambda r: r["p0"], reverse=True)
        fav.append(a)
        dog.append(b)
    return fav, dog


def bucket(p):
    edges = [0.0, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 1.01]
    for lo, hi in zip(edges, edges[1:]):
        if lo <= p < hi:
            return f"{int(lo * 100)}–{min(int(hi * 100), 100)}¢"
    return "?"


def fair_hit_prob(p0, d):
    lvl = p0 - d
    if lvl <= 0:
        return 0.0
    return min(1.0, (1 - p0) / (1 - lvl))


# ---------------------------------------------------------------- analysis

def analyse(rows):
    md = ["# In-game Kalshi price paths: dip and snap-back research", "",
          f"Generated {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC. "
          f"Sports: {', '.join(SPORTS)}. Up to {MAX_GAMES_PER_SPORT} games per sport, "
          f"lookback {LOOKBACK_DAYS} days{' ending ' + END_DATE if END_DATE else ''}, seed {SEED}.", "",
          "In sections 1–8, \"opening price\" means the last quote before the game starts. "
          "Section 9 uses the true opening price, the first quote after the market opened.", ""]
    sports = sorted({r["sport"] for r in rows})
    groups = {}
    for s in sports:
        fav, dog = split_sides([r for r in rows if r["sport"] == s])
        groups[(s, "favorite")] = fav
        groups[(s, "underdog")] = dog
    allfav, alldog = split_sides(rows)
    groups[("all", "favorite")] = allfav
    groups[("all", "underdog")] = alldog

    md += ["## Sample", "", "| Sport | Games | Median in-game minutes | Median opening spread |", "|---|---|---|---|"]
    for s in sports + ["all"]:
        g = groups[(s, "favorite")]
        if g:
            mins = sorted(r["n_ingame_min"] for r in g)
            spr = sorted(r["open_spread"] for r in g)
            md.append(f"| {s} | {len(g)} | {mins[len(mins) // 2]} | {spr[len(spr) // 2] * 100:.1f}¢ |")
    md.append("")

    # 1. descriptive
    md += ["## 1. How far do prices move below the opening price?", "",
           "\"Never below open\" allows a 1¢ wobble. \"Winners\" columns only count teams that went on to win, "
           "since a losing team always ends near 0.", "",
           "| Sport | Side | Games | Never below open | Dip ≥3 | Dip ≥5 | Dip ≥10 | Dip ≥15 | Winners: never below | Winners: dip ≥5 | Winners: dip ≥10 |",
           "|---|---|---|---|---|---|---|---|---|---|---|"]
    for (s, side), g in groups.items():
        if not g:
            continue
        w = [r for r in g if r["won"]]
        md.append(f"| {s} | {side} | {len(g)} | {pct(mean([r['never_below_open'] for r in g]))} | "
                  + " | ".join(pct(mean([r[f'hit_d{k:02d}'] for r in g])) for k in (3, 5, 10, 15))
                  + f" | {pct(mean([r['never_below_open'] for r in w]))} | {pct(mean([r['hit_d05'] for r in w]))}"
                  f" | {pct(mean([r['hit_d10'] for r in w]))} |")
    md.append("")

    md += ["### By opening price (all sports, one market per game per side)", "",
           "| Opening price | Games | Win rate | Never below open | Dip ≥5 | Dip ≥10 | Winners: dip ≥5 |", "|---|---|---|---|---|---|---|"]
    by_b = defaultdict(list)
    for r in allfav + alldog:
        by_b[bucket(r["p0"])].append(r)
    for b in sorted(by_b, key=lambda x: int(x.split("–")[0])):
        g = by_b[b]
        w = [r for r in g if r["won"]]
        md.append(f"| {b} | {len(g)} | {pct(mean([r['won'] for r in g]))} | {pct(mean([r['never_below_open'] for r in g]))} | "
                  f"{pct(mean([r['hit_d05'] for r in g]))} | {pct(mean([r['hit_d10'] for r in g]))} | {pct(mean([r['hit_d05'] for r in w]))} |")
    md.append("")

    # 2. dip rate vs fair bound
    md += ["## 2. Do prices dip more often than a fair market would?", "",
           "Fair bound = average of (1 − p0) / (1 − (p0 − dip)). Real rates clearly ABOVE the bound mean overreaction. "
           "Rates below it are expected even in a fair market, because prices jump and minute closes miss some lows. "
           "A losing team counts as reaching every level, because it settles at $0 even when the last quote was higher.", "",
           "| Sport | Side | Dip | Games | Actual dip rate (95% CI) | Fair bound | Actual − bound |", "|---|---|---|---|---|---|---|"]
    test2 = []
    for (s, side), g in groups.items():
        for d in DIPS:
            k = f"d{int(round(d * 100)):02d}"
            n = len(g)
            if n < 20:
                continue
            # A team that lost settles at $0, so it "reached" every positive level
            # even if Kalshi stopped quoting before the price got there (close games
            # often jump from ~30c to 0 at the buzzer). The fair bound counts those,
            # so the actual rate must too, or the test is biased low.
            hits = sum(1 for r in g if r[f"hit_{k}"] or (not r["won"] and r["p0"] - d > 0))
            lo, hi = wilson(hits, n)
            bound = mean([fair_hit_prob(r["p0"], d) for r in g])
            test2.append((s, side, d, hits / n, lo, hi, bound))
            flag = " ⬆" if lo > bound else ""
            md.append(f"| {s} | {side} | {int(d * 100)}¢ | {n} | {pct(hits / n)} ({pct(lo)}–{pct(hi)}) | {pct(bound)} | "
                      f"{100 * (hits / n - bound):+.1f} pts{flag} |")
    md += ["", "⬆ = the whole confidence interval sits above the fair bound.", ""]

    # 3. snap-back
    md += ["## 3. Snap-back test: after a dip, does the team win more often than its price said?", "",
           "For games whose price touched each dip level: win rate vs. the average price at first touch. "
           "In a fair market these match. \"Buy-the-dip P&L\" = buy YES at the ask at first touch and hold to "
           "settlement, per contract, before fees.", "",
           "| Sport | Side | Dip | Touches | Win rate after touch | Avg touch price | Win rate − price | Buy-the-dip P&L (±1.96 SE) |",
           "|---|---|---|---|---|---|---|---|"]
    test3 = []
    for (s, side), g in groups.items():
        for d in DIPS:
            k = f"d{int(round(d * 100)):02d}"
            t = [r for r in g if r[f"hit_{k}"]]
            if len(t) < 20:
                continue
            wr = mean([r["won"] for r in t])
            tp = mean([r[f"touch_mid_{k}"] for r in t])
            pnl = [r["won"] - r[f"touch_ask_{k}"] for r in t]
            m, e = mean(pnl), 1.96 * se(pnl)
            test3.append((s, side, d, len(t), wr, tp, m, e))
            md.append(f"| {s} | {side} | {int(d * 100)}¢ | {len(t)} | {pct(wr)} | {pct(tp)} | {100 * (wr - tp):+.1f} pts | "
                      f"{100 * m:+.1f}¢ (±{100 * e:.1f}¢) |")
    md.append("")

    # 4. opening calibration
    md += ["## 4. Is the opening price itself well calibrated?", "",
           "If Kalshi's pregame price is biased (e.g. favorites too cheap), the in-game tests above inherit that bias.", "",
           "| Opening price | Games | Avg opening price | Win rate | Win rate − price |", "|---|---|---|---|---|"]
    calib = []
    for b in sorted(by_b, key=lambda x: int(x.split("–")[0])):
        g = by_b[b]
        mp, wr = mean([r["p0"] for r in g]), mean([r["won"] for r in g])
        calib.append((mp, wr, len(g)))
        md.append(f"| {b} | {len(g)} | {pct(mp)} | {pct(wr)} | {100 * (wr - mp):+.1f} pts |")
    md.append("")

    # plain-language read
    md += ["## Plain-language read", ""]
    above = [t for t in test2 if t[0] == "all" and t[4] > t[6]]
    md.append(f"- Dip-rate test: {len(above)} of {len([t for t in test2 if t[0] == 'all'])} all-sport dip levels show "
              "dips significantly more often than a fair market allows." if test2 else "- Dip-rate test: not enough data.")
    sig_pos = [t for t in test3 if t[0] == "all" and t[6] - t[7] > 0]
    sig_neg = [t for t in test3 if t[0] == "all" and t[6] + t[7] < 0]
    all3 = [t for t in test3 if t[0] == "all"]
    md.append(f"- Snap-back test: of {len(all3)} all-sport dip levels, {len(sig_pos)} show a buy-the-dip profit "
              f"clearly above zero, {len(sig_neg)} clearly below zero, the rest are inside the noise.")
    md.append("- If both tests come back near zero, in-game swings are ordinary game volatility. A convergence exit "
              "would then mostly sell winners early, and holding the pregame edge to settlement is the better rule.")
    md.append("- If snap-back is clearly positive, Kalshi overreacts in-game, and buying dips (or exiting at the "
              "sharp number) has its own edge worth testing against fees and depth.")
    md.append("- Fees are not included. Kalshi's taker fee is largest near 50¢, so any edge under ~2¢ per contract "
              "is unlikely to survive taking liquidity.")
    md.append("")
    return md, groups, test2, test3, calib



# ---------------------------------------------------------------- timing & comebacks

def build_paths(paths_out):
    by_t = defaultdict(list)
    for t, ts, mins, mid in paths_out:
        if mins > 0:
            by_t[t].append((mins, mid))
    for v in by_t.values():
        v.sort()
    return by_t


def price_at(path, minute, max_stale=10):
    """Last mid at or before `minute`, if it is no more than max_stale minutes old."""
    best = None
    for m, mid in path:
        if m > minute:
            break
        best = (m, mid)
    if best and minute - best[0] <= max_stale:
        return best[1]
    return None


def analyse_dynamics(rows, paths_out):
    """Sections 6-8: when prices move, how often a team that pulled ahead
    falls back to its opening price, and which leads are effectively safe."""
    paths = build_paths(paths_out)
    by_ev = defaultdict(list)
    for r in rows:
        by_ev[r["event_ticker"]].append(r)
    games = [v for v in by_ev.values() if len(v) == 2]
    sports = sorted({r["sport"] for r in rows})
    game_len = {}
    for s in sports:
        ends = sorted(r["last_ingame_min"] for g in games for r in g if r["sport"] == s)
        game_len[s] = max(60, ends[len(ends) // 2])

    md = ["## 6. When during a game do prices move?", "",
          "Each game is split into ten equal slices of a typical game for that sport "
          f"({', '.join(f'{s.upper()} ≈ {game_len[s]} min' for s in sports)}, measured from scheduled start). "
          "\"Share of movement\" = how much of all the price movement in a game happens in that slice. "
          "\"Leader wins\" = how often the team priced above 50¢ at the end of that slice went on to win.", ""]
    move_share = {s: [0.0] * 10 for s in sports}
    leader = {s: [[0, 0] for _ in range(10)] for s in sports}
    for g in games:
        s = g[0]["sport"]
        L = game_len[s]
        a = g[0]
        pa = paths.get(a["ticker"], [])
        prev = a["p0"]
        tot = [0.0] * 10
        for mins, mid in pa:
            k = min(9, int(10 * mins / L))
            tot[k] += abs(mid - prev)
            prev = mid
        T = sum(tot)
        if T > 0:
            for k in range(10):
                move_share[s][k] += tot[k] / T
        for k in range(10):
            px = price_at(pa, (k + 1) * L / 10)
            if px is None or abs(px - 0.5) < 0.005:
                continue
            leader[s][k][0] += 1
            leader[s][k][1] += int((px > 0.5) == bool(a["won"]))
    n_by = {s: sum(1 for g in games if g[0]["sport"] == s) for s in sports}
    md += ["| Sport | " + " | ".join(f"{10 * k}–{10 * k + 10}%" for k in range(10)) + " |",
           "|---|" + "---|" * 10]
    for s in sports:
        md.append(f"| {s} share of movement | " + " | ".join(pct(move_share[s][k] / n_by[s]) for k in range(10)) + " |")
        md.append(f"| {s} leader wins | " + " | ".join(pct(leader[s][k][1] / leader[s][k][0]) if leader[s][k][0] else "—"
                                                       for k in range(10)) + " |")
    md.append("")

    # 7. comebacks to the opening price
    md += ["## 7. A team pulled ahead. How often does it fall back to its opening price?", "",
           "At each checkpoint, take the team whose price is ABOVE its opening price, grouped by how far it has risen. "
           "\"Fell back\" = its price later returned to its opening price or lower (a loss counts, since it settles at $0). "
           "Fair = the most a fair market allows: (1 − current price) / (1 − opening price). "
           "In a fair market only the current price matters, not how fast it got there or how much time is left. "
           "Rows where actual is clearly BELOW fair mean early leads are safer than their price says (buy leaders); "
           "clearly ABOVE means leads are fragile (fade leaders).", "",
           "| Sport | Checkpoint | Rise since open | Games | Avg open → now | Fell back (95% CI) | Fair | Lost | Fair loss (1 − price) |",
           "|---|---|---|---|---|---|---|---|---|"]
    recov = []   # (sport, cp, bin, n, actual, lo, hi, fair, lost, fair_loss)
    for s in sports + ["all"]:
        for cp in CHECKPOINTS:
            buckets = defaultdict(list)
            for g in games:
                if s != "all" and g[0]["sport"] != s:
                    continue
                L = game_len[g[0]["sport"]]
                t = cp * L
                for r in g:
                    pa = paths.get(r["ticker"], [])
                    pc = price_at(pa, t)
                    if pc is None:
                        continue
                    gain = pc - r["p0"]
                    for lo_, hi_ in GAIN_BINS:
                        if lo_ <= gain < hi_:
                            later = [mid for mins, mid in pa if mins > t]
                            fell = (not r["won"]) or any(m <= r["p0"] for m in later)
                            buckets[(lo_, hi_)].append((r["p0"], pc, int(fell), 1 - r["won"]))
                            break
            for b in GAIN_BINS:
                v = buckets.get(b, [])
                if len(v) < 15:
                    continue
                n = len(v)
                k = sum(x[2] for x in v)
                lo, hi = wilson(k, n)
                fair = mean([min(1.0, (1 - x[1]) / (1 - x[0])) for x in v])
                lost = mean([x[3] for x in v])
                fair_loss = mean([1 - x[1] for x in v])
                recov.append((s, cp, b, n, k / n, lo, hi, fair, lost, fair_loss))
                flag = " ⬇" if hi < fair else (" ⬆" if lo > fair else "")
                label = f"+{int(b[0] * 100)}–{int(b[1] * 100)}¢" if b[1] < 1 else f"+{int(b[0] * 100)}¢ or more"
                md.append(f"| {s} | {int(cp * 100)}% in | {label} | {n} | {mean([x[0] for x in v]) * 100:.0f}¢ → "
                          f"{mean([x[1] for x in v]) * 100:.0f}¢ | {pct(k / n)} ({pct(lo)}–{pct(hi)}){flag} | {pct(fair)} | "
                          f"{pct(lost)} | {pct(fair_loss)} |")
    md += ["", "⬇ = falls back clearly less often than fair (leads safer than priced). "
           "⬆ = clearly more often (leads more fragile than priced).", ""]

    # 8. which leads are unrecoverable
    md += ["## 8. When is a lead effectively over?", "",
           "Teams whose price first reached each level, at any point in the game, and how often they still lost. "
           "In a fair market the loss rate equals 1 − the price at that moment. "
           "\"Point of no return\" = for winners, the median share of the game played when their price crossed 90¢ for the last time "
           "(it never dropped back below 90¢ after that).", "",
           "| Sport | Price first reached | Teams | Still lost | Fair loss rate | Lost − fair |", "|---|---|---|---|---|---|"]
    safe = []
    for s in sports + ["all"]:
        for thr in (0.80, 0.90, 0.95, 0.98):
            v = []
            for g in games:
                if s != "all" and g[0]["sport"] != s:
                    continue
                for r in g:
                    first = next((mid for mins, mid in paths.get(r["ticker"], []) if mid >= thr), None)
                    if first is not None:
                        v.append((1 - r["won"], 1 - first))
            if len(v) < 20:
                continue
            lost, fair = mean([x[0] for x in v]), mean([x[1] for x in v])
            safe.append((s, thr, len(v), lost, fair))
            md.append(f"| {s} | {int(thr * 100)}¢ | {len(v)} | {pct(lost)} | {pct(fair)} | {100 * (lost - fair):+.1f} pts |")
    md += ["", "| Sport | Point of no return (median share of game played) | Winners measured |", "|---|---|---|"]
    for s in sports:
        fr = []
        for g in games:
            if g[0]["sport"] != s:
                continue
            for r in g:
                if not r["won"]:
                    continue
                pa = paths.get(r["ticker"], [])
                if not pa or pa[-1][1] < 0.90:
                    continue
                last_below = max((mins for mins, mid in pa if mid < 0.90), default=0)
                fr.append(min(1.0, last_below / game_len[s]))
        if fr:
            fr.sort()
            md.append(f"| {s} | {pct(fr[len(fr) // 2])} | {len(fr)} |")
    md.append("")

    # charts
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.2))
    x = [10 * k + 5 for k in range(10)]
    for s in sports:
        axes[0].plot(x, [100 * move_share[s][k] / n_by[s] for k in range(10)], "o-", label=s.upper())
        axes[1].plot(x, [100 * leader[s][k][1] / leader[s][k][0] if leader[s][k][0] else float("nan")
                         for k in range(10)], "o-", label=s.upper())
    axes[0].set_title("Share of all price movement, by part of the game")
    axes[0].set_xlabel("% of game played")
    axes[0].set_ylabel("% of the game's movement")
    axes[1].set_title("How often the team ahead (>50¢) goes on to win")
    axes[1].set_xlabel("% of game played")
    axes[1].set_ylabel("leader wins (%)")
    for ax in axes:
        ax.grid(alpha=0.3)
        ax.legend()
    fig.tight_layout()
    fig.savefig(OUT_DIR / "when_prices_move.png", dpi=130)
    plt.close(fig)

    allrows = [t for t in recov if t[0] == "all"]
    if allrows:
        fig, axes = plt.subplots(1, len(CHECKPOINTS), figsize=(4.3 * len(CHECKPOINTS), 4), squeeze=False)
        for ax, cp in zip(axes[0], CHECKPOINTS):
            pts = [t for t in allrows if t[1] == cp]
            xs = list(range(len(pts)))
            ax.errorbar(xs, [100 * t[4] for t in pts],
                        yerr=[[100 * (t[4] - t[5]) for t in pts], [100 * (t[6] - t[4]) for t in pts]],
                        fmt="o-", label="actual fell back")
            ax.plot(xs, [100 * t[7] for t in pts], "--", label="fair")
            ax.set_xticks(xs)
            ax.set_xticklabels([f"+{int(t[2][0] * 100)}" + ("+" if t[2][1] >= 1 else f"–{int(t[2][1] * 100)}") for t in pts])
            ax.set_title(f"{int(cp * 100)}% of the game played")
            ax.set_xlabel("rise since opening price (¢)")
            ax.set_ylabel("% that fell back to opening price")
            ax.set_ylim(0, 100)
            ax.grid(alpha=0.3)
        axes[0][0].legend(fontsize=8)
        fig.suptitle("After pulling ahead, how often does a team fall back to its opening price? (all sports)")
        fig.tight_layout()
        fig.savefig(OUT_DIR / "comebacks.png", dpi=130)
        plt.close(fig)

    # plain read
    md += ["### Plain-language read for sections 6–8", ""]
    fr_safe = [t for t in recov if t[0] == "all" and t[6] < t[7]]
    fr_frag = [t for t in recov if t[0] == "all" and t[5] > t[7]]
    md.append(f"- Comebacks to the opening price: of {len([t for t in recov if t[0] == 'all'])} all-sport rows, "
              f"{len(fr_safe)} fall back clearly less often than fair and {len(fr_frag)} clearly more often.")
    big = [t for t in safe if t[0] == "all" and abs(t[3] - t[4]) > 0.02]
    md.append("- Big leads: " + ("; ".join(f"teams that reached {int(t[1] * 100)}¢ lost {pct(t[3])} vs. fair {pct(t[4])}" for t in big)
              if big else "teams that reached 80/90/95/98¢ lost about as often as their price said (within 2 points)."))
    md.append("- If everything is near fair, the price already prices in time remaining, and there is no edge in "
              "how fast a lead built up. \"Unrecoverable\" is then just a price level: a team at 95¢ comes back 1 time in 20.")
    md.append("")
    return md, ["![when prices move](when_prices_move.png)", "", "![comebacks](comebacks.png)", ""]

# ---------------------------------------------------------------- scan_log tie-in

def scan_log_check():
    if not LOG_PATH.exists():
        return []
    with open(LOG_PATH, newline="") as f:
        sig = [r for r in csv.DictReader(f) if (r.get("kalshi_ticker") or "").startswith("KX")]
    if not sig:
        return ["## 5. Your logged signals", "", "No scan_log rows carry a kalshi_ticker yet.", ""]
    md = ["## 5. Your logged signals: did Kalshi ever reach the book's fair price?", "",
          "Entry = logged entry price. Target = logged book fair probability. Touch uses the bid/ask midpoint, "
          "so a real sell would land slightly lower. Before fees.", "",
          "| Ticker | Entry | Target | Touched target? | Won? | Sell-at-target P&L | Hold P&L |", "|---|---|---|---|---|---|---|"]
    tot_sell, tot_hold, n = 0.0, 0.0, 0
    for r in sig:
        t = r["kalshi_ticker"]
        series = t.split("-", 1)[0]
        try:
            scan_ts = int(datetime.fromisoformat(r["scan_timestamp"].replace("Z", "+00:00")).timestamp())
            entry, target = float(r["entry_price"]), float(r["book_fair_prob"])
        except (ValueError, KeyError):
            continue
        mk = kget(f"/markets/{t}") or kget(f"/historical/markets/{t}")
        res = ((mk or {}).get("market") or {}).get("result", "").lower()
        if res not in ("yes", "no"):
            continue
        won = int(res == "yes")
        side = (r.get("side") or "buy_yes").lower()
        path = to_path(candles(series, t, scan_ts, scan_ts + 3 * 86400))
        if side == "buy_no":
            touched = any((1 - p[1]) >= (1 - target) for p in path)
            won = 1 - won
            target_px = 1 - target
        else:
            touched = any(p[1] >= target for p in path)
            target_px = target
        sell = (target_px - entry) if touched else (won - entry)
        hold = won - entry
        tot_sell, tot_hold, n = tot_sell + sell, tot_hold + hold, n + 1
        md.append(f"| {t} | {entry:.2f} | {target_px:.2f} | {'yes' if touched else 'no'} | {'yes' if won else 'no'} | "
                  f"{100 * sell:+.1f}¢ | {100 * hold:+.1f}¢ |")
    if n:
        md.append(f"| **Average ({n})** | | | | | **{100 * tot_sell / n:+.1f}¢** | **{100 * tot_hold / n:+.1f}¢** |")
    md += ["", "Too few rows to conclude anything yet; this table grows as the scanner logs more signals.", ""]
    return md


# ---------------------------------------------------------------- charts

def charts(groups, test2, test3, calib, rows, paths_out):
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # dip rate vs fair bound, per sport
    sports = sorted({t[0] for t in test2 if t[0] != "all"}) + ["all"]
    fig, axes = plt.subplots(1, len(sports), figsize=(4.2 * len(sports), 4), squeeze=False)
    for ax, s in zip(axes[0], sports):
        for side, color in (("favorite", "#1f77b4"), ("underdog", "#d62728")):
            pts = [t for t in test2 if t[0] == s and t[1] == side]
            if not pts:
                continue
            x = [100 * t[2] for t in pts]
            ax.plot(x, [100 * t[3] for t in pts], "o-", color=color, label=f"{side}: actual")
            ax.fill_between(x, [100 * t[4] for t in pts], [100 * t[5] for t in pts], color=color, alpha=0.15)
            ax.plot(x, [100 * t[6] for t in pts], "--", color=color, label=f"{side}: fair bound")
        ax.set_title(s.upper())
        ax.set_xlabel("dip below opening price (¢)")
        ax.set_ylabel("% of games")
        ax.grid(alpha=0.3)
    axes[0][0].legend(fontsize=8)
    fig.suptitle("How often prices dip vs. what a fair market allows")
    fig.tight_layout()
    fig.savefig(OUT_DIR / "dip_rate_vs_fair.png", dpi=130)
    plt.close(fig)

    # snap-back
    fig, ax = plt.subplots(figsize=(6, 6))
    for t in test3:
        if t[0] == "all":
            continue
        ax.errorbar(100 * t[5], 100 * t[4], yerr=100 * 1.96 * math.sqrt(max(t[4] * (1 - t[4]), 1e-9) / t[3]),
                    fmt="o" if t[1] == "favorite" else "s", alpha=0.7,
                    label=f"{t[0]} {t[1]} {int(t[2] * 100)}¢")
    ax.plot([0, 100], [0, 100], "k--", lw=1, label="fair (win rate = price)")
    ax.set_xlabel("average price at first touch (¢)")
    ax.set_ylabel("win rate after touch (%)")
    ax.set_title("Snap-back: above the line = dips overshoot")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=6, ncol=2)
    fig.tight_layout()
    fig.savefig(OUT_DIR / "snapback.png", dpi=130)
    plt.close(fig)

    # opening calibration
    if calib:
        fig, ax = plt.subplots(figsize=(5.5, 5.5))
        ax.scatter([100 * c[0] for c in calib], [100 * c[1] for c in calib], s=[max(10, c[2] / 3) for c in calib])
        ax.plot([0, 100], [0, 100], "k--", lw=1)
        ax.set_xlabel("Kalshi opening price (¢)")
        ax.set_ylabel("actual win rate (%)")
        ax.set_title("Opening-price calibration (dot size = games)")
        ax.grid(alpha=0.3)
        fig.tight_layout()
        fig.savefig(OUT_DIR / "opening_calibration.png", dpi=130)
        plt.close(fig)

    # example paths
    fav = groups.get(("all", "favorite"), [])
    if fav:
        ex = random.Random(SEED).sample(fav, min(6, len(fav)))
        by_t = defaultdict(list)
        want = {r["ticker"] for r in ex}
        for t, ts, mins, mid in paths_out:
            if t in want:
                by_t[t].append((mins, mid))
        fig, axes = plt.subplots(2, 3, figsize=(13, 7), squeeze=False)
        for ax, r in zip(axes.flat, ex):
            pts = sorted(by_t[r["ticker"]])
            ax.plot([p[0] for p in pts], [100 * p[1] for p in pts], lw=1)
            ax.axhline(100 * r["p0"], color="gray", ls="--", lw=1)
            ax.axvline(0, color="k", lw=0.8)
            ax.set_title(f"{r['ticker']}  ({'won' if r['won'] else 'lost'})", fontsize=8)
            ax.set_ylim(0, 100)
            ax.set_xlabel("minutes from start")
            ax.set_ylabel("Kalshi mid (¢)")
        fig.suptitle("Example favorite price paths (dashed = opening price)")
        fig.tight_layout()
        fig.savefig(OUT_DIR / "example_paths.png", dpi=130)
        plt.close(fig)


# ================================================================ sections 9-11
#
# 9.  True opening price. Kalshi lists a game's market days before it starts.
#     Sections 1-8 use the LAST quote before start; here we pull hourly
#     candles from the moment the market opened and ask whether the first
#     price was worse calibrated (more beatable) than the closing one.
#     There is no sportsbook line at the open (historical odds are not on the
#     free Odds API tier), so the yardstick is the actual result.
#
# 10. Comebacks by score. Uses ESPN play-by-play (score, game clock and the
#     real-world time of each play) to find the score at fixed points in each
#     game. For the TRAILING team, compares its Kalshi price at that moment
#     with how often teams in that spot actually came back to win.
#
# 11. Score volatility. For every score change, how far did the scoring
#     team's Kalshi price jump, and was that jump the right size? If the
#     market overreacts, teams win LESS often than their post-jump price
#     (and the price drifts back afterwards). If it underreacts, the reverse.

PREGAME_MAX_DAYS = 30          # don't pull more than this far before start
OPEN_MAX_SPREAD = 0.15         # fresh markets can be wide; still skip junk quotes
OPEN_PAIR_SUM = (0.85, 1.15)   # both teams' first quotes must add to about $1
OPEN_PAIR_MAX_GAP_H = 6        # both teams' first quotes within 6 hours of each other
ESPN_PAUSE = 0.10

REG_PERIODS = {"nba": 4, "nfl": 4, "nhl": 3}
PERIOD_SECONDS = {"nba": 720, "nfl": 900, "nhl": 1200}
MARGIN_BINS = {"nba": [(1, 5), (6, 10), (11, 15), (16, 999)],
               "nfl": [(1, 3), (4, 7), (8, 14), (15, 999)],
               "nhl": [(1, 1), (2, 2), (3, 999)]}
JUMP_BINS = [(-1.0, 0.0), (0.0, 0.02), (0.02, 0.05), (0.05, 0.10), (0.10, 1.01)]
REACT_BEFORE = 60      # price 1 minute before the play's timestamp
REACT_AFTER = 120      # price 2 minutes after it (the market's reaction)
REACT_FOLLOW = 720     # price 12 minutes after it (did the move stick?)
LIVE_LO, LIVE_HI = 0.03, 0.97   # ignore plays once a game is all but decided


def iso_ts(s):
    if not s:
        return None
    try:
        return int(datetime.fromisoformat(str(s).replace("Z", "+00:00")).timestamp())
    except ValueError:
        return None


def cluster_ols(x, y, g):
    """Slope of y on x with standard errors clustered by game (many plays per
    game are not independent). Returns (intercept, slope, se, n, clusters)."""
    n = len(x)
    if n < 20:
        return None
    mx, my = mean(x), mean(y)
    sxx = sum((a - mx) ** 2 for a in x)
    if sxx / n < 0.002 ** 2:  # x barely varies (e.g. lines that never moved): slope is meaningless
        return None
    b = sum((a - mx) * (c - my) for a, c in zip(x, y)) / sxx
    a0 = my - b * mx
    sums = defaultdict(float)
    for xi, yi, gi in zip(x, y, g):
        sums[gi] += (xi - mx) * (yi - a0 - b * xi)
    G = len(sums)
    if G < 10:
        return None
    var = sum(v * v for v in sums.values()) / sxx ** 2 * G / (G - 1)
    return a0, b, math.sqrt(var), n, G


def cluster_mean(vals, g):
    """Mean and clustered standard error."""
    n = len(vals)
    if n < 2:
        return float("nan"), float("nan")
    m = mean(vals)
    sums = defaultdict(float)
    for v, gi in zip(vals, g):
        sums[gi] += v - m
    G = len(sums)
    if G < 2:
        return m, float("nan")
    return m, math.sqrt(sum(s * s for s in sums.values()) / n ** 2 * G / (G - 1))


def cents(x, sign=True):
    return "—" if x != x else (f"{100 * x:+.1f}¢" if sign else f"{100 * x:.1f}¢")


def pts(x):
    return "—" if x != x else f"{100 * x:+.1f} pts"


# ---------------------------------------------------------------- 9. data

def fetch_pregame(rows):
    """Hourly quotes from market open to game start, per market."""
    out, n_capped, n_fail = {}, 0, 0
    for i, r in enumerate(rows, 1):
        if i % 500 == 0:
            log(f"[pregame] {i}/{len(rows)} markets")
        s_ts = iso_ts(r["start_utc"])
        o_ts = iso_ts(r.get("open_time"))
        floor = s_ts - PREGAME_MAX_DAYS * 86400
        capped = o_ts is None or o_ts < floor
        n_capped += capped
        frm = floor if capped else o_ts
        try:
            cs = candles(SERIES_TICKERS[r["sport"]], r["ticker"], frm, s_ts, period=60)
        except Exception as e:
            n_fail += 1
            if n_fail <= 5:
                log(f"[pregame] {r['ticker']} hourly candle error: {e}")
            continue
        path = [p for p in to_path(cs, OPEN_MAX_SPREAD) if p[0] <= s_ts]
        if path:
            out[r["ticker"]] = {"path": path, "open_ts": o_ts, "capped": capped}
    log(f"[pregame] hourly paths for {len(out)}/{len(rows)} markets; "
        f"{n_capped} had no open_time or opened >{PREGAME_MAX_DAYS}d early (window capped); {n_fail} errors")
    return out


def _quote_at(path, t, max_stale):
    """Last hourly quote at or before t, if not older than max_stale seconds."""
    best = None
    for q in path:
        if q[0] > t:
            break
        best = q
    if best and t - best[0] <= max_stale:
        return best
    return None


PREGAME_POINTS = ["Market open", "24h before start", "6h before start", "At start"]


def pregame_records(rows, pre):
    """One record per game per time point, from the favorite's side."""
    by_ev = defaultdict(list)
    for r in rows:
        by_ev[r["event_ticker"]].append(r)
    recs, skipped = [], defaultdict(int)
    for ev, rs in by_ev.items():
        if len(rs) != 2:
            continue
        s_ts = iso_ts(rs[0]["start_utc"])
        quotes = {}
        # market open: each side's first usable quote; the two must roughly agree
        a, b = (pre.get(r["ticker"]) for r in rs)
        if a and b:
            qa, qb = a["path"][0], b["path"][0]
            if abs(qa[0] - qb[0]) > OPEN_PAIR_MAX_GAP_H * 3600:
                skipped["open_quotes_too_far_apart"] += 1
            elif not (OPEN_PAIR_SUM[0] <= qa[1] + qb[1] <= OPEN_PAIR_SUM[1]):
                skipped["open_prices_dont_sum_to_1"] += 1
            else:
                quotes["Market open"] = (qa, qb, (s_ts - max(qa[0], qb[0])) / 3600,
                                         a["capped"] or b["capped"])
            for label, h in (("24h before start", 24), ("6h before start", 6)):
                qa, qb = _quote_at(a["path"], s_ts - h * 3600, 3 * 3600), _quote_at(b["path"], s_ts - h * 3600, 3 * 3600)
                if qa and qb and OPEN_PAIR_SUM[0] <= qa[1] + qb[1] <= OPEN_PAIR_SUM[1]:
                    quotes[label] = (qa, qb, h, False)
        else:
            skipped["no_hourly_path"] += 1
        r0, r1 = rs
        quotes["At start"] = ((s_ts, r0["p0"], None, r0["p0_ask"]), (s_ts, r1["p0"], None, r1["p0_ask"]), 0, False)
        for label, (qa, qb, hrs, capped) in quotes.items():
            fav, dog, fq, dq = (r0, r1, qa, qb) if qa[1] >= qb[1] else (r1, r0, qb, qa)
            recs.append({"point": label, "sport": fav["sport"], "event": ev, "hours_before": hrs, "capped": capped,
                         "fav_ticker": fav["ticker"], "fav_mid": fq[1], "fav_ask": fq[3],
                         "dog_mid": dq[1], "dog_ask": dq[3], "fav_won": fav["won"]})
    for k, v in sorted(skipped.items()):
        log(f"[pregame] games skipped {k}: {v}")
    return recs


# ---------------------------------------------------------------- 9. analysis

def analyse_pregame(recs, sports):
    md = ["## 9. Is there an edge in the first price Kalshi sets?", "",
          "\"Market open\" = each team's first usable quote after Kalshi listed the game (hourly data; "
          f"markets listed more than {PREGAME_MAX_DAYS} days early start from day −{PREGAME_MAX_DAYS}). "
          "There is no sportsbook line from that moment, so each price is judged against the actual results.", "",
          "- **Favorite win − price:** above zero = favorites were too cheap (the fan-bias hypothesis predicts the opposite: underdogs too cheap).",
          "- **Calibration slope:** regress win/loss on price. 1.0 = perfectly calibrated. Above 1 = favorites too cheap "
          "and underdogs too expensive; below 1 = the classic favorite–longshot bias (longshots too expensive). "
          "Clustered by game.",
          "- **Brier score:** average squared error of the price as a forecast. Lower = more accurate.",
          "- **Buy at ask P&L:** buy that side at the quoted ask and hold to settlement, per contract, before fees.", "",
          "| Sport | Time point | Games | Median hours before start | Brier | Calibration slope (±1.96 SE) | "
          "Favorite win − price (95% CI) | Buy favorite at ask | Buy underdog at ask |",
          "|---|---|---|---|---|---|---|---|---|"]
    summary = {}
    for s in sports + ["all"]:
        for point in PREGAME_POINTS:
            v = [r for r in recs if r["point"] == point and (s == "all" or r["sport"] == s)]
            if len(v) < 30:
                continue
            fw = [r["fav_won"] - r["fav_mid"] for r in v]
            m, e = mean(fw), 1.96 * se(fw)
            brier = mean([(r["fav_won"] - r["fav_mid"]) ** 2 for r in v])
            x = [r["fav_mid"] for r in v] + [r["dog_mid"] for r in v]
            y = [r["fav_won"] for r in v] + [1 - r["fav_won"] for r in v]
            g = [r["event"] for r in v] * 2
            fit = cluster_ols(x, y, g)
            fav_pnl = [r["fav_won"] - r["fav_ask"] for r in v if r["fav_ask"] is not None]
            dog_pnl = [(1 - r["fav_won"]) - r["dog_ask"] for r in v if r["dog_ask"] is not None]
            hrs = sorted(r["hours_before"] for r in v)
            summary[(s, point)] = (len(v), m, e, fit, brier)
            slope = f"{fit[1]:.2f} (±{1.96 * fit[2]:.2f})" if fit else "—"
            md.append(f"| {s} | {point} | {len(v)} | {hrs[len(hrs) // 2]:.0f} | {brier:.4f} | {slope} | "
                      f"{pts(m)} ({100 * (m - e):+.1f} to {100 * (m + e):+.1f}) | "
                      f"{cents(mean(fav_pnl))} (±{100 * 1.96 * se(fav_pnl):.1f}¢) | "
                      f"{cents(mean(dog_pnl))} (±{100 * 1.96 * se(dog_pnl):.1f}¢) |")
    md.append("")

    # calibration table at the true open
    opn = [r for r in recs if r["point"] == "Market open"]
    md += ["### Calibration at the true market open, by price (all sports, both teams in each game)", "",
           "| Price at open | Teams | Avg price | Win rate (95% CI) | Win rate − price |", "|---|---|---|---|---|"]
    by_b = defaultdict(list)
    for r in opn:
        by_b[bucket(r["fav_mid"])].append((r["fav_mid"], r["fav_won"]))
        by_b[bucket(r["dog_mid"])].append((r["dog_mid"], 1 - r["fav_won"]))
    open_calib = []
    for b in sorted(by_b, key=lambda x: int(x.split("–")[0])):
        v = by_b[b]
        k = sum(w for _, w in v)
        lo, hi = wilson(k, len(v))
        mp = mean([p for p, _ in v])
        open_calib.append((mp, k / len(v), lo, hi))
        md.append(f"| {b} | {len(v)} | {pct(mp)} | {pct(k / len(v))} ({pct(lo)}–{pct(hi)}) | {pts(k / len(v) - mp)} |")
    md.append("")

    # line movement from open to start
    byev = defaultdict(dict)
    for r in recs:
        byev[r["event"]][r["point"]] = r
    mv = []
    for ev, d in byev.items():
        if "Market open" in d and "At start" in d:
            o, c = d["Market open"], d["At start"]
            # follow the team that was favored at the open
            p_close = c["fav_mid"] if c["fav_ticker"] == o["fav_ticker"] else c["dog_mid"]
            mv.append((o["sport"], ev, o["fav_mid"], p_close, o["fav_won"]))
    md += ["### How the line moves between the open and the start", "",
           "Follows the team favored at the open. \"Moved toward winner\" counts games where the price moved at least 3¢. "
           "\"Leftover\" = slope of (result − closing price) on the move: above 0 means moves keep going "
           "(the close still hasn't fully caught up), below 0 means moves overshoot.", "",
           "| Sport | Games | Avg open | Avg move (open → start) | Moved ≥3¢ | Moved toward winner | Leftover slope (±1.96 SE) |",
           "|---|---|---|---|---|---|---|"]
    for s in sports + ["all"]:
        v = [m for m in mv if s == "all" or m[0] == s]
        if len(v) < 30:
            continue
        moves = [c - o for _, _, o, c, _ in v]
        big = [(c - o, w) for _, _, o, c, w in v if abs(c - o) >= 0.03]
        toward = mean([int((d > 0) == bool(w)) for d, w in big]) if big else float("nan")
        fit = cluster_ols(moves, [w - c for _, _, o, c, w in v], [e for _, e, *_ in v])
        md.append(f"| {s} | {len(v)} | {pct(mean([o for _, _, o, _, _ in v]))} | {cents(mean(moves))} | "
                  f"{pct(len(big) / len(v))} | {pct(toward)} | "
                  f"{(f'{fit[1]:+.2f} (±{1.96 * fit[2]:.2f})') if fit else '—'} |")
    md.append("")

    # plain read
    md += ["### Plain-language read for section 9", ""]
    o_all, c_all = summary.get(("all", "Market open")), summary.get(("all", "At start"))
    if o_all and c_all:
        def read(lbl, t):
            n, m, e, fit, brier = t
            sig = "clearly" if abs(m) > e else "not clearly"
            side = "favorites won more often than priced" if m > 0 else "underdogs won more often than priced"
            return f"At {lbl}: {side} by {abs(100 * m):.1f} pts ({sig} outside the noise, {n} games); Brier {brier:.4f}."
        md.append("- " + read("the market open", o_all))
        md.append("- " + read("the start", c_all))
        md.append("- If the open is clearly off and the start isn't, an early-price edge exists but gets "
                  "corrected before the game, so the trade is to act early. If both look the same, the first price "
                  "isn't special.")
    else:
        md.append("- Not enough market-open data to compare.")
    md.append("")
    return md, open_calib, summary


# ---------------------------------------------------------------- 10-11. ESPN data

def parse_clock(s):
    s = str(s or "").strip()
    try:
        if ":" in s:
            m_, sec = s.split(":", 1)
            return int(m_) * 60 + float(sec)
        return float(s) if s else None
    except ValueError:
        return None


def parse_espn_game(sport, data, start_ts):
    comp = ((data.get("header") or {}).get("competitions") or [{}])[0]
    teams = {}
    for c in comp.get("competitors", []) or []:
        teams[c.get("homeAway")] = ((c.get("team") or {}).get("abbreviation") or "").upper()
    raw = list(data.get("plays") or [])
    if not raw:  # NFL keeps plays inside drives
        drives = data.get("drives") or {}
        for d in (drives.get("previous") or []):
            raw += d.get("plays") or []
        if isinstance(drives.get("current"), dict):
            raw += drives["current"].get("plays") or []
    plen, nper = PERIOD_SECONDS[sport], REG_PERIODS[sport]
    total = plen * nper
    parsed, n_wall = [], 0
    for p in raw:
        per = (p.get("period") or {}).get("number")
        clk = parse_clock((p.get("clock") or {}).get("displayValue"))
        hs, as_ = p.get("homeScore"), p.get("awayScore")
        if per is None or clk is None or hs is None or as_ is None:
            continue
        try:
            per, hs, as_ = int(per), int(hs), int(as_)
        except (TypeError, ValueError):
            continue
        wall = iso_ts(p.get("wallclock"))
        if wall is not None and not (start_ts - 3600 <= wall <= start_ts + 8 * 3600):
            wall = None
        n_wall += wall is not None
        parsed.append((per, clk, hs, as_, wall))
    # Which way does the clock run? Basketball/football clocks count DOWN, but
    # ESPN's hockey feed shows time ELAPSED in the period (found Dec 2026: the
    # NHL comeback table came out impossible). Decide per game from the data:
    # within each period, does the clock rise or fall from play to play?
    up = down = 0
    for a, b in zip(parsed, parsed[1:]):
        if a[0] == b[0] and a[1] != b[1]:
            if b[1] > a[1]:
                up += 1
            else:
                down += 1
    counts_up = up > down
    plays = []
    for per, clk, hs, as_, wall in parsed:
        ot = per > nper
        into = clk if counts_up else plen - clk          # seconds played in this period
        elapsed = total if ot else (per - 1) * plen + min(plen, max(0.0, into))
        plays.append({"elapsed": elapsed, "ot": ot, "hs": hs, "as": as_, "wall": wall})
    return {"home": teams.get("home", ""), "away": teams.get("away", ""), "plays": plays,
            "n_raw": len(raw), "n_wall": n_wall, "clock_up": counts_up}


def fetch_espn(rows):
    """Play-by-play for each game, keyed by event ticker, with the Kalshi
    market of the home and away team attached."""
    by_ev = defaultdict(list)
    for r in rows:
        by_ev[r["event_ticker"]].append(r)
    out, stats = {}, defaultdict(lambda: defaultdict(int))
    for i, (ev, rs) in enumerate(sorted(by_ev.items()), 1):
        if i % 500 == 0:
            log(f"[espn] {i}/{len(by_ev)} games")
        if len(rs) != 2:
            continue
        sport, eid = rs[0]["sport"], rs[0].get("espn_id")
        st = stats[sport]
        st["games"] += 1
        if not eid:
            st["no_espn_id"] += 1
            continue
        time.sleep(ESPN_PAUSE)
        try:
            resp = http.get(f"https://site.api.espn.com/apis/site/v2/sports/{ESPN_PATHS[sport]}/summary",
                            params={"event": eid}, timeout=20)
            resp.raise_for_status()
            data = resp.json()
        except Exception as e:
            st["fetch_error"] += 1
            if st["fetch_error"] <= 3:
                log(f"[espn] {sport} {eid} summary error: {e}")
            continue
        g = parse_espn_game(sport, data, iso_ts(rs[0]["start_utc"]))
        if not g["plays"]:
            st["no_plays"] += 1
            if st["no_plays"] <= 2:
                log(f"[espn] {sport} {eid}: no usable plays (raw plays {g['n_raw']}, top-level keys {sorted(data)[:12]})")
            continue
        if g["n_wall"] < 10:
            st["no_wallclock"] += 1
            if st["no_wallclock"] <= 2:
                log(f"[espn] {sport} {eid}: {len(g['plays'])} plays but only {g['n_wall']} with usable wallclock")
            continue
        side = {}
        for key in ("home", "away"):
            ab = g[key]
            names = {ab, ESPN_TO_KALSHI.get(sport, {}).get(ab, ab)}
            for r in rs:
                if r["team"] in names:
                    side[key] = r
        if len(side) == 1:  # one matched: the other market is the other team
            k = next(iter(side))
            other = "away" if k == "home" else "home"
            side[other] = rs[1] if side[k] is rs[0] else rs[0]
        if len(side) != 2 or side["home"] is side["away"]:
            st["team_match_failed"] += 1
            continue
        g["home_row"], g["away_row"] = side["home"], side["away"]
        st["usable"] += 1
        st["clock_counts_up" if g["clock_up"] else "clock_counts_down"] += 1
        out[ev] = g
    for sport, st in sorted(stats.items()):
        log(f"[espn] {sport}: " + ", ".join(f"{k} {v}" for k, v in st.items()))
    return out, stats


def minute_index(paths_out):
    idx = defaultdict(list)
    for t, ts, mins, mid in paths_out:
        idx[t].append((ts, mid))
    out = {}
    for t, v in idx.items():
        v.sort()
        out[t] = ([a for a, _ in v], [b for _, b in v])
    return out


def mid_before(px, t, max_stale=300):
    tsl, mids = px
    i = bisect.bisect_right(tsl, t) - 1
    if i >= 0 and t - tsl[i] <= max_stale:
        return mids[i]
    return None


def mid_after(px, t, max_wait=180):
    tsl, mids = px
    i = bisect.bisect_left(tsl, t)
    if i < len(tsl) and tsl[i] - t <= max_wait:
        return mids[i]
    return None


def checkpoints(sport):
    plen, nper = PERIOD_SECONDS[sport], REG_PERIODS[sport]
    total = plen * nper
    if sport == "nhl":
        return [("End of 1st period", plen), ("End of 2nd period", 2 * plen), ("5 min left", total - 300)]
    return [("End of Q1", plen), ("Halftime", 2 * plen), ("End of Q3", 3 * plen), ("5 min left", total - 300)]


# ---------------------------------------------------------------- 10. comebacks by score

def analyse_comebacks(espn, pxi, sports):
    recs = []
    for ev, g in espn.items():
        sport = g["home_row"]["sport"]
        plays = g["plays"]
        for label, cp in checkpoints(sport):
            state = None
            for p in plays:
                if not p["ot"] and p["elapsed"] <= cp:
                    state = p
            when = next((p["wall"] for p in plays if p["elapsed"] >= cp and p["wall"] is not None), None)
            if when is None:
                continue
            hs, as_ = (state["hs"], state["as"]) if state else (0, 0)
            if hs == as_:
                continue
            trail = g["home_row"] if hs < as_ else g["away_row"]
            px = pxi.get(trail["ticker"])
            price = mid_after(px, when, 300) if px else None
            if price is None or not (LIVE_LO <= price <= LIVE_HI):
                continue  # skip games already decided
            recs.append({"sport": sport, "event": ev, "checkpoint": label, "margin": abs(hs - as_),
                         "price": price, "won": trail["won"]})

    md = ["## 10. Comebacks by score: does Kalshi price trailing teams correctly?", "",
          "Score and game clock from ESPN play-by-play, lined up with Kalshi prices using each play's real-world time. "
          "At each checkpoint the TRAILING team's Kalshi price is compared with how often trailing teams in that spot "
          "actually won. Win rate above price = comebacks are underpriced (longshots too cheap). "
          f"Tied games and games already decided (trailing team under {int(LIVE_LO * 100)}¢) are left out. "
          "One row per game per checkpoint.", "",
          "| Sport | Checkpoint | Trailing by | Games | Avg trailing-team price | Win rate (95% CI) | Win rate − price (±1.96 SE) |",
          "|---|---|---|---|---|---|---|"]
    cells = []
    for s in sports:
        for label, _ in checkpoints(s):
            for lo_, hi_ in MARGIN_BINS[s]:
                v = [r for r in recs if r["sport"] == s and r["checkpoint"] == label and lo_ <= r["margin"] <= hi_]
                if len(v) < 25:
                    continue
                k = sum(r["won"] for r in v)
                wlo, whi = wilson(k, len(v))
                d = [r["won"] - r["price"] for r in v]
                m, e = mean(d), 1.96 * se(d)
                flag = " ⬆" if m - e > 0 else (" ⬇" if m + e < 0 else "")
                rng = f"{lo_}+" if hi_ >= 999 else (f"{lo_}" if lo_ == hi_ else f"{lo_}–{hi_}")
                cells.append((s, label, rng, len(v), mean([r["price"] for r in v]), k / len(v), m, e))
                md.append(f"| {s} | {label} | {rng} | {len(v)} | {pct(mean([r['price'] for r in v]))} | "
                          f"{pct(k / len(v))} ({pct(wlo)}–{pct(whi)}) | {pts(m)} (±{100 * e:.1f}){flag} |")
    md += ["", "⬆ = trailing teams won clearly MORE often than priced (comebacks underpriced). "
           "⬇ = clearly less often (comebacks overpriced).", ""]

    md += ["### All margins together, by checkpoint", "",
           "| Sport | Checkpoint | Games | Avg trailing-team price | Win rate | Win rate − price (±1.96 SE) |",
           "|---|---|---|---|---|---|"]
    pooled = []
    for s in sports + ["all"]:
        labels = [l for l, _ in checkpoints(s)] if s != "all" else ["End of Q1 / 1st period", "Halftime / 2nd period",
                                                                     "5 min left"]
        for label in labels:
            if s == "all":
                alias = {"End of Q1 / 1st period": {"End of Q1", "End of 1st period"},
                         "Halftime / 2nd period": {"Halftime", "End of 2nd period"},
                         "5 min left": {"5 min left"}}[label]
                v = [r for r in recs if r["checkpoint"] in alias]
            else:
                v = [r for r in recs if r["sport"] == s and r["checkpoint"] == label]
            if len(v) < 25:
                continue
            d = [r["won"] - r["price"] for r in v]
            m, e = mean(d), 1.96 * se(d)
            pooled.append((s, label, len(v), m, e))
            flag = " ⬆" if m - e > 0 else (" ⬇" if m + e < 0 else "")
            md.append(f"| {s} | {label} | {len(v)} | {pct(mean([r['price'] for r in v]))} | "
                      f"{pct(mean([r['won'] for r in v]))} | {pts(m)} (±{100 * e:.1f}){flag} |")
    md.append("")
    return md, recs, cells, pooled


# ---------------------------------------------------------------- 11. score volatility

def score_events(espn, pxi):
    evs, lag_sums = [], defaultdict(lambda: defaultdict(list))
    for ev, g in espn.items():
        sport = g["home_row"]["sport"]
        total = PERIOD_SECONDS[sport] * REG_PERIODS[sport]
        prev = None
        for p in g["plays"]:
            cur = (p["hs"], p["as"])
            if prev is not None and cur != prev and sum(cur) > sum(prev):
                dh, da = cur[0] - prev[0], cur[1] - prev[1]
                if (dh > 0) != (da > 0) and p["wall"] is not None:
                    row = g["home_row"] if dh > 0 else g["away_row"]
                    px = pxi.get(row["ticker"])
                    t = p["wall"]
                    pb = mid_before(px, t - REACT_BEFORE) if px else None
                    pa = mid_after(px, t + REACT_AFTER) if px else None
                    if pb is not None and pa is not None and LIVE_LO <= pb <= LIVE_HI:
                        pf = mid_after(px, t + REACT_FOLLOW, 300)
                        frac = p["elapsed"] / total
                        phase = ("Overtime" if p["ot"] else "Last 5 min" if p["elapsed"] >= total - 300
                                 else "First half" if frac < 0.5 else "Second half")
                        evs.append({"sport": sport, "event": ev, "pts": max(dh, da), "phase": phase,
                                    "pb": pb, "pa": pa, "pf": pf, "jump": pa - pb, "won": row["won"]})
                        # timing check: average price change in each minute around the play
                        for k in range(-3, 7):
                            a_ = mid_after(px, t + (k - 1) * 60, 90)
                            b_ = mid_after(px, t + k * 60, 90)
                            if a_ is not None and b_ is not None:
                                lag_sums[sport][k].append(b_ - a_)
            prev = cur
    return evs, lag_sums


def analyse_reaction(evs, lag_sums, sports):
    md = ["## 11. Score volatility: does the price move the right amount when someone scores?", "",
          "Every score change with a usable timestamp, while the game was still in doubt "
          f"(scoring team's price between {int(LIVE_LO * 100)}¢ and {int(LIVE_HI * 100)}¢ before the play). "
          f"Jump = scoring team's price {REACT_AFTER // 60} min after the play minus {REACT_BEFORE // 60} min before. "
          "Prices are bid/ask midpoints from minute data.", ""]

    md += ["### Timing check: does the jump show up right after the ESPN timestamp?", "",
           "Average change in the scoring team's price in each minute around the play. The biggest number should be "
           "at minute 0 or +1. If it shows up several minutes early or late, ESPN's clock and Kalshi's are out of line "
           "and the tables below are less reliable.", "",
           "| Sport | " + " | ".join(f"{k:+d} min" for k in range(-3, 7)) + " |", "|---|" + "---|" * 10]
    for s in sports:
        if lag_sums.get(s):
            md.append(f"| {s} | " + " | ".join(cents(mean(lag_sums[s][k])) if lag_sums[s][k] else "—"
                                              for k in range(-3, 7)) + " |")
    md.append("")

    md += ["### How volatile is the score, and how hard does the price react?", "",
           "| Sport | Games | Score changes per game | Avg points per score | Avg jump | Avg jump per point: first half | "
           "second half | last 5 min |", "|---|---|---|---|---|---|---|---|"]
    for s in sports:
        v = [e for e in evs if e["sport"] == s]
        if not v:
            continue
        ng = len({e["event"] for e in v})
        per_pt = {ph: mean([e["jump"] / e["pts"] for e in v if e["phase"] == ph])
                  for ph in ("First half", "Second half", "Last 5 min")}
        md.append(f"| {s} | {ng} | {len(v) / ng:.1f} | {mean([e['pts'] for e in v]):.2f} | {cents(mean([e['jump'] for e in v]))} | "
                  f"{cents(per_pt['First half'])} | {cents(per_pt['Second half'])} | {cents(per_pt['Last 5 min'])} |")
    md += ["", "Score changes per game only counts plays with a usable timestamp while the game was in doubt.", ""]

    md += ["### Was the jump the right size?", "",
           "Two checks, both clustered by game:", "",
           "- **Outcome slope:** regress (result − price after the jump) on the jump. Below 0 = bigger jumps are "
           "followed by teams winning LESS than their new price (overreaction). Above 0 = underreaction.",
           f"- **Follow-through slope:** regress the price change from {REACT_AFTER // 60} to {REACT_FOLLOW // 60} min "
           "after the play on the jump. Below 0 = the price drifts back (overreaction); above 0 = it keeps moving "
           "(underreaction).", "",
           "| Sport | Plays | Games | Outcome slope (±1.96 SE) | Follow-through slope (±1.96 SE) | Read |",
           "|---|---|---|---|---|---|"]
    fits = {}
    for s in sports + ["all"]:
        v = [e for e in evs if s == "all" or e["sport"] == s]
        f1 = cluster_ols([e["jump"] for e in v], [e["won"] - e["pa"] for e in v], [e["event"] for e in v])
        vf = [e for e in v if e["pf"] is not None]
        f2 = cluster_ols([e["jump"] for e in vf], [e["pf"] - e["pa"] for e in vf], [e["event"] for e in vf])
        if not f1:
            continue
        fits[s] = (f1, f2)

        def sig(f):
            return f and abs(f[1]) > 1.96 * f[2]
        over = [f for f in (f1, f2) if sig(f) and f[1] < 0]
        under = [f for f in (f1, f2) if sig(f) and f[1] > 0]
        read = ("overreacts" if over and not under else "underreacts" if under and not over
                else "mixed" if over and under else "no clear mis-sizing")
        md.append(f"| {s} | {f1[3]} | {f1[4]} | {f1[1]:+.2f} (±{1.96 * f1[2]:.2f}) | "
                  f"{(f'{f2[1]:+.2f} (±{1.96 * f2[2]:.2f})') if f2 else '—'} | {read} |")
    md.append("")

    md += ["### By size of the jump", "",
           "| Sport | Jump | Plays | Games | Avg price after | Win rate | Win rate − price after (±1.96 SE, clustered) | "
           "Avg follow-through |", "|---|---|---|---|---|---|---|---|"]
    binned = []
    for s in sports + ["all"]:
        for lo_, hi_ in JUMP_BINS:
            v = [e for e in evs if (s == "all" or e["sport"] == s) and lo_ <= e["jump"] < hi_]
            if len(v) < 50:
                continue
            m, sev = cluster_mean([e["won"] - e["pa"] for e in v], [e["event"] for e in v])
            fol = [e["pf"] - e["pa"] for e in v if e["pf"] is not None]
            label = "fell" if hi_ <= 0 else (f"{int(lo_ * 100)}–{int(hi_ * 100)}¢" if hi_ < 1 else f"{int(lo_ * 100)}¢+")
            binned.append((s, label, len(v), m, 1.96 * sev))
            flag = " ⬆" if m - 1.96 * sev > 0 else (" ⬇" if m + 1.96 * sev < 0 else "")
            md.append(f"| {s} | {label} | {len(v)} | {len({e['event'] for e in v})} | {pct(mean([e['pa'] for e in v]))} | "
                      f"{pct(mean([e['won'] for e in v]))} | {pts(m)} (±{100 * 1.96 * sev:.1f}){flag} | {cents(mean(fol))} |")
    md += ["", "\"Fell\" = the scoring team's price went down anyway (another score or noise inside the window).", ""]
    return md, fits, binned


def plain_read_scores(pooled, fits, espn_stats):
    md = ["### Plain-language read for sections 10–11", ""]
    usable = {s: st.get("usable", 0) for s, st in espn_stats.items()}
    md.append("- Games with usable ESPN play-by-play: " + ", ".join(f"{s.upper()} {n}/{espn_stats[s]['games']}"
                                                                    for s, n in sorted(usable.items())) + ".")
    up = [p for p in pooled if p[0] == "all" and p[3] - p[4] > 0]
    down = [p for p in pooled if p[0] == "all" and p[3] + p[4] < 0]
    if pooled:
        md.append(f"- Comebacks: of {len([p for p in pooled if p[0] == 'all'])} all-sport checkpoints, {len(up)} show "
                  f"trailing teams winning clearly more often than priced and {len(down)} clearly less often.")
    if "all" in fits:
        f1, f2 = fits["all"]
        md.append(f"- Reaction to scoring (all sports): outcome slope {f1[1]:+.2f} (±{1.96 * f1[2]:.2f})"
                  + (f", follow-through slope {f2[1]:+.2f} (±{1.96 * f2[2]:.2f})" if f2 else "")
                  + ". Below zero = overreaction to scores, above zero = underreaction, "
                  "inside the ± range = the market sizes its reaction about right.")
    md.append("- Check the timing table first: if the jump doesn't land at minute 0 or +1, the score-to-price lineup "
              "is off and section 11 should be read with caution.")
    md.append("- No fees included. An edge smaller than about 2¢ per contract is unlikely to survive Kalshi's taker fee.")
    md.append("")
    return md


# ---------------------------------------------------------------- 9-11 charts

def charts_new(open_calib, pre_summary, cells, binned, lag_sums, sports):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    if open_calib or pre_summary:
        fig, axes = plt.subplots(1, 2, figsize=(12, 5))
        if open_calib:
            ax = axes[0]
            ax.errorbar([100 * c[0] for c in open_calib], [100 * c[1] for c in open_calib],
                        yerr=[[100 * (c[1] - c[2]) for c in open_calib], [100 * (c[3] - c[1]) for c in open_calib]],
                        fmt="o-", label="market open")
            ax.plot([0, 100], [0, 100], "k--", lw=1, label="perfect calibration")
            ax.set_xlabel("Kalshi price at market open (¢)")
            ax.set_ylabel("actual win rate (%)")
            ax.set_title("Calibration at the true market open")
            ax.grid(alpha=0.3)
            ax.legend()
        ax = axes[1]
        for i, s in enumerate(sports + ["all"]):
            pts_ = [(j, pre_summary[(s, p)]) for j, p in enumerate(PREGAME_POINTS) if (s, p) in pre_summary]
            if pts_:
                ax.errorbar([j + 0.08 * (i - 1.5) for j, _ in pts_], [100 * t[1] for _, t in pts_],
                            yerr=[100 * t[2] for _, t in pts_], fmt="o-", label=s.upper(), capsize=3)
        ax.axhline(0, color="k", lw=1)
        ax.set_xticks(range(len(PREGAME_POINTS)))
        ax.set_xticklabels(PREGAME_POINTS, fontsize=8)
        ax.set_ylabel("favorite win rate − price (pts)")
        ax.set_title("Is the favorite mispriced, and does it change before the game?")
        ax.grid(alpha=0.3)
        ax.legend(fontsize=8)
        fig.tight_layout()
        fig.savefig(OUT_DIR / "pregame_open_vs_start.png", dpi=130)
        plt.close(fig)

    if cells:
        cs_ = sorted({c[0] for c in cells})
        fig, axes = plt.subplots(1, len(cs_), figsize=(5 * len(cs_), 4.8), squeeze=False)
        for ax, s in zip(axes[0], cs_):
            for label in [l for l, _ in checkpoints(s)]:
                v = [c for c in cells if c[0] == s and c[1] == label]
                if v:
                    ax.errorbar([100 * c[4] for c in v], [100 * c[5] for c in v], yerr=[100 * c[7] for c in v],
                                fmt="o", label=label, capsize=2)
            ax.plot([0, 60], [0, 60], "k--", lw=1)
            ax.set_xlim(0, 60)
            ax.set_ylim(0, 60)
            ax.set_xlabel("trailing team's Kalshi price (¢)")
            ax.set_ylabel("trailing team's actual win rate (%)")
            ax.set_title(f"{s.upper()}: above the line = comebacks underpriced")
            ax.grid(alpha=0.3)
            ax.legend(fontsize=7)
        fig.tight_layout()
        fig.savefig(OUT_DIR / "comebacks_by_score.png", dpi=130)
        plt.close(fig)

    if binned or lag_sums:
        fig, axes = plt.subplots(1, 2, figsize=(12, 4.6))
        for s in sports:
            if lag_sums.get(s):
                ks = [k for k in range(-3, 7) if lag_sums[s][k]]
                axes[0].plot(ks, [100 * mean(lag_sums[s][k]) for k in ks], "o-", label=s.upper())
        axes[0].axvline(0, color="k", lw=0.8)
        axes[0].set_xlabel("minutes after the scoring play (ESPN timestamp)")
        axes[0].set_ylabel("avg price change that minute (¢)")
        axes[0].set_title("Timing check: when does the price react?")
        axes[0].grid(alpha=0.3)
        axes[0].legend()
        labels = [b[1] for b in binned if b[0] == "all"]
        for i, s in enumerate(sports + ["all"]):
            v = [b for b in binned if b[0] == s]
            if v:
                xs = [labels.index(b[1]) + 0.1 * (i - 1.5) for b in v if b[1] in labels]
                axes[1].errorbar(xs, [100 * b[3] for b in v if b[1] in labels],
                                 yerr=[100 * b[4] for b in v if b[1] in labels], fmt="o", label=s.upper(), capsize=3)
        axes[1].axhline(0, color="k", lw=1)
        axes[1].set_xticks(range(len(labels)))
        axes[1].set_xticklabels(labels)
        axes[1].set_xlabel("scoring team's price jump")
        axes[1].set_ylabel("win rate − price after jump (pts)")
        axes[1].set_title("Below 0 = overreaction, above 0 = underreaction")
        axes[1].grid(alpha=0.3)
        axes[1].legend(fontsize=8)
        fig.tight_layout()
        fig.savefig(OUT_DIR / "score_reaction.png", dpi=130)
        plt.close(fig)


def run_new_sections(rows, paths_out):
    """Sections 9-11. Returns markdown lines."""
    sports = sorted({r["sport"] for r in rows})
    md = []
    try:
        pre = fetch_pregame(rows)
        recs = pregame_records(rows, pre)
        with open(OUT_DIR / "pregame_points.csv", "w", newline="") as f:
            if recs:
                w = csv.DictWriter(f, fieldnames=list(recs[0].keys()))
                w.writeheader()
                w.writerows(recs)
        pmd, open_calib, pre_summary = analyse_pregame(recs, sports)
        md += pmd
    except Exception as e:
        log(f"Section 9 FAILED: {type(e).__name__}: {e}\n{traceback.format_exc()}")
        md += ["## 9. Market-open test", "", f"Failed: {type(e).__name__}: {e}. See debug.txt.", ""]
        open_calib, pre_summary = [], {}
    try:
        espn, espn_stats = fetch_espn(rows)
        pxi = minute_index(paths_out)
        cmd, crecs, cells, pooled = analyse_comebacks(espn, pxi, sports)
        evs, lag_sums = score_events(espn, pxi)
        with gzip.open(OUT_DIR / "score_events.csv.gz", "wt", newline="") as f:
            if evs:
                w = csv.DictWriter(f, fieldnames=list(evs[0].keys()))
                w.writeheader()
                w.writerows(evs)
        rmd, fits, binned = analyse_reaction(evs, lag_sums, sports)
        md += cmd + rmd + plain_read_scores(pooled, fits, espn_stats)
    except Exception as e:
        log(f"Sections 10-11 FAILED: {type(e).__name__}: {e}\n{traceback.format_exc()}")
        md += ["## 10–11. Score-based tests", "", f"Failed: {type(e).__name__}: {e}. See debug.txt.", ""]
        cells, binned, lag_sums = [], [], {}
    try:
        charts_new(open_calib, pre_summary, cells, binned, lag_sums, sports)
    except Exception as e:
        log(f"Section 9-11 charts FAILED: {e}")
    md += ["![open vs start](pregame_open_vs_start.png)", "", "![comebacks by score](comebacks_by_score.png)", "",
           "![score reaction](score_reaction.png)", ""]
    return md


# ---------------------------------------------------------------- main

def write_outputs(rows, paths_out):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    if rows:
        fields = list(rows[0].keys())
        with open(OUT_DIR / "market_summary.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            w.writerows(rows)
    with gzip.open(OUT_DIR / "paths.csv.gz", "wt", newline="") as f:
        w = csv.writer(f)
        w.writerow(["ticker", "end_period_ts", "minutes_from_start", "mid"])
        w.writerows(paths_out)


def main():
    log(f"Research run at {datetime.now(timezone.utc).isoformat()}")
    rows, paths_out = collect()
    log(f"{len(rows)} markets kept across {len({r['event_ticker'] for r in rows})} games")
    write_outputs(rows, paths_out)
    if not rows:
        md = ["# In-game Kalshi price paths", "", "No usable games were collected. See debug.txt."]
    else:
        md, groups, test2, test3, calib = analyse(rows)
        md += scan_log_check()
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        dyn_md, dyn_charts = analyse_dynamics(rows, paths_out)
        md += dyn_md
        md += run_new_sections(rows, paths_out)
        md += ["## Charts", "", "![dip rates](dip_rate_vs_fair.png)", "", "![snap-back](snapback.png)", "",
               "![calibration](opening_calibration.png)", "", "![examples](example_paths.png)", ""] + dyn_charts
        charts(groups, test2, test3, calib, rows, paths_out)
    (OUT_DIR / "research_summary.md").write_text("\n".join(md))
    (OUT_DIR / "debug.txt").write_text("\n".join(debug) + "\n")
    log("Done.")


if __name__ == "__main__":
    main()
