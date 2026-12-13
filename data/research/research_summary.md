# In-game Kalshi price paths: dip and snap-back research

Generated 2026-12-13 05:17 UTC. Sports: nba, nhl, nfl. Up to 2000 games per sport, lookback 450 days ending 2026-11-05, seed 42.

In sections 1–8, "opening price" means the last quote before the game starts. Section 9 uses the true opening price, the first quote after the market opened.

## Sample

| Sport | Games | Median in-game minutes | Median opening spread |
|---|---|---|---|
| nba | 1436 | 140 | 1.0¢ |
| nfl | 397 | 177 | 1.0¢ |
| nhl | 1642 | 155 | 1.0¢ |
| all | 3475 | 151 | 1.0¢ |

## 1. How far do prices move below the opening price?

"Never below open" allows a 1¢ wobble. "Winners" columns only count teams that went on to win, since a losing team always ends near 0.

| Sport | Side | Games | Never below open | Dip ≥3 | Dip ≥5 | Dip ≥10 | Dip ≥15 | Winners: never below | Winners: dip ≥5 | Winners: dip ≥10 |
|---|---|---|---|---|---|---|---|---|---|---|
| nba | favorite | 1436 | 11.7% | 82.9% | 77.6% | 67.4% | 60.2% | 17.0% | 67.6% | 52.7% |
| nba | underdog | 1436 | 4.9% | 93.0% | 89.8% | 76.9% | 64.8% | 15.4% | 71.2% | 51.1% |
| nfl | favorite | 397 | 8.1% | 87.2% | 82.1% | 73.6% | 64.2% | 12.4% | 72.6% | 59.5% |
| nfl | underdog | 397 | 3.5% | 94.7% | 91.2% | 81.6% | 70.3% | 10.1% | 75.4% | 55.8% |
| nhl | favorite | 1642 | 11.9% | 82.5% | 76.4% | 68.3% | 65.0% | 20.9% | 58.7% | 46.2% |
| nhl | underdog | 1642 | 12.5% | 80.5% | 76.6% | 74.7% | 71.0% | 27.0% | 50.8% | 47.2% |
| all | favorite | 3475 | 11.4% | 83.2% | 77.6% | 68.5% | 62.9% | 18.1% | 64.4% | 50.8% |
| all | underdog | 3475 | 8.3% | 87.3% | 83.7% | 76.4% | 68.3% | 21.2% | 60.5% | 49.5% |

### By opening price (all sports, one market per game per side)

| Opening price | Games | Win rate | Never below open | Dip ≥5 | Dip ≥10 | Winners: dip ≥5 |
|---|---|---|---|---|---|---|
| 0–20¢ | 375 | 14.1% | 3.2% | 89.9% | 57.1% | 62.3% |
| 20–30¢ | 485 | 23.1% | 4.5% | 90.7% | 84.1% | 65.2% |
| 30–40¢ | 964 | 37.2% | 9.1% | 86.1% | 82.4% | 64.3% |
| 40–50¢ | 1637 | 46.8% | 10.2% | 78.9% | 75.1% | 58.1% |
| 50–60¢ | 1626 | 52.8% | 10.5% | 79.2% | 72.3% | 61.0% |
| 60–70¢ | 989 | 63.1% | 9.7% | 80.9% | 70.4% | 69.9% |
| 70–80¢ | 486 | 76.1% | 10.9% | 76.5% | 66.7% | 69.2% |
| 80–100¢ | 388 | 85.8% | 19.3% | 63.1% | 50.3% | 57.1% |

## 2. Do prices dip more often than a fair market would?

Fair bound = average of (1 − p0) / (1 − (p0 − dip)). Real rates clearly ABOVE the bound mean overreaction. Rates below it are expected even in a fair market, because prices jump and minute closes miss some lows. A losing team counts as reaching every level, because it settles at $0 even when the last quote was higher.

| Sport | Side | Dip | Games | Actual dip rate (95% CI) | Fair bound | Actual − bound |
|---|---|---|---|---|---|---|
| nba | favorite | 3¢ | 1436 | 82.9% (80.9%–84.8%) | 89.2% | -6.3 pts |
| nba | favorite | 5¢ | 1436 | 77.7% (75.5%–79.8%) | 83.5% | -5.8 pts |
| nba | favorite | 10¢ | 1436 | 67.5% (65.0%–69.9%) | 72.4% | -4.9 pts |
| nba | favorite | 15¢ | 1436 | 60.2% (57.7%–62.7%) | 64.2% | -4.0 pts |
| nba | favorite | 20¢ | 1436 | 53.1% (50.5%–55.6%) | 57.8% | -4.7 pts |
| nba | underdog | 3¢ | 1436 | 93.2% (91.8%–94.4%) | 95.6% | -2.4 pts |
| nba | underdog | 5¢ | 1436 | 90.5% (88.9%–91.9%) | 92.6% | -2.1 pts |
| nba | underdog | 10¢ | 1436 | 79.9% (77.7%–81.9%) | 82.7% | -2.8 pts |
| nba | underdog | 15¢ | 1436 | 67.7% (65.2%–70.1%) | 70.8% | -3.1 pts |
| nba | underdog | 20¢ | 1436 | 56.0% (53.4%–58.5%) | 58.6% | -2.6 pts |
| nfl | favorite | 3¢ | 397 | 87.2% (83.5%–90.1%) | 90.7% | -3.6 pts |
| nfl | favorite | 5¢ | 397 | 82.1% (78.0%–85.6%) | 85.6% | -3.5 pts |
| nfl | favorite | 10¢ | 397 | 73.6% (69.0%–77.6%) | 75.1% | -1.6 pts |
| nfl | favorite | 15¢ | 397 | 64.2% (59.4%–68.8%) | 67.1% | -2.9 pts |
| nfl | favorite | 20¢ | 397 | 58.2% (53.3%–62.9%) | 60.7% | -2.5 pts |
| nfl | underdog | 3¢ | 397 | 95.0% (92.3%–96.7%) | 95.6% | -0.6 pts |
| nfl | underdog | 5¢ | 397 | 91.4% (88.3%–93.8%) | 92.9% | -1.4 pts |
| nfl | underdog | 10¢ | 397 | 84.1% (80.2%–87.4%) | 86.3% | -2.1 pts |
| nfl | underdog | 15¢ | 397 | 72.8% (68.2%–76.9%) | 75.3% | -2.5 pts |
| nfl | underdog | 20¢ | 397 | 63.2% (58.4%–67.8%) | 66.4% | -3.2 pts |
| nhl | favorite | 3¢ | 1642 | 82.6% (80.7%–84.3%) | 93.2% | -10.6 pts |
| nhl | favorite | 5¢ | 1642 | 76.6% (74.4%–78.5%) | 89.1% | -12.6 pts |
| nhl | favorite | 10¢ | 1642 | 69.5% (67.2%–71.7%) | 80.4% | -10.9 pts |
| nhl | favorite | 15¢ | 1642 | 66.8% (64.5%–69.0%) | 73.3% | -6.4 pts |
| nhl | favorite | 20¢ | 1642 | 60.7% (58.3%–63.0%) | 67.3% | -6.6 pts |
| nhl | underdog | 3¢ | 1642 | 82.0% (80.0%–83.8%) | 95.0% | -13.1 pts |
| nhl | underdog | 5¢ | 1642 | 78.7% (76.7%–80.7%) | 92.0% | -13.3 pts |
| nhl | underdog | 10¢ | 1642 | 77.2% (75.1%–79.1%) | 85.2% | -8.0 pts |
| nhl | underdog | 15¢ | 1642 | 74.1% (71.9%–76.2%) | 79.4% | -5.2 pts |
| nhl | underdog | 20¢ | 1642 | 67.5% (65.2%–69.7%) | 74.2% | -6.8 pts |
| all | favorite | 3¢ | 3475 | 83.3% (82.0%–84.5%) | 91.2% | -8.0 pts |
| all | favorite | 5¢ | 3475 | 77.7% (76.3%–79.0%) | 86.4% | -8.7 pts |
| all | favorite | 10¢ | 3475 | 69.1% (67.6%–70.6%) | 76.5% | -7.4 pts |
| all | favorite | 15¢ | 3475 | 63.8% (62.2%–65.4%) | 68.8% | -5.0 pts |
| all | favorite | 20¢ | 3475 | 57.2% (55.6%–58.9%) | 62.6% | -5.4 pts |
| all | underdog | 3¢ | 3475 | 88.1% (87.0%–89.1%) | 95.3% | -7.2 pts |
| all | underdog | 5¢ | 3475 | 85.1% (83.8%–86.2%) | 92.4% | -7.3 pts |
| all | underdog | 10¢ | 3475 | 79.1% (77.7%–80.4%) | 84.3% | -5.2 pts |
| all | underdog | 15¢ | 3475 | 71.3% (69.8%–72.8%) | 75.4% | -4.0 pts |
| all | underdog | 20¢ | 3475 | 62.2% (60.6%–63.8%) | 66.9% | -4.6 pts |

