# EM26 Growth: player development, AI and performance work for *Esports Manager 2026*

A BepInEx 6 (IL2CPP) plugin, with the research behind it, that aims to make *Esports Manager 2026* (a Counter-Strike management game) behave more like a long-running football management sim: careers that depend on playing time and coaching, AI clubs that manage their squads, and long saves that stay usable. It runs on top of the community "EMSkin / Increased Realism" mod (iamgri, version 4.1.1) and is written to be offered to that mod's authors.

> Independent fan project. Not affiliated with the authors of the game or the mod. No game assets, saves, mod binaries or decompiled code are included.

## What it does

| Area | Summary |
|---|---|
| Development | Career arcs driven by playing time, coaching, competition and determination; potential, temporary primes, natural fitness, newgen intakes |
| AI clubs | Academy rules (no academy loans out, graduation, transfer requests), monthly loans of benched players, morale for AI players (**untested**) |
| Staff | Aptitude gate for retiring players, pruning of unused staff, leadership mentoring |
| Fixes and performance | Loan contracts, stalled playoffs, AI counters lost on load, newgen names, season memory |

Full list with test status: [docs/features.md](docs/features.md).

## Status (26 December 2026, version 0.9.10)

| Tested in unattended runs | Result |
|---|---|
| One career, 2026 to late 2031 (0.9.10, fewer events) | Completed |
| Monthly AI loans, three 2-year runs against three without | 138 loans per run, no `[Error]` log lines, no consistent change in development |
| Fewer tournament events, five 2-year runs | Less memory, but **slower youth development at lower-ranked clubs** |
| Loans without the monthly cap, and AI morale (newest code) | **Untested**; a run is in progress |

Details and figures: [docs/results.md](docs/results.md).

## Known limitations

- The newest version has had no long-run test.
- Hands-on play testing is limited; nearly all evidence comes from simulated careers.
- Run counts are small (one to five per setting).
- Late-career memory use is high, and newgen full names still repeat.

## Documents

- [Features](docs/features.md): what the plugin changes and whether each part has been tested.
- [Results](docs/results.md): long run, loan and event-count measurements.
- [Modpack proposal](docs/modpack-proposal.md): for the EMSkin authors, what to take into the mod and in what order.
- [Developer feedback](docs/developer-feedback.md): for the game's developer, faults and design limits found in the base game.
- [Performance audit](docs/audit-2026-12.md) and [early growth research](docs/growth-research.md).

## Install

Requires BepInEx 6 (IL2CPP) and EMSkin 4.1.1; the plugin does nothing on another mod version.

1. Check the game path in `plugins/growthv2/GrowthV2.csproj`.
2. `dotnet build plugins/growthv2 -c Release`
3. Copy the DLL and the `growthv2-*.txt` / `.tsv` files into `BepInEx/plugins/EM26.GrowthV2/`.
4. Set `Apply = true` in the BepInEx config (the default only logs).

Settings are in `growthv2-theta.txt`. `growthv2-baseids.txt` (the list of starting players) is not shipped because it is game data; `analysis/nf_table.py` builds it from your own career export. Back up your saves first.

## Repository layout

- `plugins/growthv2/` the plugin; `plugins/click-logger`, `plugins/settings-dump` research helpers
- `tools/` unattended runner, memory logger, launcher, tactic-set manager
- `analysis/`, `sim/`, `export/` data analysis, offline simulators and save decoder
- `docs/` the documents above

Scripts contain machine-specific paths and expect your own run data; adjust before running.

## Licence

My code and notes are under the [MIT licence](LICENSE). It does not cover *Esports Manager 2026* or the EMSkin mod, which belong to their authors. If you are one of them and want something removed, open an issue.
