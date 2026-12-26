# Features

"Run" means it was active in at least one unattended test career. "Untested" means it compiles but has no results from the game yet. None of this replaces hands-on play testing. Settings are in `growthv2-theta.txt`.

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

## Added in 0.9.10

| Feature | State |
|---|---|
| **Academies cannot loan players out**, yours included. They can still loan in | Run |
| **Academy transfer requests** for prospects far above their academy or their parent club's starter in the same role | Run |
| **Graduation** (AI clubs): at 4 stars or past age 22 a player gets a first-team place, or after 60 days asks to leave and is listed | Run; rarely triggers, the mod usually promotes first |
| **Stand-ins instead of loans:** an AI club refused an academy loan can take a free agent for two months | Run; no stand-in seen in the runs checked |
| **Fast forward covers 28 days** by chaining the game's 7-day runs; higher frame cap meanwhile | Loaded in the runs; not play-tested by hand |
| **Names:** per-country first names, surnames and nicknames, handles derived from the player's own name, editable list | Run |
| **Lower-tier primes** are worth half for players with potential of 4.5 stars or more | Run; effect not measured on its own |
| **Fewer events** (a mod setting, not plugin code): tier 3 to 130 and tier 4 to 115 a season | Run; has a cost, see [results.md](results.md) |
| **Interest log:** records the game's willingness value for every bid and move; changes nothing | Run |
| **Monthly AI loans** of benched players to a lower-placed club where they would start | Run with a cap of 6 a month |
| Loan cap removed; unhappy benched players considered first | **Untested** |
| **AI morale:** benched seniors lose mood, starters recover, unhappy players may ask to leave | **Untested** |

The base game appears to move mood only for the user's club: in the earlier runs every active AI player stayed Happy. The morale system is meant to change that.

## Not solved
- Memory use of a late career (see [results.md](results.md)).
- Newgen full names still repeat over long careers.
- No long-run test of the newest code.
- Veterans lose tactic and teamwork with age, less than without the plugin. Kept by choice.
- Retiring in-game leaders are no more likely to become coaches than others.
- Rival bidding for players was dropped: the game's market does not support it from a plugin.