⬆ = the whole confidence interval sits above the fair bound.

## 3. Snap-back test: after a dip, does the team win more often than its price said?

For games whose price touched each dip level: win rate vs. the average price at first touch. In a fair market these match. "Buy-the-dip P&L" = buy YES at the ask at first touch and hold to settlement, per contract, before fees.

| Sport | Side | Dip | Touches | Win rate after touch | Avg touch price | Win rate − price | Buy-the-dip P&L (±1.96 SE) |
|---|---|---|---|---|---|---|---|
| nba | favorite | 3¢ | 1191 | 62.4% | 63.6% | -1.2 pts | -1.8¢ (±2.6¢) |
| nba | favorite | 5¢ | 1115 | 59.9% | 61.1% | -1.1 pts | -1.7¢ (±2.8¢) |
| nba | favorite | 10¢ | 968 | 53.8% | 55.3% | -1.5 pts | -2.1¢ (±3.0¢) |
| nba | favorite | 15¢ | 864 | 48.3% | 49.2% | -1.0 pts | -1.6¢ (±3.2¢) |
| nba | favorite | 20¢ | 761 | 41.3% | 43.4% | -2.2 pts | -2.9¢ (±3.4¢) |
| nba | underdog | 3¢ | 1336 | 26.3% | 26.1% | +0.3 pts | -0.3¢ (±2.3¢) |
| nba | underdog | 5¢ | 1289 | 24.7% | 24.3% | +0.5 pts | -0.1¢ (±2.3¢) |
| nba | underdog | 10¢ | 1104 | 20.7% | 20.5% | +0.2 pts | -0.4¢ (±2.3¢) |
| nba | underdog | 15¢ | 930 | 16.7% | 17.2% | -0.5 pts | -1.2¢ (±2.3¢) |
| nba | underdog | 20¢ | 737 | 13.3% | 14.1% | -0.9 pts | -1.5¢ (±2.4¢) |
| nfl | favorite | 3¢ | 346 | 60.1% | 61.2% | -1.1 pts | -1.7¢ (±5.1¢) |
| nfl | favorite | 5¢ | 326 | 57.7% | 58.6% | -1.0 pts | -1.7¢ (±5.3¢) |
| nfl | favorite | 10¢ | 292 | 52.7% | 53.2% | -0.5 pts | -1.2¢ (±5.6¢) |
| nfl | favorite | 15¢ | 255 | 45.9% | 47.4% | -1.5 pts | -2.2¢ (±6.0¢) |
| nfl | favorite | 20¢ | 231 | 40.3% | 41.9% | -1.7 pts | -2.4¢ (±6.3¢) |
| nfl | underdog | 3¢ | 376 | 31.4% | 28.4% | +2.9 pts | +2.3¢ (±4.6¢) |
| nfl | underdog | 5¢ | 362 | 28.7% | 26.6% | +2.1 pts | +1.4¢ (±4.6¢) |
| nfl | underdog | 10¢ | 324 | 23.8% | 22.2% | +1.6 pts | +0.8¢ (±4.5¢) |
| nfl | underdog | 15¢ | 279 | 20.1% | 18.5% | +1.6 pts | +0.9¢ (±4.6¢) |
| nfl | underdog | 20¢ | 232 | 15.1% | 14.6% | +0.5 pts | -0.2¢ (±4.5¢) |
| nhl | favorite | 3¢ | 1354 | 47.7% | 49.5% | -1.7 pts | -3.0¢ (±2.6¢) |
| nhl | favorite | 5¢ | 1254 | 43.6% | 45.6% | -2.0 pts | -3.4¢ (±2.7¢) |
| nhl | favorite | 10¢ | 1121 | 38.4% | 41.1% | -2.7 pts | -4.1¢ (±2.8¢) |
| nhl | favorite | 15¢ | 1067 | 36.3% | 38.3% | -2.0 pts | -3.2¢ (±2.8¢) |
| nhl | favorite | 20¢ | 954 | 30.0% | 31.8% | -1.8 pts | -3.0¢ (±2.8¢) |
| nhl | underdog | 3¢ | 1321 | 31.3% | 31.4% | -0.1 pts | -1.5¢ (±2.5¢) |
| nhl | underdog | 5¢ | 1258 | 28.7% | 29.3% | -0.6 pts | -2.1¢ (±2.5¢) |
| nhl | underdog | 10¢ | 1226 | 27.3% | 27.1% | +0.3 pts | -0.9¢ (±2.5¢) |
| nhl | underdog | 15¢ | 1165 | 24.5% | 23.4% | +1.1 pts | +0.1¢ (±2.4¢) |
| nhl | underdog | 20¢ | 1033 | 17.0% | 17.2% | -0.1 pts | -1.3¢ (±2.3¢) |
| all | favorite | 3¢ | 2891 | 55.2% | 56.7% | -1.4 pts | -2.3¢ (±1.7¢) |
| all | favorite | 5¢ | 2695 | 52.1% | 53.6% | -1.5 pts | -2.5¢ (±1.8¢) |
| all | favorite | 10¢ | 2381 | 46.5% | 48.4% | -1.9 pts | -2.9¢ (±1.9¢) |
| all | favorite | 15¢ | 2186 | 42.1% | 43.7% | -1.6 pts | -2.5¢ (±2.0¢) |
| all | favorite | 20¢ | 1946 | 35.6% | 37.6% | -2.0 pts | -2.9¢ (±2.1¢) |
| all | underdog | 3¢ | 3033 | 29.1% | 28.7% | +0.4 pts | -0.5¢ (±1.6¢) |
| all | underdog | 5¢ | 2909 | 27.0% | 26.7% | +0.2 pts | -0.8¢ (±1.6¢) |
| all | underdog | 10¢ | 2654 | 24.2% | 23.8% | +0.4 pts | -0.5¢ (±1.6¢) |
| all | underdog | 15¢ | 2374 | 20.9% | 20.4% | +0.5 pts | -0.3¢ (±1.6¢) |
| all | underdog | 20¢ | 2002 | 15.4% | 15.8% | -0.3 pts | -1.2¢ (±1.6¢) |

