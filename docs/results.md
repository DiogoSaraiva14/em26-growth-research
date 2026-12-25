# Test results (version 0.9.9, one career, 2026 to 2031)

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
The game starts with 300 events in 2026. Later seasons hold about 805, mostly tier 4 (548 against 114). Season files are 66 MB against 29 MB. Fewer events should save memory and time; how it affects lower-tier development is the next test.

## Limits
One career, no repeated runs. The five-year figures say nothing about version 0.9.10.
