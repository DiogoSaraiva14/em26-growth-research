# Test results

All runs are unattended simulations from the same 1 January 2026 save. Sample sizes are small.

## Monthly AI loans (0.9.10, two years, 130/115 events)

Three runs with the loan pass (cap of 6 a month, no AI morale) against three without. Scripts: `analysis/loans.py`, `analysis/full6.py`.

| Mean of 3 runs, 1 January 2028 | Without | With |
|---|---|---|
| Loans over two years | 0 | 138 |
| Players 3 / 4 / 4.5 stars or more | 474 / 57 / 16.0 | 478 / 57 / 15.0 |
| Free agents | 946 | 929 |
| Benched players | 609 | 613 |
| Young prospects who closed under 25% of their gap to potential | 59.1% | 58.7% |
| Mean stars of the starting five, top 30 clubs | 3.69 | 3.74 |

- 72 loans a year (66 in the first, shorter year), to 111 to 117 different players per run. No `[Error]` log lines in any run.
- Star gain of lent players, compared with the same players in the runs without loans, shows no consistent difference.
- Lent players were on a bench **more** often a year later than the same players without loans (28 to 35% against 15 to 17%). They had been picked because they were benched, but loans do not yet guarantee playing time.
- The run-to-run spread is as large as most differences. Three runs cannot show small effects.

The current code removes the cap and adds AI morale. **Neither has results yet.**

## Fewer tournament events: the trade-off

A season under the mod's defaults has about 806 events in 2027; the reduced setting has 321. The same 330 players (under 22 at the start, at clubs ranked 151 or lower), mean star change during 2027 (`analysis/effect.py`):

| Setting | Runs | Star change |
|---|---|---|
| 130/115 events (tier 3 / tier 4) | 5 | -0.024 (range -0.037 to -0.012) |
| 165/330 events | 1 | -0.001 |
| Normal events | 1 | +0.026 |
| Version 0.9.9, normal events | 1 | +0.043 |

In 2026 there is no difference. From 2027, fewer events mean **less development for youth in lower tiers**. What it buys: game memory in January 2028 was 6.5 to 6.6 GB against 7.8 GB with normal events. Speed during 2027 was 13.5 to 15.7 game days a minute against 12.7 (one run), on a machine short of free memory, so treat that as inconclusive.

## Long run of 0.9.10

One career with 130/115 events ran from 2026 to October 2031. By then 22.5% of newgens shared a full name with another player (28.2% in the 0.9.9 run); repeated nicknames were close to none. It predates the loan pass and AI morale.

## Version 0.9.9, one career, 2026 to 2031

One seed, unattended. The comparison careers start from the same database but are separate runs, so compare trends, not exact figures.

## Player pool on 1 January
| | 2029 | 2029 without plugin | 2031 | 2031 version 0.9.1 |
|---|---|---|---|---|
| Players 3 stars or more | 590 | 498 | 727 | 678 |
| Players 4.5 stars or more | 21 | 20 | 23 | 62 |
| Players 4.9 stars or more | 4 | 5 | 8 | 33 |
| New players 3.5 stars or more | 29 | 15 | 99 | 73 |

- The health check (`analysis/health.py`: no attribute drain, no top-end inflation, sensible under-21 change) passes every year.
- New players now develop and all of the good ones find clubs.
- 7 of the top 10 teams stay from year to year; 8 to 10 different clubs win big events.
- Players rated 3 stars or more keep rising, which suggests the yearly newgen volume is too high.
- Retired players: 162 on the staff list in August 2031, 83 employed.

## Memory
| State | Game memory |
|---|---|
| Main menu | 2.6 GB |
| New career | 3.4 GB |
| Career in late 2031, freshly loaded | about 11 GB |

- Restarting does not help: the size comes from the career's data, not a leak.
- In a live measurement all textures, meshes and screen buffers together were about 1.35 GB; match, tournament and player data were 4.6 to 7.8 GB depending on what was loaded.
- Older seasons are read from disk when needed and dropped about five minutes later.

## Events
The game starts with 300 events in 2026. Later seasons hold about 805, mostly tier 4 (548 against 114). Season files are 66 MB against 29 MB. The test of fewer events is above.

## Limits
The 0.9.9 figures come from one career and say nothing about version 0.9.10. No version has been tested by extended hands-on play.