## 4. Is the opening price itself well calibrated?

If Kalshi's pregame price is biased (e.g. favorites too cheap), the in-game tests above inherit that bias.

| Opening price | Games | Avg opening price | Win rate | Win rate − price |
|---|---|---|---|---|
| 0–20¢ | 375 | 13.9% | 14.1% | +0.3 pts |
| 20–30¢ | 485 | 25.4% | 23.1% | -2.3 pts |
| 30–40¢ | 964 | 35.7% | 37.2% | +1.6 pts |
| 40–50¢ | 1637 | 45.0% | 46.8% | +1.8 pts |
| 50–60¢ | 1626 | 54.9% | 52.8% | -2.2 pts |
| 60–70¢ | 989 | 64.3% | 63.1% | -1.2 pts |
| 70–80¢ | 486 | 74.5% | 76.1% | +1.6 pts |
| 80–100¢ | 388 | 86.1% | 85.8% | -0.3 pts |

## Plain-language read

- Dip-rate test: 0 of 10 all-sport dip levels show dips significantly more often than a fair market allows.
- Snap-back test: of 10 all-sport dip levels, 0 show a buy-the-dip profit clearly above zero, 5 clearly below zero, the rest are inside the noise.
- If both tests come back near zero, in-game swings are ordinary game volatility. A convergence exit would then mostly sell winners early, and holding the pregame edge to settlement is the better rule.
- If snap-back is clearly positive, Kalshi overreacts in-game, and buying dips (or exiting at the sharp number) has its own edge worth testing against fees and depth.
- Fees are not included. Kalshi's taker fee is largest near 50¢, so any edge under ~2¢ per contract is unlikely to survive taking liquidity.

## 5. Your logged signals: did Kalshi ever reach the book's fair price?

Entry = logged entry price. Target = logged book fair probability. Touch uses the bid/ask midpoint, so a real sell would land slightly lower. Before fees.

| Ticker | Entry | Target | Touched target? | Won? | Sell-at-target P&L | Hold P&L |
|---|---|---|---|---|---|---|
| KXMLBGAME-26SEP091915TBATL-ATL | 0.43 | 0.53 | no | no | -43.0¢ | -43.0¢ |
| KXMLBGAME-26SEP091840HOUPHI-PHI | 0.31 | 0.65 | yes | yes | +34.2¢ | +69.0¢ |
| KXNBAGAME-26OCT20BOSDET-DET | 0.50 | 0.53 | no | yes | +50.0¢ | +50.0¢ |
| **Average (3)** | | | | | **+13.7¢** | **+25.3¢** |

Too few rows to conclude anything yet; this table grows as the scanner logs more signals.

## 6. When during a game do prices move?

Each game is split into ten equal slices of a typical game for that sport (NBA ≈ 141 min, NFL ≈ 180 min, NHL ≈ 157 min, measured from scheduled start). "Share of movement" = how much of all the price movement in a game happens in that slice. "Leader wins" = how often the team priced above 50¢ at the end of that slice went on to win.

| Sport | 0–10% | 10–20% | 20–30% | 30–40% | 40–50% | 50–60% | 60–70% | 70–80% | 80–90% | 90–100% |
|---|---|---|---|---|---|---|---|---|---|---|
| nba share of movement | 3.3% | 12.3% | 11.0% | 11.5% | 10.4% | 4.1% | 9.5% | 10.2% | 9.5% | 18.2% |
| nba leader wins | 69.5% | 70.0% | 72.2% | 74.4% | 76.4% | 76.6% | 78.4% | 80.6% | 82.7% | 87.2% |
| nfl share of movement | 10.9% | 11.8% | 10.7% | 10.5% | 7.8% | 5.3% | 9.1% | 8.6% | 9.1% | 16.3% |
| nfl leader wins | 68.0% | 68.0% | 72.0% | 74.1% | 75.9% | 75.1% | 78.0% | 79.6% | 78.4% | 86.7% |
| nhl share of movement | 4.5% | 12.5% | 12.5% | 3.2% | 11.6% | 13.4% | 8.9% | 4.8% | 11.2% | 17.3% |
| nhl leader wins | 59.0% | 63.6% | 66.0% | 66.7% | 72.4% | 74.8% | 77.4% | 77.2% | 80.8% | 82.3% |

## 7. A team pulled ahead. How often does it fall back to its opening price?

At each checkpoint, take the team whose price is ABOVE its opening price, grouped by how far it has risen. "Fell back" = its price later returned to its opening price or lower (a loss counts, since it settles at $0). Fair = the most a fair market allows: (1 − current price) / (1 − opening price). In a fair market only the current price matters, not how fast it got there or how much time is left. Rows where actual is clearly BELOW fair mean early leads are safer than their price says (buy leaders); clearly ABOVE means leads are fragile (fade leaders).

