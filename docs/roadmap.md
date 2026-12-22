# EM26 growth + staff + ambition roadmap (v1)

Status legend: VERIFIED = read in the mod's decompiled IL or measured on data. INFERRED = reasoned, needs a test.

## 1. How the iamgri mod's growth works (read from `emskin/EMSkinCore.dll`)

* **It replaces the game's growth and decay.** `Growth.Patch` detours `TrainingEventEngine.ComputeDailyTrainingDelta` and `AttributeEngine.GetWeeklyDecaySets` (log line: "FM-style growth on (the game's own growth and decay off)"). VERIFIED.
* **Weekly step.** `Growth.Tick` -> `Growth.Step` per player once a week. Per-slot state lives in `emskin/growth-<slot>.txt`, `growth-path-<slot>.tsv`, `growth-maps-<slot>.tsv`, `growth-leadcap-*.tsv`; yearly attribute CSVs `attrs-<slot>-<date>.csv` include `stars, potential, play, grow, held`. VERIFIED.
* **Per-player Plan** (`PlanOfLocked`): `Pot` (from `RoleStars.RawPotential`, or a curated nick table for real players), `Peak` age = 22 +- 4 draw, `Onset` of decline = 26.5 +- 3 draw, `LeadCap` (leader ceiling, from a leadership-ceiling table). `PeakOf` floors the peak at 19.5 and lowers it for high-potential players. VERIFIED.
* **Inputs already in the formula:**
  * Playing time: `Play = 0.25 + 0.75 * min(1, Maps90/25)` with a team; 0.10 (age<20) or 0.25 without one. `Maps90` is fed by a hook on `FormEngine.UpdateFormAfterMap`. VERIFIED.
  * Determination-like: `Growth.Productivity(prod, seed)` returns a *random* multiplier, mean `0.75 + 0.025*Prod`, sd `0.55 - 0.03*Prod` (clamped 0.05-0.45), floor 0.1. VERIFIED. (Matches our data: no positive effect, since the noise dominates.)
  * Coaching: `Coach` = ratio of the game's own recorded training deltas (default 1.0; 0.85 if on a team and none recorded). It is not a function of staff attributes. VERIFIED from code; effect measured as ~0 on data.
  * Environment: `MoveCeiling` shifts the player's effective ceiling using `TeamLevel` (club rank from the VRS log), `TeamFive`, and per-player `Work`/`Trend`/`Shift` state. It keys on club rank, not opponent strength. VERIFIED structure; formula details not yet read.
  * Decline: starts at `Onset`; there are weekly decline constants (~0.048 and ~0.0058 per week), role "rust floors" (e.g. a rifler's AWP), and `Immunity` as fitness. VERIFIED constants, semantics INFERRED.
* **Newgens are separate**: `Regens` (Draw, Lambda, Nations, YoungShare, RollStars, Birth, UniqueNick). VERIFIED.
* **Open contradiction:** the plan says peak ~22, onset ~26.5, but the data show Skill peaking at ~19-20 and falling from 21. Cause not yet identified (candidates: `PeakOf` floor and star shift, `Anchor`/`PotOf` pulling toward potential, rust floors, `MoveCeiling`). This is Phase 0.

## 2. Design (agreed direction)

Playing time > coaching > determination, with competition level as a gate and ambition + determination controlling speed only (never the ceiling).

```
dAttr/week = AgeCurve x Headroom(Pot, current) x Q x S  -  Decline x (1 - Mitigation)
Q = 0.45*PT + 0.30*CO + 0.25*EV
S = 0.75 + 0.5*(0.6*Det + 0.4*Amb)
```
PT = playing time (saturating, ~120 maps/yr = 0.8). CO = staff quality vs the player's own level. EV = opponent strength relative to the player's own skill (data: +0.43 Skill/yr per opponent point) blended 70/30 with tournament reputation. Det = Productivity. Amb = new attribute.

## 3. Phases

### Phase 0 - Diagnose why decline starts at 21 (no game changes)
1. Decode `attrs-<slot>-*.csv` (potential, play, grow, held) against our snapshots to see whether players stall at `potential` or at plan Peak/Onset.
2. Read `PeakOf`, `PotOf`, `Anchor`, `MoveCeiling`, `Step` decline branches into a readable pseudo-code (IL dumps are in `analysis/il_dump/`).
3. Re-implement `Step` offline for 200 players and compare to observed weekly changes.
Done when: we can predict a player's yearly change within ~0.3 Skill.

### Phase 1 - Offline model and calibration
Fit PT/EV/CO shapes on `export/player_year_growth2.csv`; simulate the real population 10 years. Acceptance: top-50 average Skill 17.0-17.3 +-0.5; peak age 24-26; well-staffed, playing academy youths grow measurably faster than neutral; IGL supply 3-8 exceptional.

### Phase 2 - `EM26.GrowthV2` plugin (own BepInEx plugin, loads after EMSkin)
Preferred: Harmony patches on the mod's managed `Growth` methods (managed code, so normal Harmony works):
* 2a `Growth.Productivity` -> Determination x Ambition speed term (deterministic plus small noise).
* 2b `Growth.MoveCeiling` / `Growth.TeamLevel` -> environment = rolling average opponent strength relative to own skill + tournament reputation (the `f5` weight; tier table from `tournaments.csv`).
* 2c Coaching term from staff attributes (see Phase 4).
* 2d `Growth.PeakOf` and Plan `Peak`/`Onset` -> new age curve; mental attributes decline later; Leader never before 36.
Fallback: switch the mod's growth off (`Growth.On`) and run our own weekly step. Pin to the mod version (`emskin/version.txt`) and refuse to patch if it changes.

### Phase 3 - Ambition attribute
* Storage: plugin-owned file per slot keyed by player id (same pattern the mod uses); no save-format change.
* Generation: newgens draw 1-20, weakly correlated with Productivity and Loyalty; existing players back-filled from their Productivity/Loyalty/Stress with noise; matures with age like the other hidden stats.
* Effect: speed term S (Phase 2a) and contract/transfer behaviour for AI clubs (optional later).
* Display: personality label combining Ambition, Productivity, Loyalty, Stress, Leader (FM-style: "Driven", "Complacent", "Natural leader", "Trained leader") so the number stays hidden; also solves the earlier natural-vs-developed leader tag.
Risk: the profile UI belongs to the mod (`TrainingTab`/profile pages), so label placement needs a look at its UI code.

### Phase 4 - Staff changes
| # | Change | Where |
|---|---|---|
| 4.1 | Retired players become coaches, analysts or scouts with their real names, nationality and mapped attributes (Tactic -> coach Tactic, Leader -> Leadership, Creativity/Tactic -> analyst Insight); add the missing Scout outcome | `RetirementRoll` / `RetirementStaffOutcome` (enum has Undecided/None/Coach/Analyst only) |
| 4.2 | Staff nationality follows the club's national scene and stops drawing from tiny nations (12-16% of staff today) | staff generator (find via `Staff` hooks / `staffcensus`) |
| 4.3 | Staff quality drives growth: coach Skill/Tactic for skill attributes, physio/fitness for decline mitigation, psychologist for hidden stats and Ambition; effect applies only when the staff rating exceeds the player's own attribute; academy budget/facilities scale it | Phase 2c |
| 4.4 | Restore the full psychological training pool (game has 6 attributes; the mod's Training page shows only Teamwork) | mod's `TrainingTab` |
| 4.5 | Leadership mentoring: coach Tactic + analyst Insight raise the player's `LeadCap`; Leader may grow past 28; IGLs retire ~4 years later; retired IGLs coach; hard cap keeps ~4 exceptional IGLs | Plan `LeadCap` + leader branch of `Step`; offline sim already done |
| 4.6 | Staff UI shows what each staff member actually contributes | UI, last |

### Phase 5 - Newgens (`Regens`)
Dynamic nation weights from results; abstract tier-5 ladder with seasonal cohorts (FACEIT/ESEA-style), orgless prospects; hidden 1-200 ability with relative stars; fix over-represented nations (Denmark 9% of newgens).

### Phase 6 - Shop, basecamp, AI infrastructure
Unresolved: whether bonuses apply instantly, whether AI buys items. Needs the shop catalog (0 items from the dump) and an in-game test.

### Phase 7 - Validation
Overnight 10-year runner on a fresh career with the new plugin; same metrics as the baseline below; compare with `analysis/an.py`, `full1-3.py`, `pt.py`.

## 4. Baseline to beat (current game, 3 years)
Skill change/yr by age 15-17 +1.25, 17-19 +0.78, 19-21 +0.22, 21-24 +0.06, 24-27 -0.21, 27-30 -0.42, 30-34 -0.95. Playing time +0.24 per 100 maps; opponent-relative strength +0.43 per point; staff, tier, club level, Productivity ~0. Top-50 Skill 17.0-17.3, age ~23.5. Leaders 15+: 24 -> 35 active. Newgens ~420/yr, age 17.6.

## 5. Risks
* The mod is closed source and may update; patches must be version-pinned. Modifying it at runtime is for personal use; the author's licence is unknown.
* Attribute totals can inflate or deflate if the calibration is off; Phase 1 gate prevents this.
* AI clubs and the user's players must use the same rules; no per-user special cases.
* Scratch career only for tests; back up saves before enabling the plugin.

## 6. Decisions needed
1. Ambition as a new hidden attribute with personality labels (recommended) vs derived from existing stats.
2. Patch the mod's methods (recommended) vs switch its growth off and run our own step.
3. Whether Phase 0 should use the game running (Driver `growthpath`/`growthshadow`) or stay offline on the CSVs.

## 7. Phase 0 results (offline, 2026-12-21)

Backup: `em26-research/backup-2026-12-21/` (mod DLLs, config, growth tables, 3 slot saves, MD5 manifest).

Decisions taken: Ambition = new hidden stat with personality labels; patch the mod's methods; offline first, game tests after.

* **The mod has a second growth layer: `GrowthPath`.** Each player draws career "chapters" with a shape (steady / riser / fader / late bloomer) plus parameters (start rating L0, log-gain, tau, slide, sag, role, coach signal Q, etc.), stored in `emskin/growth-path-<slot>.tsv` (7,906 rows in the K1ck career). VERIFIED.
* **Shapes (shape code 2 = fader, assumed from Report order):** 51% of all paths are faders; by age at chapter start: <=17 8%, 17-19 14%, 19-21 20%, 21-24 36%, 24-27 58%, 27+ 83%. Riser share falls from 28-29% (<19) to 15% (21-24) and 0% (27+). So after ~19 most players are on a falling arc by construction.
* **Shape does not depend on playing time:** faders 39-46% at every playing level. The arc is a drawn lottery, not earned.
* **Potential is not an attractor after ~19:** players 1-2 stars below their potential still lose ~0.07 stars per year (age 19-25), same as players at potential. Potential itself barely moves (+0.02/yr).
* **Coach signal exists but is saturated:** Q = clamp((coach ratio - 1.05)/0.10, -1, 1). 64% of players sit at the floor (-1), only 9% above 0, yet Q correlates 0.55 with the club's best coach Skill/Tactic. So staff quality is measured, but the scale is mis-centred and the downstream weight is small (measured growth vs staff correlation ~0).
* **`play` (1-5) and `grow` (1-5) in the yearly CSVs** are the mod's own categories; `grow` = -1 (2,068 players) means no growth path/none.

Implications for the plan:
1. Phase 2 must replace the *shape/arc draw* (GrowthPath.Draw/Target), not just Productivity: arcs should be conditioned on playing time, environment, coaching and Det/Amb, and should end at potential for risers.
2. Re-centre Q (reference 1.05 -> the observed median) so staff quality spans -1..1.
3. Still to read: `Step` weights (how Q, Play, Prod enter), `GrowthPath.Target` (tau/gain mechanics) and `Draw` (shape probabilities). Then verify with the Driver commands `growthpath` and `growthshadow` in the running game.

## 8. Mod model fully read + patches prepared (2026-12-21)

### The mod's arc model (decompiled: `analysis/il_dump/*.dec.txt`, tool `analysis/dec.py`)
* `GrowthPath.Draw(id, chapter, age, L0=4*stars, ..., Q, T0, ...)` draws an Arc: shape by a fitted multinomial logit (steady/riser/fader/late), then `LogG, Tau, D(duration), Sl(slide), TF, A(ageing start), Room(=max(.05,5.2-stars)), Bs(bump volatility)`.
* `GrowthPath.Target` advances the arc each step: effective clock `Te += dt * 0.5 * Play` (Play = 0.25+0.75*min(1,Maps90/25)); gain `G = exp(LogG + 0.12*Q)`, `tau = Tau/(1+0.1*Q)`; random walk `Bs*sqrt(dt)*N(0,1)`; "Job" = star level of the club's rank (`JobTo`: top20 3.8, top50 3.1, top100 2.8, else 2.3) lifts faders.
* `GrowthPath.Own`: riser/late: `G*(1-exp(-Te/tau))`; fader: `-Sl*min(t,TF) + min(max(0,Job),0.25t)`; all shapes: ageing `-0.0204*(clip(age-A,0,t)+0.5*clip(age-31,0,t))` (tiny; the decline comes from fader slides).
* Consequences: coaching can only move gain by +-12% and clock by +-10% by design; playing time only speeds the clock of risers; the shape (the big lever) is drawn once from age and stars only.
* Replica check (`analysis/arcsim.py`): own()+Walk-Sag reproduces actual stars change with r=0.56 (means: -0.086 vs -0.099).

### Patches prepared (not installed): `plugin-growthv2/` (built: `bin/EM26.GrowthV2.dll`)
| Patch | Target | What it does |
|---|---|---|
| P1 | `Growth.Step` prefix | captures the player and date so Draw knows who it is for |
| P2 | `GrowthPath.Draw` postfix | recomputes shape probabilities from the mod's own baseline table x Q=0.45*PT+0.30*CO+0.25*EV; applies speed (Det/Amb) to LogG; raises ageing start A to >=27; softer slides for age<=24; re-centres Q |
| P3 | Ambition | `Ambition(id,Prod,Loyalty)` deterministic hidden stat 0..1 + `AmbitionLabel` personality labels (Natural leader, Driven, Hungry, Complacent, Content, Loyal, Balanced) |
Safe defaults: `Apply=false` = shadow mode (logs the shapes the mod drew vs what V2 would draw, every 500 arcs); refuses to patch if `emskin/version.txt` is not 4.1.1; every patch wrapped in try/catch. Config via BepInEx cfg (weights, ambition share). Known v0.1 gaps: potential/headroom not read yet (assumed 1.0), environment uses the club-rank "Job" proxy (not opponent strength), coaching uses the mod's Q (saturated), Ambition not persisted/shown in UI.

### Offline sim (arc-level, `analysis/arcpop.py`, results `export/sim_baseline.csv`, `export/sim_patched.csv`)
Mean change in stars per year by age band:
| Age | real game (4 y) | sim baseline | sim patched |
|---|---|---|---|
| <=17 | +0.112 | +0.023 | +0.059 |
| 17-19 | +0.048 | +0.010 | +0.025 |
| 19-21 | -0.010 | -0.007 | -0.006 |
| 21-24 | -0.078 | -0.048 | -0.012 |
| 24-27 | -0.126 | -0.094 | -0.044 |
| 27+ | -0.210 | -0.132 | -0.130 |
The replica is biased optimistic by ~0.04-0.09 (young growth too low, old decline too mild), so only the patched-minus-baseline difference is meaningful: +0.04 young, +0.04 at 21-24, +0.05 at 24-27, ~0 at 27+. The first guess of parameters does not yet turn 21-27 into growth/flat as designed; tuning is the next step. Top-50 stars and age stay close to baseline in both (no inflation).

### How to compare against the real game
1. Install the plugin in shadow mode on a scratch career; compare logged shape counts with `sim` predictions.
2. After running, `py -3 analysis/compare.py <slot>` prints real stars change by age band and top-50 level next to the sim tables.

## 9. Tuning batch (2026-12-21, offline)

* Fast vectorised sim `analysis/arcvec.py` (staggered arcs, retirement/newgen replacement, 0.05 s per 8-year run); tuner `analysis/tune.py` (random search + 12 local-refinement rounds on 16 cores, ~1,500 candidates x 4 seeds x 8 years, plus 10 counterfactual sims each); validation `analysis/validate.py` (100 seeds). Final parameters `export/theta_v4.json` -> `plugin-growthv2/growthv2-theta.txt` (the mod's own ageing constants 0.0204/0.0102 are kept because the plugin cannot patch them).
* Sim baseline is bias-corrected to the real game (bias = real - replica per age band).
* Result (real units, stars/yr, 100 seeds, 95% CI <= 0.002):

| Age | real baseline | patched v4 | target |
|---|---|---|---|
| <=17 | +0.112 | +0.223 | +0.16 |
| 17-19 | +0.048 | +0.128 | +0.10 |
| 19-21 | -0.009 | +0.028 | +0.06 |
| 21-24 | -0.077 | -0.013 | +0.03 |
| 24-27 | -0.127 | -0.067 | -0.03 |
| 27+ | -0.209 | -0.178 | -0.18 |

* Driver effects (stars/yr, ages 17-27, low vs high input): playing time 0 -> 200 maps **+0.136**, coaching 0.1 -> 0.9 **+0.070**, determination **+0.039**, environment **+0.035**, ambition **+0.027**. Order matches the brief (playing time > coaching > determination). Best vs worst conditions: ages 17-19 +0.33 vs -0.03, 21-24 +0.20 vs -0.06.
* Stability: top-50 stars 4.40 -> 4.65 (year 1-2 transient) -> 4.46 (year 8); top-50 age 23.8 -> 26.4; population mean 2.27 -> 2.44 plateau 2.39 at year 8 (+5% vs start, baseline drifts -6%); mean age unchanged.
* Not reached: 21-27 stays slightly negative instead of flat/positive (limited by the fixed ageing constants and fader slides); young growth is stronger than the target; environment effect is small because the live proxy (club-rank "Job") has little spread.
* Plugin v0.2 (`plugin-growthv2/bin/`): theta-driven shape re-weighting, speed/gain/duration changes in `Draw`, and a `Target` prefix that replaces the playing-time clock factor; potential read from `Growth._plans`; still `Apply=false` by default.

### Decision: ready for a live shadow test
Enough data for the live patch step (shadow first, then apply on a scratch career, then compare with `analysis/compare.py`); more offline tuning would only fit noise given the replica's 0.04-0.09 bias. Live-only unknowns: whether `Draw`/`Target` argument positions match (checked by shadow logging), real opponent-strength environment (v3), real staff quality for coaching (v3), Ambition persistence/UI.

## 10. Competition-results environment + deep patches (2026-12-21)

* **Competition results as environment signal.** `export/team_tournament_results.csv` (22,262 team-tournament rows from `t[16]` final standings): achievement = prestige (tournament weight/4.3) x placement factor (1st 1.0, 2nd 0.8, top4 0.6, top8 0.4, top16 0.25, else 0.1), summed per team over the growth window. Club achievement adds explanatory power to youth growth about as much as opponent strength (R2 0.173 -> 0.227 alone, 0.251 for opponent strength, 0.259 both; tier-0/1 results alone t=34), with much better spread than club rank (mean 0.65, sd 1.29). Sim environment = 0.625 x opponent-relative + 0.375 x results (`ev_ach`); environment effect rose from +0.023 to +0.045 stars/yr. **Live gap:** the plugin still uses the club-rank proxy until a results ledger reads `DataTournament.FinalList` on `Finish()` (v0.4).
* **Deep patches** (`Tx` in `Plugin.cs`, Harmony transpilers; each constant becomes `Tx.Get(key, original)`, inert until the key is in `growthv2-theta.txt`): `GrowthPath.Own` ageing rate 0.0204, second ageing start 31, ratio 0.5, job lift 0.25, slide cap 2; `GrowthPath.Target` coach effect on tau 0.1 and gain 0.12; `Growth.Step` coach-signal centre 1.05 and width 0.1, decline pace (31, 1.3, 0.8), attribute-level decline (age 31, 0.0479, 0.00575 per week); `Growth.Productivity` replaced by a near-deterministic multiplier. Static check (`analysis/txcheck.py`) confirms every pattern matches exactly the intended IL sites: Own 5, Target 2, Step 15 (11 distinct keys). Runtime check with the real DLL was not possible outside the game (the game's Harmony build crashes under a desktop .NET runtime), so the first runtime test is the shadow run.
* **Retune with free ageing constants (v5):** same band results as v4 (21-24 -0.016, 24-27 -0.054); the binding constraint is the fader slide, not the ageing constant. Final parameters in `export/theta_v5.json`.
* **Portfolio repo:** `C:\Users\USER\em26-portfolio` (local only, one commit, no game data or binaries).

## 11. Robustness batch (offline, while idle)
Full text in `design/robustness_report.txt`.
* **20-year horizon (30 seeds):** patched population mean 2.27 -> 2.42 (year 4) -> 2.30 (year 20); baseline 2.27 -> 2.13. Top-50 4.40 -> 4.71 (transient) -> 4.21 at year 20 (baseline 4.49): the elite erodes ~0.2 stars in the long run, to be watched in the live run.
* **Sensitivity (+-25% on each parameter):** `q0` is the dominant lever (+-0.14 mean stars, +-0.12 top-50), then `young_lim`, `cap_pot`, `age2_start`. This is the inflation risk if the live quality inputs differ from the sim's.
* **Fix:** world-neutral centring (`auto_q0`): the plugin centres quality on its running world average (minus `q_off`=0.13). Test with the quality scale shifted by +-0.15: fixed centring swings the world (mean stars 2.20 to 2.56), auto-centring keeps it at 2.45-2.46 with identical age bands.
* **Starting worlds:** older/younger populations and weaker/stronger staff give the expected ordering; strong staff (0.9) lifts mean stars to 2.53, weak (x0.6) to 2.31.
* **Academy scenario (ages <=19, 3 years):** best staff + plays +0.36/+0.20 stars/yr (ages <=17 / 17-19), best staff benched +0.16/+0.07, worst staff + plays +0.24/+0.11, low determination +0.19/+0.08; current mod: +0.04/+0.02 whatever the staff or playing time.
* **Plugin checks:** argument positions confirmed from method signatures (Draw: id[0], age[2], L0[3]; Target: player[0], id[1], age[3], play[9], date[10]; Step: player[0], date[1]; Productivity: plan[0], prod[1], date[2]; Maps90(player, int), DayNo(DateTime)). Plugin v0.3 rebuilt with auto-centring.

## 12. Live finding: the mod reloads its core on every game exit (2026-12-21)
The iamgri mod loads `EMSkinCore.dll` with `Assembly.Load(bytes)` and, when a game is left, loads a fresh copy ("core loaded (generation 2)") so the next save starts clean. Plugin v0.3 patched only generation 1 and a native crash (0xc0000005 in coreclr) followed when a new career was started after loading and leaving the K1ck save. Cause not proven (the old patches, memory at 6 GB game heap, or the reload itself), but plugin v0.4 now attaches to every EMSkinCore generation (AssemblyLoad event, UnpatchSelf, re-patch from the new assembly's own types). Safe test order: fresh boot -> new career directly (generation 1), no saves loaded first.
QoL Suite 2.1.0 crashes new-career creation (JIT access violation); parked. Found 2026-12-21 by bisect: iamgri alone OK, +Branding OK, +Framework OK, +QoL crash.

## 13. Live results, 2026-12-21 (same start world, 4 careers)
Mean change in stars per year by age band (<=17 / 17-19 / 19-21 / 21-24 / 24-27 / 27+) and world level.
| Career | year | bands | top50 | >=4.5 | >=4 |
|---|---|---|---|---|---|
| baseline K1ck (mod today) | 1 | .415 .115 -.019 -.089 -.122 -.211 | 4.30 | 11 | 44 |
| baseline K1ck | 2 | .128 .070 .013 -.086 -.129 -.221 | 4.32 | 15 | 40 |
| baseline replicate (unpatched; plugin missed the reloaded core) | 1 | .317 .094 -.004 -.117 -.178 -.157 | 4.26 | 9 | 46 |
| baseline replicate | 2 | .093 .092 .056 -.091 -.138 -.169 | 4.31 | 13 | 49 |
| strong patch (every arc patched) | 1 | .710 .412 .287 .110 .016 -.208 | 4.84 | 64 | 157 |
| mixture patch (s 10/10/15/50/60/0%, elite damp to 20% at 4.5) | 1 | .334 .125 .006 -.032 -.069 -.252 | 4.37 | 11 | 65 |
| mixture patch | 2 | .123 .080 .043 -.026 -.007 -.240 | 4.64 | 34 | 106 |
* The mixture patch does what it was designed for at 21-27 (+0.06 / +0.12 vs baseline in year 2) and leaves the young alone, but the 27+ band is worse (-0.24 vs -0.17..-0.22: the plugin's ageing constants) and the elite still inflates in year 2 (top50 +0.33, >=4.5 stars 34 vs 13).
* Retune applied to theta (no rebuild needed for the shares): mod ageing constants kept; s_3 0.55, s_4 0.60; plugin v0.5 adds elite damping keys (`elite_from` 3.0, `elite_to` 4.2, `elite_damp` 1.0: no V2 arcs above 4.2 stars) - built, to be installed when the game is closed. Next test: one more 2-year run, then 5 years.

## 14. Runaway ceiling found (Ro1f, 2026-12-21)
In the mixture-patch career Ro1f (Swedish rifler, 21.4, Skill 12, 3.04 stars, potential 3.27) became 4.08 stars (potential 4.08) after one year and 4.99 stars (potential 4.99, ten attributes at 20, club EYEBALLERS -> GL -> Aurora) after two. In both unpatched careers he stays at 3.0-3.2 stars with potential 3.24-3.37. The patch raised his gain, but the jump in *potential* is the mod's dynamic ceiling (`Growth.PotOf` = drawn potential + shift, moved by club level and performance): better rating -> bigger club -> higher ceiling -> more rating. Elite counts show the same thing (>=4.5 stars: 11 -> 34 in two years vs 13 unpatched).
Fix prepared (plugin v0.6, not yet installed): `PotOf` postfix caps potential at drawn potential + `pot_shift_cap` (2.0 rating units = 0.5 stars) and V2 riser gains are clamped (`logg_max` -0.35, so one arc adds at most ~0.7 stars). Together with the elite damping this should stop low-potential players from becoming world-class.

## 15. Prime system (plugin v0.7, installed, untested live)
Spec (agreed): a player earns a temporary potential boost ("prime") when his tournament rating is >= a threshold in 3 separate events of one tier group within a calendar year, and he carried his team (>= +0.10 above his team's mean rating in that event; >= 6 maps per event). Max 2 primes per player, ever; a prime never stacks, a stronger active one blocks a weaker.
| Group (tier) | Rating | Bonus | Length | Triggers/yr in the unpatched K1ck world |
|---|---|---|---|---|
| elite (0-2, majors included) | >= 1.23 | +0.50 stars | 3y if avg >= 1.32, 2y if >= 1.27, else 1y | 31-37 |
| tier 3 | >= 1.32 | +0.25 | 2y if avg >= 1.38, else 1y | ~40 |
| tier 4 | >= 1.36 | +0.10 | 1y | ~30-50 |
Implementation: rating rebuilt per map from the game's `MapRecord` through a Harmony hook on `FormEngine.UpdateFormAfterMap(player, record, bool)`; tournament found with `DataTournaments.TryGetTeamActiveTournament`; events are closed after 10 idle days; primes stored per slot in `emskin/growthv2-primes-<slot>.tsv`; `PotOf` raises potential to drawn + bonus while the prime is active; granting removes the player's arc so the next step draws a fresh (forced riser) arc. Permanent potential drift is capped at 0.5 stars (`pot_shift_cap`). Role fit (best-role check) is not implemented yet: the carry test stands in for it.
Unverified live: that the hook fires, that `Tier` has the values 0-4 (the log prints "ledger sees tier value ..." for each event), and the `_paths` removal. Switch: config `Primes`.

## 16. Offline checks while idle (2026-12-21)
* **Prime ledger replica** (`analysis/prime_sim.py`, `analysis/tourn_export.py`) on two unpatched careers: the iBUYPOWER save (slot 44260, 2026-2027) has the same rating distribution as the K1ck baseline (elite events mean 1.087 vs 1.086, p90 1.253 vs 1.253, share above the 1.23 threshold 13.5% vs 13.3%; tiers 3/4 equally), and the same prime counts in 2026 (elite 32 vs 33, tier 3 16 vs 17; active primes on 2026-12-31: 51 vs 51). So the older save's ratings are not inflated relative to K1ck; the thresholds hold on both. In K1ck (4 years) the rule would grant ~20-33 elite, 17-28 tier-3 and 23-33 tier-4 primes a year (125 active at the peak, ~3.5% of players), 49 players would use both primes.
* **Why the elite inflated** (mixture run, 2026 -> 2028): 25 of the 34 players at >= 4.5 stars started below 3.8 (Rkzinho 15.9 y 2.74 -> 5.0, MahaR 2.76 -> 5.0, Ro1f 3.04 -> 4.99), 125 of the 142 players who gained > 1 star had their potential raised by > 0.5 stars. Capping potential at drawn + 0.5 would have cut the >= 4.5 count from 34 to 10 (unpatched careers: 13-15). The installed `pot_shift_cap` therefore targets the right mechanism; it may deflate the top slightly (10 vs 13-15) - raise to 0.6-0.7 stars if so.

## 17. CA/PA decoupling, 20s budget, primes under CA/PA, population balance (design, not built)

Findings (2026-12-21): stars are a regression of the attributes (R2 0.965); the mod's dynamic ceiling feeds stars back into potential (Ro1f runaway). A 10-twenties cap changes stars by ~0.00 (the 20s sit on hidden/mental attributes), so the lever is the number of 4.5*+ players, not the 20s.
Population: ~1,800 free-agent retirees/yr (mean age 30.7, 1.7*, 99% teamless) vs ~420 newgens/yr -> -1,400/yr (5,725 -> ~3,800 by 2028). Staff grow 5,867 -> 7,044 with ~440-950 external hires/yr (age ~27), none leave. Retirees never become staff.

**CA/PA**: CA (1-200) = fixed linear score of the 20 attributes (weights from the stars regression), stars = display of CA (relative to world). PA (1-200) drawn at generation, immutable except primes; PA is a ceiling on CA, never recomputed from stars. Growth = fraction of (PA-CA) closed per week, rate from playing time > coaching > determination x ambition (already in V2); no ceiling feedback.
**20s budget**: n20(PA) = 0 below ~3.5*, 1 at 4*, 4 at 4.5*, 7 at 4.8*, 10 at 5*; other attributes <= 19.4; per-attribute ceilings assigned at generation (profile-dependent), growth stops at the ceiling.
**Primes under CA/PA**: prime = temporary PA bonus (+10 CA ~ +0.5*, elite; +5 / +2 for tiers 3/4), 1-3 years, max 2, same rating ledger triggers. Bonus lifts the ceiling only; CA must still grow into it, and it reverts (CA decays to PA) when the prime ends.
**Population**: (a) retirees age >=30 with Tactic/Analysis/Scouting above a threshold -> staff (keep nick/nationality), staff hiring from outside reduced accordingly; (b) newgen volume raised to ~retirements, PA drawn by nation weight and tier-5 ladder; (c) staff retire at ~60 so the pool stops growing.
Scripts: analysis/newgen_an.py, cap_sim.py, report.py.

**17b. Prime development under CA/PA (decision 2026-12-21)**: a prime does not add CA directly and does not revert. While active (1-3 y) it (1) lifts the ceiling to PA + bonus (elite +0.5*, i.e. +20 CA on a linear 40 CA/star scale), and (2) speeds growth (`prime_speed`=+50% work-clock rate), forcing a riser arc. CA gained stays when the prime ends; only the lifted ceiling fades, so CA above PA (never above PA+bonus) decays slowly, CA below PA keeps growing normally. Example: CA 120 / PA 160 -> prime year 120 -> ~135 (faster growth), prime ends -> keeps developing toward PA 160 -> 145-150 with coaching/playing time. Built as plugin v0.8 (`StepPost` 20s budget, `prime_speed`, `pot_shift_cap`=1.0 unit, `budget_on`); installed build is still v0.7 until the growth test finishes.

**17c. How FM relates attributes to CA (researched 2026-12-21)**: FM's CA is a weighted sum over attributes above a baseline (about 6), with per-position weights (finishing ~1.55, set pieces/mentals tiny); CA <= PA, and a regen's CA is spent on attributes by training weighting, weak foot also costs CA. Hence a 80/90 player can carry 20 determination: cheap attributes do not draw on the CA pool. EM26's stars already behave this way: regression of CA (=40/star) on attributes (R2 0.965): Skill 3.7 CA/pt, Rifle 1.2, Grenades 1.0, Teamwork 1.0, Reaction 0.8, Creativity 0.65, Eyesight 0.6, Awp/Clutch 0.4, Leader 0.35, Endurance 0.3; Productivity, Conflict, Loyalty, Morale, StressResistance, Tactic, Immunity, Strength, Pistol ~0. So the 20s budget (v0.8) now counts only the CA-weighted attributes (idx 0,1,2,4,5,6,8,9,15,16,19), allowed by PA 3.5/4/4.5/4.8/5* = 0/1/2/5/9; free attributes can sit at 20 for anyone. Calibrated on the db: 5* players have 4-8 weighted 20s.

**17d. Decision (2026-12-21)**: FM24 save RE abandoned (save stores base players in the game DB + diffs; only generated players have readable attribute blocks, 147 usable). CA/PA design uses community knowledge (weighted attributes, CA<=PA, PA fixed). Growth test v0.7 (slot 61473) year 1: bands .390 .114 -.002 -.061 -.080 -.199 (unpatched .415/.317 .115/.094 -.019/-.004 -.089/-.117 -.122/-.178 -.211/-.157), >=4.5*: 9, Leader>=18: 6, >=19: 4.

**17e. Skill excluded from CA/PA (2026-12-21)**: Skill is derived from the other attributes (AimLevel; regression on them R2 0.92), so it is never a CA term or a budget slot. CA (=40*stars) ~ attributes without Skill, R2 0.954; CA per point: Rifle 2.0, Teamwork 1.6, Grenades 1.5, Reaction 1.2, Eyesight 1.2, Creativity 0.9, Clutch 0.7, Awp 0.65, Endurance 0.4, Strength 0.4, Leader 0.26, Immunity 0.2, others ~0 (Pistol -0.2). Budget (v0.8): counted attributes = Awp, Rifle, Grenades, Creativity, Clutch, Leader, Teamwork, Reaction, Eyesight, Endurance; allowed 19.5+ by PA 3.5/4/4.5/4.8/5* = 0/1/2/4/8 (db 5* players: mean 3.8-4.5, max 7-8).

**17f. No hard cap on 20s (2026-12-21)**: a 3.5* player may have 20 Productivity and 20 Grenades; counting 20s is wrong. The only rule is CA <= PA (+prime), with CA from the weighted attributes (idx 1 .55, 2 2.08, 4 1.34, 5 1.19, 6 .59, 8 .41, 9 1.5, 15 1.25, 16 1.12, 17 .06, 18 .33, 19 .45, intercept 61.5 on CA=40*stars; R2 0.959, resid sd 5.4, elites +6.5 biased). Plugin v0.8: `ca_guard` 0 off / 1 log only (default) / 2 scale back (<=15%), `ca_tol`=16 CA. Count budget removed.

**17g. Patch logic review (2026-12-21, v0.8)**: fixed (1) ledger hook was re-installed on every core generation (could double-count maps/ratings) -> installed once; (2) ledger accumulators were not reset on slot change -> reset with the slot; (3) arcs drawn during a prime kept a prime-lifted Room after the prime ended -> arc re-anchored when the prime expires; (4) `prime_logg_extra` (default 0) lets primed risers exceed the LogG clamp. Open: Qual progress (events toward the 3-event rule) is not persisted across game restarts; role-fit check not built (only "carry" = rating >= team mean + 0.10); GroupOf treats tiers 0-2 as elite, i.e. qualifiers/opens (tier 1, weight 1.26) count as elite - verify with the "ledger sees tier value" log; Ambition is deterministic from id/Productivity/Loyalty, not persisted or displayed; newgen/staff generation untouched; PA for veterans = database potential (+0.25* cap).

## 18. Newgen seasons, staff intake, prime windows (2026-12-21)
**Found**: the base game already turns retirees into staff (`RetirementRoll.RollStaffOutcome` -> Coach/Analyst, `SpawnStaffFromPlan`, id prefix). 433 of 437 new 2027 staff carry a 2026 player's nick; 96% are free agents with weak attributes (mean 4.7-5.2) and nothing ever removes them: employed staff stay at ~3,700 (531 teams x ~7) while free-agent staff grow 2,067 -> 3,363 (7,044 total in 2029). The game owes births per retirement (`TakeBirthsOwed`, capped by `PlayerGeneration.MaxBirthsPerDay`); the mod replaced it by a daily Poisson(1.096) = ~400/yr.
**Built (plugin v0.8, all off by default, `gen_on`, `staff_gate`)**: season intakes (`gen_seasons`=4, `gen_per_year`=550, +-10% per season, `MaxBirthsPerDay` raised to `gen_max_day`) replace the daily trickle; staff gate lets a retiree become staff only with aptitude (mean of Tactic/Leader/Teamwork between `staff_ap_lo`..`staff_ap_hi` -> probability 0..1) and at most `staff_conv_max`=250 a year. Not yet done: removal of the ~3,300 existing free-agent staff (no removal API found in `DataStaffs`), attributes of ex-pro staff derived from their playing attributes, newgen nation weights / tier-5 ladder.
**Primes**: groups elite = tiers 0+1 (10,480 events/5y), t3 = tier 2 (1,110 events, ~2 events a year -> needs 2 events in 24 months, thr 1.25), t4 = tiers 3+4 (147k events). Window = season (Aug-Jul). Simulation (`analysis/prime_sim2.py`, K1ck export, thr 1.23/1.30/1.36): calendar year 23-30 elite primes/yr; season 21-28; 3 consecutive events 7-10 (strict, 40 players in 5 y). Low group: thr 1.36 -> ~45/yr, 1.40 -> ~16/yr, 1.44 -> ~1/yr; chosen 1.40.
Ambition dropped (AmbitionShare default 0): speed term = Determination only.

## 19. Role-adjusted primes, ex-pro staff, newgen/ladder design (2026-12-21)
**Role adjustment (built)**: elite-event rating by role (K1ck): Rifler 1.086 sd .121, AWPer 1.131/.140, Lurker 1.124/.124, IGL 1.024/.119, Support 1.026/.112. The ledger now rescales each rating to the global scale inside the player's role (z-score; keys `role_mean_*`, `role_sd_*`); qualifying shares then equal event shares (IGL 20/20%, Support 5/5%; raw: IGL 7% of qualifiers vs 20% of events, Support 1% vs 5%, AWPer 31 vs 19). Note: Lurkers rate HIGH here (not low), so they need more, not less. No entry flag in the game, entry players fall in "rifler".
**Staff**: ex-pro staff attributes are unrelated to the playing attributes (corr with player Tactic 0.03-0.11, with stars 0.26): mean 4.5-4.9 vs 10-16 for employed staff; retirees are young (mean age 25.9, 1.7 stars) because the pool pruning takes free agents. Planned formula: staff attribute level ~ 3 + 3.2*(peak stars-1) + 0.25*(apt-8), apt = mean(Tactic, Leader, Teamwork), clamp 1..19. Needs the staff handle after `SpawnStaffFromPlan` (or a prefix on `StaffGeneration.GenerateStaff` rating arg): not built, uncertain API. Pruning ~3,300 free-agent staff: no remove API found in the interop metadata; a one-off probe (`Gen.Probe`, log line "growthv2: probe DataStaffs ...") lists the container's base types and remove/delete/clear methods on the next game start.
**Newgens**: only 19% of newgens start as free agents vs 74% of the whole pool being teamless; 6.7% (81 of 1,206 in 2027-29) have potential >= 3.5*; nation mix of newgens already follows talent (Russia 12.8%, Brazil 11.4%, Denmark 6.8%, close to the top-200 mix). Design: intakes in 4 FACEIT-like seasons (built, `gen_on`), orgless prospects, and the tier-5 ladder as synthetic playing time for orgless players (built, `ladder_maps` > 0, scaled by determination) so free agents keep developing; promotions to org rosters stay with the game's own signing. Not done: placing newgens preferentially in the free pool, ladder results visible in game, nation weights from academy output.

## 20. Staff pruning, ex-pro exceptions, newgen balance (design, 2026-12-21)
**Facts**: staff 27% ex-players but only 4% of employed staff; of 133 top staff (analysis or tactic >= 17) only 2 are ex-players: the generated staff fill the jobs, the ex-pros sit in the free pool at 4-5 attributes and are never hired. Siddee ('sidde', FURIA, Tactic 18) comes from the base database, not from the retirement conversion. Players leave very early: yearly leave rate 2% at 21, 23% at 24, 52% at 26, 64% at 30, 80% at 33 (free agents mostly), so the pool is age-driven.
**Pool projection** (`analysis/pool_proj.py`, 2026 age structure, observed leave rates, newgens at 18): steady state = births x ~8.5 years. 420/yr -> 3,570; 550 -> 4,675; 650 -> 5,525; 800 -> 6,800 (start 5,725). 550 settles at ~4,700 after 10 years; ~700 a year would hold the 2026 size. Careers ending at ~27 for free agents is the real driver: raising the leave age for decent players is cheaper than more births.
**Ex-pro coach talent** (not tied to playing success, like FM staff): hidden CoachTalent T = 0.45*aptitude + 0.15*career + 0.40*U, aptitude = mean(Tactic, Leader, Teamwork)/20, career = peak stars/5, U ~ Beta(1.2, 3) (long tail); plus a 'late bloomer' draw: 6% of converts get T >= 0.85 whatever their playing level (the Siddee case: unremarkable player, top-tier coach). Level = 2 + 17*T^1.3. Target: ~3-4% of converts end elite (>= 17), same as employed staff (133 / 3,700), i.e. ~8-10 elite coaches a year from 250 conversions, at least a third of them late bloomers. The gate (`staff_ap_lo/hi`, `staff_conv_max`) therefore keeps a floor: aptitude only scales the odds, a late bloomer ignores it.
**Pruning rules** (needs a remove API, probe pending): a free-agent staff member is removable when unemployed >= 2 years AND level < 25th percentile of employed staff. Protected: anyone with level >= 15, late bloomers, anyone hired in the last 3 years, staff whose former-player id is still an active player. Rate limit so free-agent staff converge to ~35% of employed (~1,300) from 3,363: about 700 a year for 3 years, then only the surplus of conversions. Fallback without a remove API: stop the inflow (gate, built) and let AI teams hire the improved ex-pros.
**Newgen handling**: 550/yr in 4 FACEIT-like intakes (built); entrants start orgless (ladder phase, `ladder_maps`) for 3-6 months, then the game's own signing/academy picks them up; age 15-19, mode 17; potential from the game's roll, elite supply left as is (about 2 a year >= 4.5*, 6.7% >= 3.5*); nation weights = 0.6 population share + 0.4 recent top-200 talent share with a 0.5% floor for small nations. Open decisions: births 550 vs ~700, and whether free agents should leave later (leave-rate curve).

**Growth test v0.7, slot 61473, year 2 (2028-01-01)**: bands 2027->2028 .093 .078 .019 -.046 -.022 -.216 (unpatched .128/.093 .070/.092 .013/.056 -.086/-.091 -.129/-.138 -.221/-.169); top50 4.35 (4.32/4.31), >=4.5*: 12 (15/13; mixture run had 34), >=4*: 56 (40/49), >=3.5*: 187 (151/155), Leader>=18: 6, >=19: 4 (5/2, 4/2), >1* jumps 6 (9/14), biggest riser 2.63->4.84 (TameFear). Elite inflation fixed; mid tier 3.5-4* about +20% and the 24-27 band almost flat (-0.02 vs -0.13): lower s_4 (0.60) to ~0.35 and s_3 (0.55) to ~0.45.

## 21. PA review, apex players, ageing cliff (2026-12-21)
**Jorko (G2, AWPer, 17.1 y, 3.52*, pot 3.93 in the patched run / 4.24 unpatched)**: 3.52 -> 4.71 -> 5.00 in two years with nine 20s; the unpatched run took the same first jump (4.54) and then stalled. The mod already draws a variable PA around the database potential (same start world, three runs: sd 0.50* at <=17, 0.36 at 17-19, 0.21 at 19-21, 0.07 at 21-24, 0 after 24; max +1.6*: Gaya 3.88/4.38/4.88, M4k 3.63/4.30/4.75, m0NESY 4.77/4.98/4.98), so jackpot draws reach 5*. Starting DB potential >= 4.9: donk 5.00, ZywOo 4.98, m0NESY 4.98 (draw), awayy 4.96 (16 y, 1.85*), apEX 4.91 (33 y).
**Built (v0.8)**: `growthv2-apex.txt` (donk, ZywOo) = the only players allowed a potential near 5*; everyone else: PA compressed above 4.3* (slope 0.5) and capped at 4.7*, never below the current rating (`pa_comp_from`, `pa_comp_slope`, `pa_ceiling`). m0NESY 4.98 -> 4.64, Gaya 4.88 -> 4.59, M4k 4.75 -> 4.52, awayy 4.96 -> 4.63. The variable draw stays; only the jackpot tail goes.
**Ageing cliff (Aleskib, NAVI IGL, 28.8 y)**: Reaction 10 -> 8.3 -> 4.8, Eyesight 10 -> 8.2 -> 4.6, Clutch 10 -> 8.0 -> 3.9 in two years (unpatched: Reaction 2.7 at 32.8) while his stars stay 4.4-4.5 because the IGL role stars read Leader/Tactic. Mean yearly change over all players (unpatched runs): Reaction/Eyesight/Clutch/Rifle -0.75 at 24-27, -0.9 to -1.0 at 27-29, -1.4 to -1.6 at 29-31, -1.8 at 31-33; 15% of players 29+ lose >= 3 points of Reaction in one year (worst -6). Mechanism in the mod: weekly decline of a random subset of attributes (Decline = 0.8 x (1 + maps/25 up to 2) x declineMult), each capped at 0.0479 a week (2.5 a year), the aim group also lowered together through the arc (GrowthPath.Lower) and, from 31, an extra min(2, (age-31) x 0.6) a year on attributes 0-9 and 15-19. Mental attributes barely move until 31 (Leader/Tactic/Teamwork -0.04 to -0.55) then Leader -0.6 at 31-33, -1.6 at 33+.
**Set (v0.8, untested live)**: `dec_mult_mid` 0.8 -> 0.5, `dec_mult_old` 1.3 -> 0.95, `attr_dec_rate` cap 0.0479 -> 0.03 a week (1.6 a year). Target yearly aim-attribute change: -0.3 at 24-27, -0.5 at 27-29, -0.8 at 29-31, -1.1 at 31-33. The extra (age-31) x 0.6 term is not wired yet.
**Leadership**: Leader moves with star growth for young IGLs (about 2.6 x dStars), is flat 24-31 and falls only after 31; it is not the problem, the star inflation was. Supply still thins without mentoring (projection: >= 18 players 7 -> 1 in six years).

## 22. HLTV-calibrated PA, stalls, move redraw, Leader mentoring (2026-12-21)
**HLTV 2025 top 20** (hltv.org/news/43492): 1 ZywOo, 2 donk, 3 ropz, 4 m0NESY, 5 sh1ro, 6 molodoy, 7 flameZ, 8 frozen, 9 KSCERATO, 10 Spinx, 11 Twistzz, 12 mezii, 13 Senzu, 14 XANTARES, 15 YEKINDAR, 16 xertioN, 17 torzsi, 18 NiKo, 19 iM, 20 b1t. Database ability rank (start world): ropz #3 -> 9th, molodoy #6 -> 14th, flameZ #7 -> 10th, frozen #8 -> 20th, Twistzz #11 -> 48th, YEKINDAR #15 -> 40th, iM #19 -> 31st; magixx (not top 20) is 7th, apEX (33 y, IGL) 3rd. Only potential is fixable here (current ability is the database). `growthv2-apex.txt` now fixes potential in stars: donk 5.00, ZywOo 4.98, m0NESY 4.95, kyousuke 4.92, molodoy 4.65, flameZ 4.65, Senzu 4.65, frozen 4.50; all others keep the compression (above 4.3 slope 0.5, ceiling 4.7).
**Stalls**: high-PA prospects (<= 19 y, pot >= 3.8, n=47) close only 23% of their gap in 3 years unpatched (53% close < 25%) and 28-45% in 2 years patched; unpatched they close ~0 in low/mid orgs (-0.04/-0.08) vs 0.39 at top-30 orgs, in the patched run that org effect is gone (0.59/0.72 vs 0.33, n small): the V2 arcs flattened it. Gaya (16 y, pot 4.88/4.38/3.88) ends at 2.0-2.5 stars after 2-4 years in all three runs (play class 1-2, academy rosters), and his potential decays 4.88 -> 3.66 through the club term, M4k and BEASTT behave the same. Built: stall draw (`stall_max` 0.5, age <= 23, room >= 0.3 stars, environment q below the world centre by `stall_t`): steady arc, LogG -0.35, and a prospect who changes organisation gets a fresh arc (`redraw_move`, age <= 24), so a stall can end and a good move can start a rise.
**Leader and staff**: regression of yearly dLeader on the team's best coach Tactic / analyst Analysis / Insight (K1ck, 2,422 player-years <= 31): coefficients ~ 0 (IGLs +0.001 / +0.024 per point, R2 driven by dStars), so top teams with 16-20 staff breed no leaders. Projection (lead_proj3.py, unpatched growth, 40 runs, leaders >= 15/18/19 at year 0 -> 10): no mentoring 36/7/4 -> 1/0/0; mentoring of up to +1.0 Leader a year at the best staff -> 12/1/0; +2.0 -> 32/9/4 (stable); +3.0 -> 69/19/11 (too many). Built: `lead_ment`=2.5 x S (S = 0.5 x clamp((coach Tactic-8)/12) + 0.5 x clamp((analyst Analysis-12)/8)), x clamp((LeadCap-Leader)/4), IGL full / others half, age <= 30, never above LeadCap. Average S ~0.33 (staff mean Tactic 10, Analysis 15.9), top teams ~0.9.
Unverified live: staff lookup (`DataStaffs.GetByRoleAndTeam`, role names containing "Coach"/"Analyst", `GetAttributeLevel`): the log prints "mentoring staff of <team> ... S" for the first teams.

**v0.8 install (2026-12-21)**: transpiler wiring verified with txcheck (every key matches the expected number of sites; new key `old_extra_slope` = the (age-31) x 0.6 yearly loss, set to 0.4); PA compression now only applies when the player behind the call is identified; `staff_late` = 6% of retirees bypass the aptitude gate and quota (late-bloomer coaches; their attributes are not boosted yet, no staff handle); installed with `gen_on=1`, `staff_gate=1`, `ladder_maps=0`, primes off, AmbitionShare 0, retune s_3=0.45 / s_4=0.35. v0.7 backed up in `backup-v07-installed/`.

## 24. v0.9 / v0.9.1: primes balance, newgen quota, natural fitness (2026-12-22)

* **Primes**: no new prime within two years of the last one, at most one elite (tier 0/1) prime per career, smaller elite bonus near the top, larger tier 2 and tier 3/4 bonuses (their purpose is upsets and breakthrough moves).
* **Leaders**: mentoring for non-IGLs reduced after the v0.8 run produced too many Leader >= 18 players.
* **Newgens**: a small quota of high potentials, so the supply of top players does not dry up as veterans retire.
* **Natural fitness (hidden, 1-20)**: sets the age at which aim and physical decline starts (24-29) and how fast it goes; hinted at in the scouting report.
* **Bug in v0.9**: the decline guard reverted every daily attribute drop and kept every rise, so attributes ratcheted upwards. Two years in: mean stars 2.46 against 2.11-2.15 in the v0.8 and unpatched careers, and 98 players at 4+ stars against 40-49. Caught at the first checkpoint and the run was stopped.
* **v0.9.1**: held-back points are repaid from later gains (capped at 2 per attribute), with a start-up self-check. A new 5-year run is in progress; no results yet.
