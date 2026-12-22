# Kalshi Edge Finder

Do prices on Kalshi's sports markets systematically misprice games? This
project looks at that question two ways:

1. **Research:** a study of how Kalshi prices behaved before and during
   3,475 finished NBA, NFL, and NHL games.
2. **Live scanner:** a daily job that compares Kalshi prices with a
   sportsbook benchmark and logs favorites that look underpriced after costs.

**New here?** Read the results table below, then the
[full results](data/research/research_summary.md). To see how the code fits
together, go to [Project layout](#project-layout).

## Research

**[Read the full results](data/research/research_summary.md)** (tables,
charts, and method notes for every test)

The sample covers 1,436 NBA, 397 NFL, and 1,642 NHL games over the 450 days
ending November 5, 2026. Preseason and exhibition games are excluded.

| Question | What the data shows | Details |
|---|---|---|
| Is the price right at the start of the game? | Close to it. Favorites won 1.1 points less often than priced, which is within the noise (95% CI: -2.7 to +0.4). | [Section 4](data/research/research_summary.md#4-is-the-opening-price-itself-well-calibrated), [Section 9](data/research/research_summary.md#9-is-there-an-edge-in-the-first-price-kalshi-sets) |
| Is the first price Kalshi posts less accurate? | Slightly, as a forecast (Brier score 0.2246 on 3,119 games vs. 0.2203 at the start on all 3,475; lower is better), but with no clear lean toward favorites or underdogs. | [Section 9](data/research/research_summary.md#9-is-there-an-edge-in-the-first-price-kalshi-sets) |
| Does buying a team after its price dips make money? | No. Across 10 all-sport tests, none showed a clear profit and 5 showed a clear loss, before fees. | [Section 3](data/research/research_summary.md#3-snap-back-test-after-a-dip-does-the-team-win-more-often-than-its-price-said) |
| Are comebacks underpriced? | No clear sign of it. At all 3 all-sport checkpoints, trailing teams won about as often as their price implied. | [Section 10](data/research/research_summary.md#10-comebacks-by-score-does-kalshi-price-trailing-teams-correctly) |
| Does the price overreact when a team scores? | Not overall. NFL and NHL prices drift back slightly after a score. | [Section 11](data/research/research_summary.md#11-score-volatility-does-the-price-move-the-right-amount-when-someone-scores) |

**Takeaway:** Kalshi's prices were close to fair in this sample, and no
all-sport test turned up a clear profit from simply buying a favorite, an
underdog, or a dip.

![Calibration of Kalshi pregame prices](data/research/opening_calibration.png)

*Each dot is a price range. Dots on the dashed line mean teams won exactly as
often as their price implied. "Opening price" in this chart is the last quote
before the game started.*

## Live scanner

**Thesis:** sportsbooks actively manage their lines, which pulls prices toward
fair value. Kalshi's price comes from its order book, so fan sentiment may
stay in the price longer, especially in thinner markets.

Once a day the scanner:

1. Pulls NFL, NBA, and NHL moneylines for games starting in the next 24 hours.
   (MLB is supported but paused for the off-season.)
2. Removes the bookmaker's margin from each line and combines the books into
   one fair probability, weighted heavily toward exchanges and sharp books.
   Games quoted only by soft books are skipped.
3. Matches each game to Kalshi's "home team wins" market.
4. Logs the home team if the benchmark makes it the favorite, Kalshi prices it
   below 50¢, and at least a 1% edge is left after the fee and spread. Each
   game is logged once.

Signals go to [`data/scan_log.csv`](data/scan_log.csv). A separate paper-trading
step, run on demand, settles them with flat and fractional Kelly sizing. No real
orders are placed.

**Status (December 21, 2026):** the log holds 3 signals, all from before the
current benchmark was introduced on November 4, 2026. The scanner has not
logged a new one since.

## Limitations

- **Few live signals so far.** Three signals are too few to say whether the
  scanner makes money, and two of them were logged after the game had started.
- **Only home favorites are checked.** The scanner looks at the home team's
  market, so an underpriced away favorite is not logged.
- **Games in progress are not filtered out.** The scan can include games that
  started in the last 12 hours, when prices reflect the score.
- **The sportsbook benchmark is not the true probability.** The scanner
  measures disagreement between two markets, and either one could be wrong.
- **Thin markets are hard to trade.** Paper trades assume a fill at the quoted
  ask, so real results would likely be worse.
- **The research runs many tests.** A few results would look significant by
  chance alone, so isolated ones should be read with caution.
- **Research profit figures leave out Kalshi's fees.**

## Project layout

The scripts are in the main folder, their output is in `data/`, and the
scheduled jobs are in `.github/workflows/`.

### Research

| File | Purpose |
|---|---|
| [`research_price_paths.py`](research_price_paths.py) | Pulls finished games from Kalshi and ESPN, runs every test, and writes the tables and charts |
| [`data/research/research_summary.md`](data/research/research_summary.md) | **Full results:** 11 sections of tables, with charts at the end |
| [`data/research/market_summary.csv`](data/research/market_summary.csv) | The underlying data, one row per team per game (6,950 rows) |
| `data/research/*.png` | The charts shown in the results |
| [`data/research/debug.txt`](data/research/debug.txt) | Run log, including how many games were skipped and why |

### Live scanner

| File | Purpose |
|---|---|
| [`run_daily_scan.py`](run_daily_scan.py) | **Start here.** Runs the scan, matches games to Kalshi markets, and logs signals |
| [`odds_client.py`](odds_client.py) | Gets sportsbook and exchange lines from The Odds API |
| [`devig.py`](devig.py) | Removes the bookmaker's margin (multiplicative or Shin's method) and builds the sharp-weighted benchmark |
| [`kalshi_client.py`](kalshi_client.py) | Gets Kalshi markets and prices, and calculates the trading fee. Also used by the research |
| [`edge_engine.py`](edge_engine.py) | Compares the benchmark with Kalshi's price and subtracts the fee and spread |
| [`team_aliases.py`](team_aliases.py) | Team names and abbreviations used to match games across sources |
| [`data/scan_log.csv`](data/scan_log.csv) | Every signal logged so far |
| [`data/last_run_debug.txt`](data/last_run_debug.txt) | What the latest scan checked, including games that did not qualify |

### Tracking results

| File | Purpose |
|---|---|
| [`backfill_outcomes.py`](backfill_outcomes.py) | Adds final results from ESPN to the logged signals |
| [`espn_client.py`](espn_client.py) | Gets final scores from ESPN for `backfill_outcomes.py` |
| [`paper_trade.py`](paper_trade.py) | Simulates a trade on every settled signal |
| [`kelly.py`](kelly.py) | Sizes the simulated trades (quarter Kelly, with caps per bet and per day) |
| [`data/paper_trade_results.csv`](data/paper_trade_results.csv) | The simulated trades and running totals |
| [`export_to_excel.py`](export_to_excel.py) | Builds a spreadsheet of the signals and paper trades |

### Automation and extras

| File | Purpose |
|---|---|
| [`daily_scan.yml`](.github/workflows/daily_scan.yml) | Runs the scan once a day and saves the log |
| [`export_excel.yml`](.github/workflows/export_excel.yml) | On demand: adds results, runs the paper trades, and builds the spreadsheet |
| [`research_price_paths.yml`](.github/workflows/research_price_paths.yml) | On demand: reruns the research |
| [`notebook.ipynb`](notebook.ipynb) | Early walkthrough of the method on **made-up data**. Its results are not findings |
| [`requirements.txt`](requirements.txt) | Python packages needed |

## Run it

The GitHub Actions jobs use Python 3.12.

```bash
pip install -r requirements.txt
```

**Daily scan** (needs a free key from https://the-odds-api.com):

```bash
export ODDS_API_KEY=your_key
python run_daily_scan.py
```

**Track results** (no key needed; run in this order):

```bash
python backfill_outcomes.py
python paper_trade.py
python export_to_excel.py   # writes data/predictions.xlsx
```

**Research** (no key needed). These settings match the published sample. The
last full run took about two and a half hours, and a new run overwrites the
files in `data/research/`:

```bash
MAX_GAMES_PER_SPORT=2000 RESEARCH_END_DATE=2026-11-05 python research_price_paths.py
```