| Sport | Checkpoint | Rise since open | Games | Avg open → now | Fell back (95% CI) | Fair | Lost | Fair loss (1 − price) |
|---|---|---|---|---|---|---|---|---|
| nba | 25% in | +10–20¢ | 363 | 50¢ → 64¢ | 61.4% (56.3%–66.3%) ⬇ | 66.3% | 38.6% | 35.9% |
| nba | 25% in | +20–30¢ | 96 | 48¢ → 72¢ | 45.8% (36.2%–55.8%) | 52.0% | 29.2% | 28.3% |
| nba | 25% in | +30–40¢ | 25 | 44¢ → 76¢ | 48.0% (30.0%–66.5%) | 39.6% | 40.0% | 23.9% |
| nba | 50% in | +10–20¢ | 411 | 56¢ → 71¢ | 52.3% (47.5%–57.1%) ⬇ | 57.8% | 29.2% | 29.5% |
| nba | 50% in | +20–30¢ | 236 | 50¢ → 74¢ | 38.6% (32.6%–44.9%) ⬇ | 45.5% | 21.2% | 25.7% |
| nba | 50% in | +30–40¢ | 119 | 46¢ → 80¢ | 29.4% (22.0%–38.1%) | 33.6% | 16.8% | 20.1% |
| nba | 50% in | +40¢ or more | 70 | 37¢ → 84¢ | 28.6% (19.3%–40.1%) | 24.4% | 22.9% | 16.3% |
| nba | 75% in | +10–20¢ | 358 | 59¢ → 73¢ | 46.1% (41.0%–51.3%) ⬇ | 52.0% | 27.9% | 26.5% |
| nba | 75% in | +20–30¢ | 260 | 54¢ → 79¢ | 33.5% (28.0%–39.4%) | 38.6% | 22.3% | 21.2% |
| nba | 75% in | +30–40¢ | 153 | 49¢ → 84¢ | 24.8% (18.7%–32.2%) | 27.4% | 13.1% | 16.2% |
| nba | 75% in | +40¢ or more | 176 | 39¢ → 88¢ | 14.8% (10.3%–20.8%) | 18.0% | 10.8% | 12.0% |
| nfl | 25% in | +10–20¢ | 129 | 52¢ → 66¢ | 55.0% (46.4%–63.4%) ⬇ | 64.5% | 30.2% | 33.9% |
| nfl | 25% in | +20–30¢ | 54 | 49¢ → 72¢ | 38.9% (27.0%–52.2%) | 49.9% | 31.5% | 28.0% |
| nfl | 25% in | +30–40¢ | 16 | 44¢ → 78¢ | 56.2% (33.2%–76.9%) | 37.5% | 43.8% | 21.9% |
| nfl | 50% in | +10–20¢ | 124 | 54¢ → 69¢ | 53.2% (44.5%–61.8%) | 59.5% | 29.0% | 31.1% |
| nfl | 50% in | +20–30¢ | 84 | 54¢ → 79¢ | 31.0% (22.1%–41.5%) ⬇ | 41.5% | 16.7% | 21.4% |
| nfl | 50% in | +30–40¢ | 37 | 44¢ → 79¢ | 29.7% (17.5%–45.8%) | 35.2% | 24.3% | 20.9% |
| nfl | 50% in | +40¢ or more | 21 | 40¢ → 86¢ | 33.3% (17.2%–54.6%) | 22.8% | 23.8% | 14.5% |
| nfl | 75% in | +10–20¢ | 90 | 57¢ → 72¢ | 46.7% (36.7%–56.9%) | 55.9% | 25.6% | 28.0% |
| nfl | 75% in | +20–30¢ | 91 | 54¢ → 78¢ | 34.1% (25.2%–44.3%) | 37.8% | 18.7% | 21.7% |
| nfl | 75% in | +30–40¢ | 52 | 49¢ → 84¢ | 23.1% (13.7%–36.1%) | 26.7% | 17.3% | 15.8% |
| nfl | 75% in | +40¢ or more | 51 | 41¢ → 90¢ | 19.6% (11.0%–32.5%) | 16.6% | 15.7% | 10.4% |
| nhl | 25% in | +10–20¢ | 679 | 51¢ → 66¢ | 60.7% (57.0%–64.3%) ⬇ | 68.0% | 34.0% | 33.9% |
| nhl | 25% in | +20–30¢ | 161 | 55¢ → 81¢ | 35.4% (28.4%–43.1%) | 40.3% | 17.4% | 19.3% |
| nhl | 25% in | +30–40¢ | 117 | 46¢ → 79¢ | 35.0% (27.0%–44.0%) | 38.1% | 22.2% | 21.4% |
| nhl | 25% in | +40¢ or more | 21 | 43¢ → 87¢ | 19.0% (7.7%–40.0%) | 22.7% | 14.3% | 13.1% |
| nhl | 50% in | +10–20¢ | 460 | 54¢ → 71¢ | 53.5% (48.9%–58.0%) ⬇ | 63.2% | 28.0% | 29.2% |
| nhl | 50% in | +20–30¢ | 340 | 49¢ → 73¢ | 41.5% (36.4%–46.8%) ⬇ | 50.2% | 26.2% | 27.5% |
| nhl | 50% in | +30–40¢ | 275 | 50¢ → 85¢ | 25.8% (21.0%–31.3%) | 28.3% | 12.4% | 14.7% |
| nhl | 50% in | +40¢ or more | 117 | 45¢ → 91¢ | 19.7% (13.5%–27.8%) | 15.0% | 12.0% | 8.6% |
| nhl | 75% in | +10–20¢ | 127 | 62¢ → 79¢ | 46.5% (38.0%–55.1%) | 54.4% | 17.3% | 21.4% |
| nhl | 75% in | +20–30¢ | 448 | 51¢ → 76¢ | 39.5% (35.1%–44.1%) ⬇ | 47.3% | 21.2% | 24.0% |
| nhl | 75% in | +30–40¢ | 256 | 54¢ → 89¢ | 17.2% (13.1%–22.3%) | 21.8% | 11.7% | 11.3% |
| nhl | 75% in | +40¢ or more | 344 | 46¢ → 93¢ | 11.3% (8.4%–15.1%) | 13.0% | 6.4% | 7.3% |
| all | 25% in | +10–20¢ | 1171 | 51¢ → 66¢ | 60.3% (57.5%–63.1%) ⬇ | 67.1% | 35.0% | 34.5% |
| all | 25% in | +20–30¢ | 311 | 52¢ → 76¢ | 39.2% (34.0%–44.8%) ⬇ | 45.6% | 23.5% | 23.6% |
| all | 25% in | +30–40¢ | 158 | 45¢ → 78¢ | 39.2% (32.0%–47.0%) | 38.3% | 27.2% | 21.9% |
| all | 25% in | +40¢ or more | 26 | 41¢ → 85¢ | 19.2% (8.5%–37.9%) | 24.0% | 11.5% | 14.7% |
| all | 50% in | +10–20¢ | 995 | 55¢ → 70¢ | 53.0% (49.9%–56.0%) ⬇ | 60.5% | 28.6% | 29.6% |
| all | 50% in | +20–30¢ | 660 | 50¢ → 74¢ | 39.1% (35.4%–42.9%) ⬇ | 47.4% | 23.2% | 26.1% |
| all | 50% in | +30–40¢ | 431 | 49¢ → 83¢ | 27.1% (23.2%–31.5%) | 30.3% | 14.6% | 16.7% |
| all | 50% in | +40¢ or more | 208 | 42¢ → 88¢ | 24.0% (18.7%–30.3%) | 19.0% | 16.8% | 11.8% |
| all | 75% in | +10–20¢ | 575 | 59¢ → 74¢ | 46.3% (42.2%–50.3%) ⬇ | 53.1% | 25.2% | 25.6% |
| all | 75% in | +20–30¢ | 799 | 52¢ → 77¢ | 36.9% (33.6%–40.3%) ⬇ | 43.4% | 21.3% | 22.8% |
| all | 75% in | +30–40¢ | 461 | 52¢ → 87¢ | 20.4% (17.0%–24.3%) | 24.2% | 12.8% | 13.5% |
| all | 75% in | +40¢ or more | 571 | 43¢ → 91¢ | 13.1% (10.6%–16.2%) | 14.9% | 8.6% | 9.0% |

