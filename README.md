# Reverse-engineering and rebalancing player growth in a management sim

Data-driven investigation of why player development stalls in *Esports Manager 2026* (a Counter-Strike team management game, with the community "EMSkin / Increased Realism" mod), followed by an offline-validated redesign of the growth model and a patch plugin.

> Independent fan project. Not affiliated with the game's or the mod's authors. No game assets, saves or mod binaries are included; everything here is my own analysis code, notes and plugin source.

## Status (v0.9.1, work in progress)
The patch has grown from a growth-arc rewrite into development "primes" earned from tournament ratings, a current/potential ability guard, newgen and staff handling, leader mentoring and a hidden natural fitness attribute that controls decline. Multi-year unattended runs are compared against unpatched careers, and they regularly prove me wrong: v0.9 inflated the whole world within two game years because its decline guard only let attributes go up. The history of those failures and fixes is in [`docs/roadmap.md`](docs/roadmap.md). The v0.9.1 five-year run is still in progress.

## The question
Players stop improving around age 19-20, academies don't grow talent no matter how good the staff are, and attributes decline for most of a player's career. Is that a bug, a balance choice, or a missing feature?

## Method
1. **Instrument the game.** BepInEx (IL2CPP) plugins to dump live settings, log UI clicks and skip time; an unattended runner that simulated **3 game years (2026-10 to 2030-01)** overnight and snapshotted the world every 28 days (45 snapshots).
2. **Decode the data.** Pure-Python MessagePack reader for the save files; flattened 2.09M player-map rows, 84k matches, 3.5k tournaments and 290k attribute rows into analysis tables.
3. **Measure.** Growth by age, club level, staff quality, tournament tier, playing time, determination, opponent strength; match-engine attribute weights by regression.
4. **Read the mod's logic.** Decompiled the growth module (own IL-to-pseudocode tool built on `dnfile`/`dncil`) to find where the observed behaviour comes from.
5. **Redesign and simulate.** An arc-level population simulator (vectorised, 0.05 s per 8-year run) calibrated to the real game, with a parameter search (~1,500 candidates, 16 cores) against explicit design targets.
6. **Patch.** A Harmony plugin that re-weights career arcs and rewrites 11 hard-coded constants at 15 IL sites, running in *shadow mode* by default.

## Findings
| Finding | Evidence |
|---|---|
| Skill peaks at ~19-20 and falls from 21 | yearly change +1.25 (15-17) -> +0.06 (21-24) -> -0.42 (27-30) |
| Staff quality, club level and tournament tier do not affect growth | correlations -0.02..+0.02; same curve in weakest and strongest clubs |
| Playing time and *opponent strength relative to your own skill* do | +0.24 Skill per 100 maps; +0.43 Skill per opponent point (t=40) |
| Cause: each player draws a career arc (steady / riser / fader / late) once, from age and rating only | 51% of arcs are faders (83% at 27+); independent of playing time; potential does not pull players up after ~19 |
| Coaching can only move gain by +-12% by design, and the coach signal sits at its floor for 64% of players | decompiled constants; Q distribution |
| Match engine uses sub-attributes (AWP, Rifle, Grenades, Clutch, Reaction, Creativity); "Skill" alone explains 14% of K/PR | regression on 26k player-windows |
| The world is stable (top-50 rating flat over 3 years) | so a redesign must not inflate it |

## Result (offline, 100 seeds x 8 years, stars per year)
| Age | game today | patched model | design target |
|---|---|---|---|
| <=17 | +0.11 | +0.21 | +0.16 |
| 17-19 | +0.05 | +0.12 | +0.10 |
| 19-21 | -0.01 | +0.02 | +0.06 |
| 21-24 | -0.08 | -0.02 | +0.03 |
| 24-27 | -0.13 | -0.05 | -0.03 |
| 27+ | -0.21 | -0.19 | -0.18 |

Driver ordering after tuning (low vs high input, stars/yr): playing time **+0.13**, coaching **+0.07**, environment (opponent strength + competition results) **+0.05**, determination **+0.03**, ambition **+0.02**. Top-50 level stays within +-0.1 of today.

