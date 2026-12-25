# EM26 Growth: player development, AI and performance fixes for *Esports Manager 2026*

A plugin and research notes for *Esports Manager 2026* (a Counter-Strike management game) running with the community "EMSkin / Increased Realism" mod. It started as an investigation into why players stop developing, and grew into fixes for progression, AI behaviour, contracts, memory and names.

> Independent fan project. Not affiliated with the authors of the game or the mod. No game assets, saves, mod binaries or decompiled code are included.

## Where it stands (25 December 2026)

| Version | State |
|---|---|
| **0.9.9** | Ran a career from 2026 to late 2031 unattended. All health checks pass every year. |
| **0.9.10** | Compiles and has had two code reviews. **Not yet run in game.** |

## Documents

- [Features](docs/features.md): everything the plugin changes, and whether each part has been tested.
- [Results](docs/results.md): the five-year run, memory and event findings.
- [Modpack proposal](docs/modpack-proposal.md): for the EMSkin authors, what to take into the mod and in what order.
- [Developer feedback](docs/developer-feedback.md): for the game's developer, faults and design limits found in the base game.
- [Performance audit](docs/audit-2026-12.md) and [early growth research](docs/growth-research.md).

## Install

BepInEx 6 (IL2CPP) and EMSkin 4.1.1. Build with `dotnet build plugins/growthv2 -c Release`, then copy the DLL and the `growthv2-*.txt` / `.tsv` files into `BepInEx/plugins/EM26.GrowthV2/`. The plugin does nothing on another mod version. Settings are in `growthv2-theta.txt`; set `Apply = true` in the BepInEx config (the default only logs).

`growthv2-baseids.txt` (the list of starting players) is not shipped because it is game data; `analysis/nf_table.py` builds it from your own career export.

## Repo layout

- `plugins/growthv2/` the plugin; `plugins/click-logger`, `plugins/settings-dump` research helpers
- `tools/` unattended runner, memory logger, launcher, tactic-set manager
- `analysis/`, `sim/`, `export/` data analysis, offline simulators and save decoder
- `docs/` the documents above

Scripts contain machine-specific paths; adjust before running.

## Licence

My code and notes are under the [MIT licence](LICENSE). It does not cover *Esports Manager 2026* or the EMSkin mod, which belong to their authors. If you are one of them and want something removed, open an issue.