⬇ = falls back clearly less often than fair (leads safer than priced). ⬆ = clearly more often (leads more fragile than priced).

## 8. When is a lead effectively over?

Teams whose price first reached each level, at any point in the game, and how often they still lost. In a fair market the loss rate equals 1 − the price at that moment. "Point of no return" = for winners, the median share of the game played when their price crossed 90¢ for the last time (it never dropped back below 90¢ after that).

| Sport | Price first reached | Teams | Still lost | Fair loss rate | Lost − fair |
|---|---|---|---|---|---|
| nba | 80¢ | 1686 | 16.1% | 16.6% | -0.6 pts |
| nba | 90¢ | 1501 | 7.5% | 8.0% | -0.5 pts |
| nba | 95¢ | 1365 | 2.6% | 3.9% | -1.3 pts |
| nba | 98¢ | 1073 | 0.7% | 1.6% | -0.8 pts |
| nfl | 80¢ | 475 | 19.2% | 17.1% | +2.1 pts |
| nfl | 90¢ | 394 | 8.9% | 8.3% | +0.6 pts |
| nfl | 95¢ | 333 | 4.5% | 4.0% | +0.5 pts |
| nfl | 98¢ | 240 | 2.5% | 1.6% | +0.9 pts |
| nhl | 80¢ | 1742 | 15.8% | 16.3% | -0.4 pts |
| nhl | 90¢ | 1490 | 7.9% | 8.2% | -0.3 pts |
| nhl | 95¢ | 1208 | 4.1% | 3.9% | +0.2 pts |
| nhl | 98¢ | 828 | 1.3% | 1.6% | -0.3 pts |
| all | 80¢ | 3903 | 16.3% | 16.5% | -0.2 pts |
| all | 90¢ | 3385 | 7.8% | 8.1% | -0.3 pts |
| all | 95¢ | 2906 | 3.4% | 3.9% | -0.5 pts |
| all | 98¢ | 2141 | 1.2% | 1.6% | -0.4 pts |

| Sport | Point of no return (median share of game played) | Winners measured |
|---|---|---|
| nba | 90.1% | 1324 |
| nfl | 87.8% | 322 |
| nhl | 90.4% | 1257 |

### Plain-language read for sections 6–8

- Comebacks to the opening price: of 12 all-sport rows, 6 fall back clearly less often than fair and 0 clearly more often.
- Big leads: teams that reached 80/90/95/98¢ lost about as often as their price said (within 2 points).
- If everything is near fair, the price already prices in time remaining, and there is no edge in how fast a lead built up. "Unrecoverable" is then just a price level: a team at 95¢ comes back 1 time in 20.

## 9. Is there an edge in the first price Kalshi sets?

"Market open" = each team's first usable quote after Kalshi listed the game (hourly data; markets listed more than 30 days early start from day −30). There is no sportsbook line from that moment, so each price is judged against the actual results.

- **Favorite win − price:** above zero = favorites were too cheap (your H1 says the opposite: underdogs too cheap).
- **Calibration slope:** regress win/loss on price. 1.0 = perfectly calibrated. Above 1 = favorites too cheap and underdogs too expensive; below 1 = the classic favorite–longshot bias (longshots too expensive). Clustered by game.
- **Brier score:** average squared error of the price as a forecast. Lower = more accurate.
- **Buy at ask P&L:** buy that side at the quoted ask and hold to settlement, per contract, before fees.

