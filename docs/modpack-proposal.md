# Proposal for the EMSkin / Increased Realism authors

This plugin patches your mod at run time. It would be more reliable inside the mod. Everything here is MIT licensed: take any part, with or without credit.

## Suggested order
1. **Fixes with no design change.** AI counters lost on load (`AiMemory.cs`); step-down comparison in `ClubPlan.MoveNo`, `>=` in place of `==` (`StepDown.cs`); newgen placement limits that should scale with days since the last stop (`DebutPace` in `Plugin.cs`); potential and contract fixes around loan returns.
2. **Memory.** You keep three past tournament years where the base game keeps one, about 1 GB each (`Memory.cs`).
3. **Event count defaults.** `Tier4PerYear = 550` gives about 806 events a season against the game's 300. Fewer events saved memory but slowed youth development at lower-ranked clubs, so a middle value needs more testing ([results.md](results.md)).
4. **Development model.** Arcs that respond to playing time, coaching and competition; primes; natural fitness; newgen intakes. Measured over five seasons ([results.md](results.md)).
5. **Optional rules** players can switch off: academy loan ban and graduation, fewer lower-tier prime bonuses, stand-ins, nicknames, 28-day fast forward, monthly AI loans. Run in simulation, little hands-on testing.
6. **AI morale** (`LoanPass.cs`). Newest part, **untested**.

## Also worth knowing
- WSM Framework claims your `gsl4x4-se8` events as its own 32-team format and their playoffs stall (`StallFix.cs`). Its author should hear of it.
- The mod's AI clubs lend academy players only, so blocking academy loans alone leaves no loans at all; the monthly pass restores them for benched seniors.
- Academy promotion needs a parent squad under seven, so strong prospects can stay in academies for years and be loaned out indefinitely.
- The mod's AI turns are counted in frames (one in 120). At a 60 fps cap each wait is about two seconds.

## Where to hook
The plugin attaches by class and method name (see each file's `Hook`), and switches itself off if the mod version is not 4.1.1. In your source these would be ordinary edits to those methods.

## What we would need from you
Which parts you want, the version to target, and whether you prefer pull-request style changes or notes to reimplement. There is one further matter we would like to discuss privately.
