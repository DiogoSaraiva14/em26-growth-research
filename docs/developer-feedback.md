# Feedback for the developer of Esports Manager 2026

From a long-time management game player who would like this game to succeed. It has a good idea and an audience that has waited for an alternative. These notes come from one installed copy, several long simulations and reading how the game behaves. No code is reproduced.

**Confidence:** *traced* means the logic was followed from start to finish; *likely* means it looks wrong but was not proven in play; *measured* comes from a run or a save.

## Faults
| Priority | What happens | Confidence |
|---|---|---|
| High | Loading a career extends expiring contracts for free | traced |
| High | Two mood states are in the wrong order, so a psychologist session can make a player worse | traced |
| Medium | A loan stops the parent contract's clock, and the player returns on the loan wage | traced |
| Medium | AI club money above 12 million is removed each month (may be intended) | traced |
| Medium | Finishing a tournament can stop half way | likely |
| Medium | Events not finished by 31 December are dropped | likely |
| Low | A roster buyout checks wages one player at a time | traced, intent unclear |
| Low | Morale can hold form back but never boost it | likely |
| Medium | Player mood appears to change only for the user's club: every active AI player stayed Happy in each simulated career checked | measured; cause likely |
| Low | Sponsors ignore a team's popularity | traced, intent unclear |
| Low | Reloading clears form slumps | traced |
| Low | The win-rate statistic averages maps without weighting by games played (1-0 and 10-20 shows 67%, not 35%) | traced |

## Performance
| What | Confidence |
|---|---|
| Match statistics take 14 to 18 times their file size in memory: every player-per-map record is a nest of small dictionaries. Plain arrays would cut most of it | traced; size estimated |
| Each player and team keeps two identical match-history lists that are never trimmed; they were most of the save's growth (98 MB of 155 MB) | measured |
| Every autosave rewrites everything | traced |
| Retired players are never removed | traced |
| A stack trace is written for every contract signing, AI ones included | traced |

## Design requests
1. A development model where playing time, coaching and competition visibly matter. In the game with the mod, we found skill peaking around 19-20 whatever the club or staff. We did not separate how much of that is the base game.
2. A larger name pool: newgens soon repeat nicknames with numbers.
3. A transfer market where clubs can compete for a player.
4. Hiding players and staff who are not interested in joining, as other management games do.
5. A compact way to store history, so long careers stay playable on ordinary machines.
