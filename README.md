# Kalshi Edge Finder

Do prices on Kalshi's sports markets systematically misprice games? This
project looks at that question two ways:

1. **Research:** a study of how Kalshi prices behaved before and during
   3,475 finished NBA, NFL, and NHL games.
2. **Live scanner:** a daily job that compares Kalshi prices with a
   sportsbook benchmark and logs favorites that look underpriced after costs.

## Research

**[Read the full results](data/research/research_summary.md)** (tables,
charts, and method notes for every test)

The sample covers 1,436 NBA, 397 NFL, and 1,642 NHL games over the 450 days
ending November 5, 2026. Preseason and exhibition games are excluded.

| Question | What the data shows |
|---|---|
| Is the price right at the start of the game? | Close to it. Favorites won 1.1 points less often than priced, which is within the noise (95% CI: -2.7 to +0.4). |
| Is the first price Kalshi posts less accurate? | Slightly, as a forecast (Brier score 0.2246 on 3,119 games vs. 0.2203 at the start on all 3,475), but with no clear lean toward favorites or underdogs. |
| Does buying a team after its price dips make money? | No. Across 10 all-sport tests, none showed a clear profit and 5 showed a clear loss, before fees. |
| Are comebacks underpriced? | No clear sign of it. At all 3 all-sport checkpoints, trailing teams won about as often as their price implied. |
| Does the price overreact when a team scores? | Not overall. NFL and NHL prices drift back slightly after a score. |

**Takeaway:** Kalshi's prices were close to fair in this sample, and no
all-sport test turned up a clear profit from simply buying a favorite, an
underdog, or a dip.

![Calibration of Kalshi pregame prices](data/research/opening_calibration.png)

## Live scanner

**Thesis:** sportsbooks actively manage their lines, which pulls prices toward
fair value. Kalshi's price comes from its order book, so fan sentiment may
stay in the price longer, especially in thinner markets.

Each day the scanner:

1. Pulls NFL, NBA, and NHL moneylines for today and tomorrow.
2. Removes the bookmaker's margin from each line and combines the books into
   one fair probability, weighted heavily toward exchanges and sharp books.
3. Matches each game to its Kalshi market.
4. Logs a team only if the benchmark makes it the favorite, Kalshi prices it
   below 50¢, and at least a 1% edge is left after the fee and spread.

Signals go to [`data/scan_log.csv`](data/scan_log.csv). A paper-trading script
then tracks them with flat and fractional Kelly sizing. No real orders are placed.

## Limitations

- **Few live signals so far.** The scanner's log is too small to say whether
  its signals make money.
- **The sportsbook benchmark is not the true probability.** The scanner
  measures disagreement between two markets, and either one could be wrong.
- **Thin markets are hard to trade.** Paper trades assume a fill at the quoted
  ask, so real results would likely be worse.
- **The research runs many tests.** A few results would look significant by
  chance alone, so isolated ones should be read with caution.
- **Research profit figures leave out Kalshi's fees.**

## Project layout

| File | Purpose |
|---|---|
| `research_price_paths.py` | Runs the research and writes everything in `data/research/` |
| `run_daily_scan.py` | Runs the daily scan |
| `edge_engine.py` | Matches games across sources and computes edge after fees and spread |
| `devig.py` | Removes bookmaker margin (multiplicative and Shin's method) and builds the sharp-weighted benchmark |
| `kalshi_client.py`, `odds_client.py`, `espn_client.py` | Pull data from Kalshi, The Odds API, and ESPN |
| `team_aliases.py` | Team names and abbreviations used for matching |
| `backfill_outcomes.py` | Adds final results to logged signals |
| `paper_trade.py`, `kelly.py` | Simulate trades and size positions |
| `export_to_excel.py` | Exports the log to a spreadsheet |
| `notebook.ipynb` | Early walkthrough of the method, using synthetic data |

## Run it

```bash
pip install -r requirements.txt

# Research (Kalshi and ESPN data, no API key needed)
python research_price_paths.py

# Daily scan (free key from https://the-odds-api.com)
export ODDS_API_KEY=your_key
python run_daily_scan.py
```

Both also run through GitHub Actions: the scan daily, the research on demand.
