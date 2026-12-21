# Crash investigation: a native crash that was not the plugin's fault

**Symptom.** After installing the growth plugin, the game crashed every time a new career was created (at the team click), with a native access violation (`0xc0000005`) in `coreclr.dll`.

**Tooling.** `tools/crash_report.py` parses the newest Windows minidump (pure Python, `minidump` package): exception, faulting module, return-address scan of the crashing thread, modules involved, last lines of the BepInEx log.

**Findings from the dump.** The same address in 5/5 crashes: the .NET JIT (`clrjit.dll`) crashed while compiling managed code, reached from managed Regex code, which was called from the game's IL2CPP code. The fault is inside the BepInEx runtime/mods, not in game code.

**Bisect (one change per attempt, each attempt = fresh boot + new career):**

| Installed | Result |
|---|---|
| my plugin at stage 0 (patching nothing) | crash |
| my plugins removed, original mod set | crash |
| BepInEx disabled (vanilla game) | works |
| iamgri mod only | works |
| + ModKit Branding | works |
| + WSM Framework | works |
| + QoL Suite | **crash** |
| everything except the QoL Suite, plus Growth V2 and Click Logger | works |

**Conclusion.** The crash came from the third-party QoL Suite (its "remember last database as default for new games" feature is the prime suspect: it applies an `.emdb` at new-game time, which the iamgri mod also does at the menu). Pre-existing saves are unaffected because the feature only acts on new games. The growth plugin was cleared by the bisect.

**Side finding.** The iamgri mod reloads its whole core assembly each time a game is left, so a patching plugin must follow each new generation (plugin v0.4 does).

**Lessons.** Bisect before theorising; make every component switchable (the plugin has `Stage` and per-component switches); build a crash reader early.