## Repo layout
- `analysis/` exploratory scripts, regressions, the arc simulator (`arcvec.py`), tuner (`tune.py`), validation (`validate.py`), IL tools (`dec.py`, `il.py`, `txcheck.py`)
- `sim/` earlier leader-supply (IGL) simulations and the MessagePack decoder
- `export/` export scripts and the small result files
- `plugins/` BepInEx plugins: `growthv2` (the patch), `settings-dump`, `click-logger`
- `tools/overnight_runner.py` the unattended runner
- `docs/` design draft, roadmap, robustness report, crash investigation

## Live testing
The patch was installed on a fresh career (day one, so every arc is drawn by the patched rules). First 500 arcs, shapes the mod would draw vs what the plugin draws: steady 158 -> 151, riser 78 -> 171, fader 256 -> 166, late 8 -> 12, matching the offline model. A 2-year unattended run (snapshot every 28 game days) is the acceptance test; results go in `docs/`. A crash that looked like the plugin's fault turned out to be a third-party mod: see `docs/crash-investigation.md`.

### Live A/B results (same start world, stars per year by age band, <=17 / 17-19 / 19-21 / 21-24 / 24-27 / 27+)
| Career | Year | Bands | Top-50 stars |
|---|---|---|---|
| Unpatched | 1 / 2 | .42 .12 -.02 -.09 -.12 -.21 / .13 .07 .01 -.09 -.13 -.22 | 4.30 / 4.32 |
| Every arc patched | 1 | .71 .41 .29 .11 .02 -.21 | 4.84 (inflated) |
| Mixture patch (shares by age) | 1 / 2 | .33 .13 .01 -.03 -.07 -.25 / .12 .08 .04 -.03 -.01 -.24 | 4.37 / 4.64 |

The first live run showed the simulator badly underestimated the patch (arc draws at career start are simultaneous, and the sim's gain settings were pushed to its limits by a potential cap). A per-age mixture (patch only a share of new arcs) fixed the young ages and improved 21-27; elite inflation and the 27+ band are being tuned.

## Requirements
Python 3.11+ with `numpy pandas dnfile dncil minidump` (`pip install -r requirements.txt`); .NET 8 SDK to build the plugin; BepInEx 6 (IL2CPP) in the game folder.

## Reproduce
1. Run the game with the Driver enabled and `tools/overnight_runner*.py` to simulate and snapshot a career.
2. `export/export.py` and `export/export_snap.py` flatten the save files to CSV (not included).
3. `analysis/an.py ... pt.py ... st2.py` reproduce the findings; `analysis/arcvec.py`, `tune.py`, `validate.py`, `robust.py` run the simulator, tuning and robustness batches; `analysis/nf_table.py` builds the local `growthv2-baseids.txt` from your own career export (not shipped, it is game data); `analysis/compare.py` compares a live run to the sims.
4. Build the plugin: `dotnet build plugins/growthv2 -c Release`, copy the DLL plus the `growthv2-*.txt` / `.tsv` data files into `BepInEx/plugins/EM26.GrowthV2/`. Safety switches (`Stage`, `Transpilers`, `ArcPatch`, `Productivity`, `Apply`) are in the generated BepInEx config.

## Status and caveats
- Offline model validated against the real game's age curve (replica is 0.04-0.09 stars optimistic, so results use a bias correction).
- Plugin runs live without errors; the constant rewrites are checked statically against the mod's IL. Still open: a live competition-results ledger (environment term uses a club-rank proxy), ambition persistence/UI, and the newgen/staff work (roadmap phases 4-5).
- Scripts contain machine-specific paths (`C:/Users/USER/...`, `D:/Games/...`); adjust before running. Data tables are not included (they derive from the game).

## Licence
My code and notes are under the [MIT licence](LICENSE). The licence does not cover *Esports Manager 2026* or the EMSkin mod, which belong to their authors; `docs/` describes the mod's behaviour as observed for interoperability. If you are one of those authors and want something removed, open an issue.