| Sport | Time point | Games | Median hours before start | Brier | Calibration slope (±1.96 SE) | Favorite win − price (95% CI) | Buy favorite at ask | Buy underdog at ask |
|---|---|---|---|---|---|---|---|---|
| nba | Market open | 1285 | 54 | 0.2033 | 1.06 (±0.10) | +1.5 pts (-0.9 to +4.0) | -2.1¢ (±2.5¢) | -3.3¢ (±2.5¢) |
| nba | 24h before start | 1426 | 24 | 0.2008 | 1.01 (±0.09) | -0.7 pts (-3.1 to +1.6) | -1.7¢ (±2.3¢) | -0.6¢ (±2.3¢) |
| nba | 6h before start | 1436 | 6 | 0.1985 | 1.00 (±0.09) | -1.4 pts (-3.7 to +0.9) | -2.0¢ (±2.3¢) | +0.6¢ (±2.3¢) |
| nba | At start | 1436 | 0 | 0.1969 | 1.01 (±0.08) | -0.6 pts (-2.9 to +1.7) | -1.1¢ (±2.3¢) | -0.1¢ (±2.3¢) |
| nfl | Market open | 354 | 287 | 0.2181 | 1.08 (±0.26) | +0.7 pts (-4.2 to +5.6) | -2.1¢ (±4.9¢) | -3.9¢ (±4.8¢) |
| nfl | 24h before start | 397 | 24 | 0.2178 | 0.92 (±0.21) | -1.7 pts (-6.3 to +2.9) | -2.3¢ (±4.6¢) | +1.1¢ (±4.6¢) |
| nfl | 6h before start | 397 | 6 | 0.2176 | 0.91 (±0.21) | -1.4 pts (-6.0 to +3.2) | -1.9¢ (±4.6¢) | +0.7¢ (±4.6¢) |
| nfl | At start | 397 | 0 | 0.2170 | 0.93 (±0.21) | -1.6 pts (-6.1 to +3.0) | -2.1¢ (±4.6¢) | +0.9¢ (±4.6¢) |
| nhl | Market open | 1480 | 64 | 0.2447 | 0.84 (±0.27) | +0.6 pts (-1.9 to +3.1) | -3.8¢ (±2.5¢) | -2.4¢ (±2.5¢) |
| nhl | 24h before start | 1630 | 24 | 0.2421 | 0.90 (±0.23) | -2.3 pts (-4.7 to +0.1) | -3.0¢ (±2.4¢) | +1.5¢ (±2.4¢) |
| nhl | 6h before start | 1642 | 6 | 0.2416 | 0.93 (±0.23) | -1.4 pts (-3.7 to +1.0) | -1.9¢ (±2.4¢) | +0.8¢ (±2.4¢) |
| nhl | At start | 1642 | 0 | 0.2416 | 0.92 (±0.22) | -1.5 pts (-3.9 to +0.9) | -2.0¢ (±2.4¢) | +0.8¢ (±2.4¢) |
| all | Market open | 3119 | 58 | 0.2246 | 1.03 (±0.09) | +1.0 pts (-0.7 to +2.6) | -2.9¢ (±1.7¢) | -3.0¢ (±1.7¢) |
| all | 24h before start | 3453 | 24 | 0.2222 | 0.98 (±0.08) | -1.6 pts (-3.2 to -0.0) | -2.4¢ (±1.6¢) | +0.6¢ (±1.6¢) |
| all | 6h before start | 3475 | 6 | 0.2210 | 0.98 (±0.08) | -1.4 pts (-3.0 to +0.2) | -1.9¢ (±1.6¢) | +0.7¢ (±1.6¢) |
| all | At start | 3475 | 0 | 0.2203 | 0.99 (±0.07) | -1.1 pts (-2.7 to +0.4) | -1.7¢ (±1.6¢) | +0.4¢ (±1.6¢) |

### Calibration at the true market open, by price (all sports, both teams in each game)

| Price at open | Teams | Avg price | Win rate (95% CI) | Win rate − price |
|---|---|---|---|---|
| 0–20¢ | 224 | 15.9% | 13.8% (9.9%–19.0%) | -2.1 pts |
| 20–30¢ | 450 | 25.2% | 23.8% (20.1%–27.9%) | -1.4 pts |
| 30–40¢ | 956 | 35.4% | 38.0% (34.9%–41.1%) | +2.5 pts |
| 40–50¢ | 1626 | 45.0% | 47.3% (44.9%–49.7%) | +2.3 pts |
| 50–60¢ | 1577 | 54.4% | 54.1% (51.6%–56.5%) | -0.3 pts |
| 60–70¢ | 798 | 64.0% | 62.8% (59.4%–66.1%) | -1.2 pts |
| 70–80¢ | 407 | 74.2% | 79.4% (75.2%–83.0%) | +5.1 pts |
| 80–100¢ | 200 | 84.2% | 86.0% (80.5%–90.1%) | +1.8 pts |

### How the line moves between the open and the start

