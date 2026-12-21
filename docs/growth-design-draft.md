# EM26 growth rewrite — draft v1 (from 3 game-years of K1ck data, 45 snapshots, 2.09M player-map rows)

## 1. What the data says about the current game

| Finding | Number |
|---|---|
| Skill peaks at ~19-20, declines from 21 | +1.25 (15-17), +0.78 (17-19), +0.22 (19-21), +0.06 (21-24), -0.21 (24-27), -0.42 (27-30), -0.95 (30-34) per year |
| Same curve for all physical/skill attributes (rifle, clutch, reaction, perception, teamwork, tactic, creativity) | decline starts at 24-27 even for mental stats |
| Hidden stats (morale, conflict, productivity, stress, loyalty) only ever rise with age | +2.3/yr at 15-17, +0.2/yr at 24+; Productivity never falls |
| Club level / tournament tier | no effect on growth (same curve in weakest and strongest quartile) |
| Staff (coach skill/tactic, physio, fitness, psych, analysis) | correlation with growth -0.02..+0.02, all t<1.2 |
| Productivity (determination proxy) | no positive effect (-0.02/pt, slightly negative) |
| Playing time | +0.24 Skill per 100 maps/yr (t=24), 120+ maps ~ +0.7 vs none |
| **Opponent strength relative to own skill** | **+0.43 Skill per point the average opponent is above you (t=40)** — the strongest driver |
| Own skill | -0.35/pt once opponent strength is held fixed (strong ceiling pull) |
| Growth timing | continuous, no seasonality |
| Match engine: what moves results | AWP, Rifle, Grenades, Clutch, Reaction, Creativity drive kills/ADR/entries; Skill alone explains 14% of K/PR, the 20 attributes 26%; Teamwork/Creativity/Leader nudge win rate; Leader is negative on frag stats (role effect) |
| Stability | top-50 average Skill 17.0-17.3, age ~23.5 over 3 years: the economy does not inflate |

Interpretation: growth is currently an age curve + ceiling + a small playing-time bonus + an opponent-strength effect. Staff, determination, facilities and tournament tier do nothing.

## 2. Target ordering (your brief): Playing time > Coaching > Determination

Add Competition (environment) as a gate on top, as FM does with team/competition reputation.

```
dAttr/yr = AgeCurve(age, attr) x Headroom(PA, CA) x Q x S      (growth phase)
         - Decline(age, attr) x (1 - Mitigation)                 (decline phase)

Q = 0.45*PT + 0.30*CO + 0.25*EV          development quality, 0..1
S = 0.75 + 0.5*(0.6*Det + 0.4*Amb)       speed, 0.75..1.25  (changes pace, never the ceiling)
```

* **PT (playing time)** = 1 - exp(-maps_12m / 70), weighted by match importance. 120 maps -> 0.82, 60 -> 0.58, 0 -> 0. Data: gain flattens beyond ~120 maps.
* **CO (coaching)** = staff quality vs the player: avg of coach Skill, coach Tactic (+ physio/fitness for physical attrs, psychologist for hidden stats) / 20, x facility/academy-budget multiplier; effect applies only if coach rating exceeds the player's own attribute (FM rule), scaled by gap. Today this input is zero.
* **EV (environment / competition)** = sigmoid((avgOppSkill - ownSkill + 1.5)/2.5) blended 70/30 with tournament reputation (the `f5` weight in tournament data). The 70% part is data-backed (+0.43/pt); the 30% reputation part is a design choice (data shows tier alone adds nothing once opponent strength is known).
* **Det** = Productivity (existing hidden stat) rescaled 0..1. **Amb** = new hidden stat (see section 4). Both only scale speed S, not the ceiling, as you described.
* **Headroom** = (PA - CA)/PA-range, using the game's existing hidden potential. Newgen potential already spans ~1.75-5 stars; to be verified in `DataPlayer` before wiring.

Why this order is workable: PT has the largest weight and is directly measurable (maps), CO is second and currently inert so any weight is an improvement, Det/Amb only modulate speed (<=25%).

## 3. Age curve and decline (fixes the "peak at 20" problem)

* Growth phase 15 -> 24 for most attributes, fastest 15-19, long tail to 26 for players with headroom left.
* Decline phase: physical/aim attributes (Rifle, AWP, Pistol, Reaction, Perception, Strength, Endurance) start ~28, -0.25/yr, steepening after 31. Mental attributes (Tactic, Teamwork, Creativity, Clutch, Leader) start ~31, -0.1/yr, **Leader never declines before 36** (matches earlier leader-supply work).
* Mitigation of decline = Fitness/physio staff + playing time.
* Hidden stats mature with age as today (that part works) but should depend on Det/Amb.
* Re-calibration constraint: at the average player, the new model must reproduce the current aggregate (top-50 average Skill 17.0-17.3, mean age ~23.5) so the world does not inflate. This is checked offline before touching the game.

## 4. Open design decisions

1. **Ambition**: no such stat exists. Options: (a) new hidden stat stored by the plugin and shown as a personality label ("Driven", "Complacent"); (b) derive from Loyalty/Stress. Recommendation: (a), with labels as the FM-style hint you asked for earlier.
2. **Determination = Productivity**: data shows it is currently inert, so remapping it is safe, but it also drives nothing else I found.
3. **Where to hook**: the iamgri mod replaces the game's growth (the data says training does not reach attributes). Rewrite = Harmony patch on the mod's growth step, or a plugin that applies our delta daily and disables the mod's. Needs a look at `EMSkinCore.dll` growth code (`growthpath`/`growthshadow` driver commands exist).
4. **Competition metric**: opponent skill needs a rolling per-player average maintained by the plugin (cheap; matches are already recorded per map).

## 5. Validation plan (offline, before any game change)

1. Fit PT/EV/CO shapes on `export/player_year_growth2.csv`.
2. Re-simulate the real population 10 years with the new rules (reuse `sim/igl_core.py` pattern).
3. Acceptance: top-50 Skill stable +/-0.5, age curve peaks 24-26, academy players with good staff + playing time grow measurably faster than neutral, low-determination players grow slower but can still reach PA, IGL supply stays in 3-8 exceptional.
4. Then implement and run the overnight runner again as the regression test.

## 6. Other fixes noted along the way

* Newgen nation weighting (Denmark 9% of newgens vs much lower base share; 6% from nations <0.5% of players).
* Staff nationalities (12-16% from tiny nations).
* Retired players stay in the DB with no club; they should feed the coach/analyst/scout pools (staff from the DB grew 1,329 -> 2,330, retirees are probably already used, unconfirmed).
* IGL/Leader: mentor mechanics from earlier work still required, since Leader barely moves at any age today.
