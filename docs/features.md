# Features

"Run" means it was active in the 2026-2031 test career. "Built" means it compiles and was reviewed, but has not run in game. Settings are in `growthv2-theta.txt`.

## Player development (run)
- Career arcs redrawn so that playing time, coaching, competition and determination matter; constants in the mod's growth code are rewritten.
- Potential per player in stars, with a ceiling and compression at the top; curated values for a few stars.
- Room to grow for young players, and a rising arc for high-potential newgens.
- **Primes:** a player who dominates three events in a season, against his own role, gets a temporary lift. Saved across restarts.
- **Natural fitness** shapes how early or late a career declines.
- **Newgens:** season intakes with a set yearly volume; club placement keeps pace with fast forwarding.

## Staff (run)
- Only retirees with the aptitude become coaches or analysts, with a yearly quota.
- Unused free staff are pruned.
- Coaches and analysts help young players grow leadership.

## Fixes (run)
| Fix | What was wrong |
|---|---|
| Loan return | The parent contract's clock stopped during a loan and the player kept the loan wage |
| Mood order | Two mood states were numbered the wrong way round, so a good event could make things worse |
| Step-down refusal (mod) | Players refused a small step down and accepted a larger one |
| AI memory (mod) | AI club counters were lost on every load |
| Stuck playoffs | A third plugin (WSM Framework) claimed 16-team events and held their playoffs for 45 days |
| Memory | Old tournament seasons are unloaded; 0.86 million empty tables per season share one instance |

## New in 0.9.10 (built)
- **Fast forward covers 28 days** by chaining the game's 7-day runs, waiting for the mod's AI between them; higher frame cap meanwhile.
- **Academies cannot loan players out**, yours included. They can still loan in.
- **Graduation** (AI clubs): at 4 stars or past age 22 a player gets a first-team place, or after 60 days asks to leave and is listed.
- **Academy transfer requests** for prospects far above their academy or their parent club's starter in the same role.
- **Stand-ins instead of loans:** an AI club refused an academy loan can take a free agent for two months.
- **Lower-tier primes** are worth half for players with potential of 4.5 stars or more.
- **Names:** per-country first names, surnames and nicknames, handles derived from the player's own name, and an editable list.
- **Fewer events** (a mod setting, not plugin code): tier 3 to 130 and tier 4 to 115 a season.

## Not solved
- Memory use of a late career (see [results.md](results.md)).
- Veterans lose tactic and teamwork with age, less than without the plugin. Kept by choice.
- Retiring in-game leaders are no more likely to become coaches than others.
- Rival bidding for players was dropped: the game's market does not support it from a plugin.