Follows the team favored at the open. "Moved toward winner" counts games where the price moved at least 3¢. "Leftover" = slope of (result − closing price) on the move: above 0 means moves keep going (the close still hasn't fully caught up), below 0 means moves overshoot.

| Sport | Games | Avg open | Avg move (open → start) | Moved ≥3¢ | Moved toward winner | Leftover slope (±1.96 SE) |
|---|---|---|---|---|---|---|
| nba | 1285 | 66.2% | +1.8¢ | 71.9% | 67.3% | -0.02 (±0.30) |
| nfl | 354 | 64.3% | +1.3¢ | 70.6% | 58.4% | -0.21 (±0.62) |
| nhl | 1480 | 55.8% | +1.4¢ | 55.1% | 57.6% | +0.09 (±0.49) |
| all | 3119 | 61.1% | +1.6¢ | 63.8% | 62.2% | -0.02 (±0.23) |

### Plain-language read for section 9

- At the market open: favorites won more often than priced by 1.0 pts (not clearly outside the noise, 3119 games); Brier 0.2246.
- At the start: underdogs won more often than priced by 1.1 pts (not clearly outside the noise, 3475 games); Brier 0.2203.
- If the open is clearly off and the start isn't, the edge Darren expects exists but gets corrected before the game, so the trade is to act early. If both look the same, the first price isn't special.

## 10. Comebacks by score: does Kalshi price trailing teams correctly?

Score and game clock from ESPN play-by-play, lined up with Kalshi prices using each play's real-world time. At each checkpoint the TRAILING team's Kalshi price is compared with how often trailing teams in that spot actually won. Win rate above price = comebacks are underpriced (longshots too cheap, Darren's hunch). Tied games and games already decided (trailing team under {int(LIVE_LO * 100)}¢) are left out. One row per game per checkpoint.

| Sport | Checkpoint | Trailing by | Games | Avg trailing-team price | Win rate (95% CI) | Win rate − price (±1.96 SE) |
|---|---|---|---|---|---|---|
| nba | End of Q1 | 1–5 | 624 | 42.9% | 43.9% (40.1%–47.8%) | +1.0 pts (±3.6) |
| nba | End of Q1 | 6–10 | 405 | 32.0% | 34.3% (29.9%–39.1%) | +2.3 pts (±4.2) |
| nba | End of Q1 | 11–15 | 216 | 22.7% | 23.6% (18.4%–29.7%) | +0.9 pts (±5.2) |
| nba | End of Q1 | 16+ | 86 | 13.2% | 12.8% (7.3%–21.5%) | -0.4 pts (±6.4) |
| nba | Halftime | 1–5 | 435 | 42.2% | 43.0% (38.4%–47.7%) | +0.8 pts (±4.3) |
| nba | Halftime | 6–10 | 416 | 27.9% | 26.7% (22.7%–31.1%) | -1.3 pts (±4.0) |
| nba | Halftime | 11–15 | 231 | 17.4% | 16.0% (11.8%–21.3%) | -1.4 pts (±4.6) |
| nba | Halftime | 16+ | 178 | 9.3% | 8.4% (5.2%–13.4%) | -0.8 pts (±3.9) |
| nba | End of Q3 | 1–5 | 362 | 37.3% | 37.8% (33.0%–42.9%) | +0.5 pts (±4.7) |
| nba | End of Q3 | 6–10 | 338 | 22.3% | 24.0% (19.7%–28.8%) | +1.7 pts (±4.4) |
| nba | End of Q3 | 11–15 | 216 | 10.3% | 10.2% (6.8%–14.9%) | -0.1 pts (±4.0) |
| nba | End of Q3 | 16+ | 93 | 5.5% | 2.2% (0.6%–7.5%) | -3.3 pts (±2.9) ⬇ |
| nba | 5 min left | 1–5 | 347 | 34.3% | 31.7% (27.0%–36.8%) | -2.6 pts (±4.7) |
| nba | 5 min left | 6–10 | 284 | 12.9% | 15.1% (11.4%–19.8%) | +2.3 pts (±4.0) |
| nba | 5 min left | 11–15 | 80 | 5.3% | 5.0% (2.0%–12.2%) | -0.3 pts (±4.8) |
| nfl | End of Q1 | 1–3 | 87 | 42.6% | 34.5% (25.3%–44.9%) | -8.2 pts (±9.5) |
| nfl | End of Q1 | 4–7 | 172 | 33.2% | 33.1% (26.5%–40.5%) | -0.0 pts (±6.9) |
| nfl | End of Q1 | 8–14 | 46 | 20.5% | 23.9% (13.9%–37.9%) | +3.5 pts (±11.7) |
| nfl | Halftime | 1–3 | 87 | 42.1% | 37.9% (28.5%–48.4%) | -4.1 pts (±10.3) |
| nfl | Halftime | 4–7 | 112 | 30.1% | 26.8% (19.5%–35.7%) | -3.3 pts (±7.8) |
| nfl | Halftime | 8–14 | 110 | 16.2% | 18.2% (12.1%–26.4%) | +2.0 pts (±7.1) |
| nfl | Halftime | 15+ | 35 | 7.1% | 11.4% (4.5%–26.0%) | +4.3 pts (±10.6) |
| nfl | End of Q3 | 1–3 | 66 | 39.0% | 25.8% (16.7%–37.4%) | -13.2 pts (±10.0) ⬇ |
| nfl | End of Q3 | 4–7 | 112 | 29.8% | 28.6% (21.0%–37.5%) | -1.2 pts (±8.3) |
| nfl | End of Q3 | 8–14 | 97 | 13.2% | 12.4% (7.2%–20.4%) | -0.9 pts (±6.4) |
| nfl | 5 min left | 1–3 | 67 | 40.3% | 40.3% (29.4%–52.3%) | -0.0 pts (±11.6) |
| nfl | 5 min left | 4–7 | 73 | 23.8% | 17.8% (10.7%–28.1%) | -6.0 pts (±8.2) |
| nfl | 5 min left | 8–14 | 60 | 10.4% | 13.3% (6.9%–24.2%) | +2.9 pts (±8.1) |
| nhl | End of 1st period | 1 | 568 | 49.5% | 23.4% (20.1%–27.1%) | -26.1 pts (±3.5) ⬇ |
| nhl | End of 1st period | 2 | 377 | 47.7% | 8.8% (6.3%–12.0%) | -38.9 pts (±2.9) ⬇ |
| nhl | End of 1st period | 3+ | 303 | 46.9% | 2.3% (1.1%–4.7%) | -44.5 pts (±2.0) ⬇ |
| nhl | End of 2nd period | 1 | 302 | 44.3% | 0.0% (0.0%–1.3%) | -44.3 pts (±2.0) ⬇ |
| nhl | End of 2nd period | 2 | 291 | 43.5% | 0.0% (0.0%–1.3%) | -43.5 pts (±2.2) ⬇ |
| nhl | End of 2nd period | 3+ | 636 | 33.2% | 0.0% (-0.0%–0.6%) | -33.2 pts (±1.4) ⬇ |
| nhl | 5 min left | 1 | 289 | 37.0% | 0.0% (0.0%–1.3%) | -37.0 pts (±2.5) ⬇ |
| nhl | 5 min left | 2 | 284 | 30.0% | 0.0% (0.0%–1.3%) | -30.0 pts (±2.3) ⬇ |
| nhl | 5 min left | 3+ | 458 | 18.9% | 0.0% (0.0%–0.8%) | -18.9 pts (±1.5) ⬇ |

⬆ = trailing teams won clearly MORE often than priced (comebacks underpriced). ⬇ = clearly less often (comebacks overpriced).

### All margins together, by checkpoint

| Sport | Checkpoint | Games | Avg trailing-team price | Win rate | Win rate − price (±1.96 SE) |
|---|---|---|---|---|---|
| nba | End of Q1 | 1331 | 34.4% | 35.7% | +1.3 pts (±2.3) |
| nba | Halftime | 1260 | 28.3% | 27.8% | -0.5 pts (±2.2) |
| nba | End of Q3 | 1009 | 23.5% | 24.0% | +0.4 pts (±2.4) |
| nba | 5 min left | 715 | 22.4% | 22.0% | -0.4 pts (±2.8) |
| nfl | End of Q1 | 309 | 33.6% | 31.7% | -1.9 pts (±5.0) |
| nfl | Halftime | 344 | 26.3% | 25.3% | -1.1 pts (±4.4) |
| nfl | End of Q3 | 294 | 25.0% | 22.1% | -2.9 pts (±4.6) |
| nfl | 5 min left | 204 | 24.9% | 24.0% | -0.9 pts (±5.5) |
| nhl | End of 1st period | 1248 | 48.3% | 13.9% | -34.4 pts (±1.9) ⬇ |
| nhl | End of 2nd period | 1229 | 38.4% | 0.0% | -38.4 pts (±1.1) ⬇ |
| nhl | 5 min left | 1031 | 27.0% | 0.0% | -27.0 pts (±1.2) ⬇ |
| all | End of Q1 / 1st period | 2888 | 40.3% | 25.8% | -14.5 pts (±1.6) ⬇ |
| all | Halftime / 2nd period | 2833 | 32.4% | 15.4% | -17.0 pts (±1.4) ⬇ |
| all | 5 min left | 1950 | 25.1% | 10.6% | -14.5 pts (±1.5) ⬇ |

## 11. Score volatility: does the price move the right amount when someone scores?

Every score change with a usable timestamp, while the game was still in doubt (scoring team's price between 3¢ and 97¢ before the play). Jump = scoring team's price 2 min after the play minus 1 min before. Prices are bid/ask midpoints from minute data.

### Timing check: does the jump show up right after the ESPN timestamp?

Average change in the scoring team's price in each minute around the play. The biggest number should be at minute 0 or +1. If it shows up several minutes early or late, ESPN's clock and Kalshi's are out of line and the tables below are less reliable.

| Sport | -3 min | -2 min | -1 min | +0 min | +1 min | +2 min | +3 min | +4 min | +5 min | +6 min |
|---|---|---|---|---|---|---|---|---|---|---|
| nba | -0.0¢ | -0.0¢ | +0.1¢ | +2.0¢ | +0.3¢ | +0.0¢ | +0.0¢ | +0.0¢ | +0.0¢ | +0.0¢ |
| nfl | +1.2¢ | +0.7¢ | -0.2¢ | +3.1¢ | +0.5¢ | -0.1¢ | -0.1¢ | -0.2¢ | -0.1¢ | -0.0¢ |
| nhl | +0.1¢ | +0.2¢ | +0.1¢ | +12.8¢ | +2.3¢ | +0.5¢ | +0.3¢ | +0.2¢ | +0.1¢ | +0.1¢ |

### How volatile is the score, and how hard does the price react?

| Sport | Games | Score changes per game | Avg points per score | Avg jump | Avg jump per point: first half | second half | last 5 min |
|---|---|---|---|---|---|---|---|
| nba | 1426 | 98.8 | 1.92 | +2.5¢ | +1.0¢ | +1.7¢ | +3.9¢ |
| nfl | 397 | 7.5 | 5.27 | +3.4¢ | +0.2¢ | +0.4¢ | +1.1¢ |
| nhl | 1636 | 5.0 | 1.00 | +15.9¢ | +14.0¢ | +18.5¢ | +16.9¢ |

Score changes per game only counts plays with a usable timestamp while the game was in doubt.

### Was the jump the right size?

Two checks, both clustered by game:

- **Outcome slope:** regress (result − price after the jump) on the jump. Below 0 = bigger jumps are followed by teams winning LESS than their new price (overreaction). Above 0 = underreaction.
- **Follow-through slope:** regress the price change from 2 to 12 min after the play on the jump. Below 0 = the price drifts back (overreaction); above 0 = it keeps moving (underreaction).

| Sport | Plays | Games | Outcome slope (±1.96 SE) | Follow-through slope (±1.96 SE) | Read |
|---|---|---|---|---|---|
| nba | 140911 | 1426 | +0.05 (±0.05) | -0.00 (±0.03) | no clear mis-sizing |
| nfl | 2990 | 397 | -0.03 (±0.19) | -0.12 (±0.10) | overreacts |
| nhl | 8173 | 1636 | -0.00 (±0.08) | -0.07 (±0.05) | overreacts |
| all | 152074 | 3459 | +0.04 (±0.04) | -0.00 (±0.02) | underreacts |

### By size of the jump

| Sport | Jump | Plays | Games | Avg price after | Win rate | Win rate − price after (±1.96 SE, clustered) | Avg follow-through |
|---|---|---|---|---|---|---|---|
| nba | fell | 46180 | 1425 | 42.0% | 41.6% | -0.4 pts (±0.5) | +0.0¢ |
| nba | 0–2¢ | 24132 | 1422 | 52.1% | 52.2% | +0.1 pts (±0.5) | +0.0¢ |
| nba | 2–5¢ | 28560 | 1421 | 58.8% | 58.9% | +0.1 pts (±0.6) | +0.1¢ |
| nba | 5–10¢ | 25346 | 1365 | 59.5% | 60.2% | +0.7 pts (±0.8) | +0.2¢ |
| nba | 10¢+ | 16693 | 1173 | 63.1% | 63.3% | +0.2 pts (±0.9) | +0.1¢ |
| nfl | fell | 926 | 355 | 49.9% | 51.1% | +1.2 pts (±2.7) | -0.1¢ |
| nfl | 0–2¢ | 404 | 236 | 62.6% | 60.4% | -2.2 pts (±3.7) | +0.1¢ |
| nfl | 2–5¢ | 607 | 304 | 64.8% | 63.3% | -1.5 pts (±3.1) | -0.5¢ |
| nfl | 5–10¢ | 615 | 305 | 61.9% | 62.3% | +0.4 pts (±3.1) | -0.6¢ |
| nfl | 10¢+ | 438 | 233 | 62.9% | 65.1% | +2.2 pts (±3.5) | -1.9¢ |
| nhl | fell | 168 | 140 | 41.5% | 42.9% | +1.4 pts (±5.8) | +1.5¢ |
| nhl | 0–2¢ | 182 | 153 | 50.9% | 54.4% | +3.5 pts (±5.6) | +0.9¢ |
| nhl | 2–5¢ | 389 | 341 | 75.5% | 75.3% | -0.2 pts (±2.7) | -0.2¢ |
| nhl | 5–10¢ | 923 | 635 | 67.5% | 68.4% | +0.8 pts (±1.9) | +1.0¢ |
| nhl | 10¢+ | 6511 | 1619 | 64.7% | 65.4% | +0.7 pts (±0.5) ⬆ | +0.3¢ |
| all | fell | 47274 | 1920 | 42.2% | 41.8% | -0.4 pts (±0.5) | +0.0¢ |
| all | 0–2¢ | 24718 | 1811 | 52.2% | 52.3% | +0.1 pts (±0.5) | +0.0¢ |
| all | 2–5¢ | 29556 | 2066 | 59.1% | 59.2% | +0.1 pts (±0.6) | +0.1¢ |
| all | 5–10¢ | 26884 | 2305 | 59.9% | 60.6% | +0.7 pts (±0.7) | +0.2¢ |
| all | 10¢+ | 23642 | 3025 | 63.5% | 63.9% | +0.4 pts (±0.7) | +0.1¢ |

"Fell" = the scoring team's price went down anyway (another score or noise inside the window).

### Plain-language read for sections 10–11

- Games with usable ESPN play-by-play: NBA 1426/1436, NFL 397/397, NHL 1642/1642.
- Comebacks: of 3 all-sport checkpoints, 0 show trailing teams winning clearly more often than priced and 3 clearly less often.
- Reaction to scoring (all sports): outcome slope +0.04 (±0.04), follow-through slope -0.00 (±0.02). Below zero = overreaction to scores, above zero = underreaction, inside the ± range = the market sizes its reaction about right.
- Check the timing table first: if the jump doesn't land at minute 0 or +1, the score-to-price lineup is off and section 11 should be read with caution.
- No fees included. An edge smaller than about 2¢ per contract is unlikely to survive Kalshi's taker fee.

![open vs start](pregame_open_vs_start.png)

![comebacks by score](comebacks_by_score.png)

![score reaction](score_reaction.png)

## Charts

![dip rates](dip_rate_vs_fair.png)

![snap-back](snapback.png)

![calibration](opening_calibration.png)

![examples](example_paths.png)

![when prices move](when_prices_move.png)

![comebacks](comebacks.png)
