# Simple Role Card v0

**Status:** Design direction set by Joe on December 23, 2026 (see [Decisions](#decisions)). No service code, contract or output changes. Revised the same day after the [2024 and 2025 checks](simple-role-card-v0-results.md).
**Prepared:** 2026-12-23, following the [December 11 simplification record](https://github.com/Prometheus-Frameworks/TIBER-Ops/blob/main/docs/architecture/model-simplification-public-sources-v0.md).

**The proposal:** replace the 0–100 role score with a one-page card per player-week. It uses six public nflverse fields and answers four questions: how much did he play, how much of the passing game and running game went to him, what happened near the goal line, and is any of that different from his recent games? It covers WR, TE and RB. It gives no score, ranking, projection or start/sit verdict.

Fantasy Points Data never enters this model, in any form ([AGENTS.md](../../AGENTS.md)). That includes tuning thresholds and using it as an answer key in testing.

## 1. What the current model does

The repo holds two separate things:

- **The scorer** (`src/scoring/`) takes 14 player numbers and 9 team numbers for a WR or TE. It returns an archetype (`WR1`, `SLOT`…), four scores, a weighted composite and a verdict. This proposal would replace it.
- **`WeeklyRoleStateV1`** records observed carries, targets, receptions and pass attempts, with strict evidence rules. It has no snaps, and scoring-area work is reserved for later. This proposal follows its approach and leaves it alone.

What the scorer gets from each input, with its direct weight in the composite:

| Input | Weight | What it adds | In nflverse? |
| --- | ---: | --- | --- |
| Route participation | 14.3% | Is he on the field to be thrown to? | Not during the season (section 2) |
| Target share | 12% | How often is he the one thrown to? | Yes |
| First-read share | 8% | Is the play designed for him? | Not in the core files (section 2) |
| Air-yard share, red-zone target share | 4% each | Downfield and scoring-area work | Yes |
| Personnel versatility | 5% | Can he line up in several spots? | No, and the repo defines no formula |
| Competition, injury risk, vacated targets available | 13% together | Is the role secure, and can it grow? | No, and the repo defines no formula |
| Slot rate, inline rate, depth of target | Archetype only | What kind of receiver is he? | Depth only |
| Wide rate, explosive target rate | 0% | Collected, never used in a score | Partly |
| Nine team inputs (pass rates, pace, QB and play-caller stability, target competition, room certainty, vacated share) | 39.8% together | Is the offense a good place to be? | Some; the stability and certainty indexes are judgments |

The archetype then adds between −4 and +20 to the role-value score, worth up to 8 composite points.

Three things follow:

- **The composite is hard to check.** About 40% of it describes the team, not the player. Inputs are also averaged as raw percentages, so in the README example a 93% route rate adds about 13 points and an elite 31% target share adds under 4.
- **Several inputs can't be checked against tape,** because nothing here says how to calculate them.
- **It isn't scoring real players on `main`.** The committed scorer outputs are fictional demo players.

## 2. The smallest useful set of fields

| nflverse field | File | What we show | Why it earns its place |
| --- | --- | --- | --- |
| `offense_players` | Participation (past seasons only; see Sourcing) | Snaps and snap share | The base of any role. It also separates "played and wasn't used" from "didn't play". |
| `targets` | Weekly player stats | Targets and share of team targets | The most direct record of passing-game work. |
| `carries` | Weekly player stats | Carries and share of team carries | The same for the run game. Without it, the card can't describe a running back. |
| `receiving_air_yards` | Weekly player stats | Average target depth | Separates a screen role from a downfield role on the same number of targets. |
| `yardline_100`, with the receiver or rusher ID | Play-by-play | Red-zone targets and carries, as counts | Work near the goal line is worth more, and coaches often use different players there. |
| `qb_dropback` | Play-by-play | Team dropbacks | Shows whether a player's volume moved because he was used differently or because the team threw more. |

Player, team, game and position IDs, plus the play filters below, are plumbing and don't appear on the card.

**One counting rule for player and team.** A share is only fair if both halves are counted the same way:

- **Targets and carries** use nflverse's official weekly totals. The team total is the sum of every player's official total in that game, quarterbacks and fake-punt runners included.
- **Snaps, dropbacks and red-zone work** use play-by-play, with one filter for player and team. Two-point tries are left out.
- **Penalty plays** count if the play stood. nflverse labels some of these `no_play`, such as a fake punt followed by a late hit. A play is dropped only if it has that label *and* its description says "No Play". With this rule, play-by-play matches official targets and carries for every player and team from 2021 to 2025.
- **If the two sources disagree** for a game, its red-zone counts are shown as unknown.

**Routes are not in the weekly set.** nflverse has no player route counts. Its participation file lists who was on the field for each play, but it is [published only after the postseason](https://nflreadr.nflverse.com/articles/nflverse_data_schedule.html), and being on the field isn't proof of running a route. The card therefore shows snap share, labeled as snap share. In 2021–2023, snap share landed within 10 points of the player's share of team dropbacks on the field in about 81% of WR games, 79% of RB games and 70% of TE games. It ran about 3 points low for WRs and 3 high for TEs.

**Also left out:**

- *First read.* FTN's public charting, also on nflverse, marks which read was thrown and updates in season. (FTN is not Fantasy Points.) It would be the first field to consider adding, but it is one charter's judgment and carries its own license terms.
- *Inside-5 carries.* Teams average 1.3 a game, too few to describe a role.
- *Receptions, yards and touchdowns.* These are results, not opportunity.
- *Team quality.* TIBER-Teamstate owns that.

**Sourcing.** TIBER-Data would supply these fields with source and retrieval date; this repo would not download them. Terms as read on December 23, 2026 (a reading of published pages, not legal advice):

| Source | What the published terms say | Use here |
| --- | --- | --- |
| Participation, 2023 on (FTN Data via nflverse) | [CC-BY-SA 4.0](https://nflreadr.nflverse.com/reference/load_participation.html), with credit | **Yes.** Snaps are counted from it. Anything shared from it keeps the credit and license. |
| Play-by-play and weekly stats (nflverse) | The [nflverse-data](https://github.com/nflverse/nflverse-data) repo is CC-BY 4.0. nflverse also says NFL data belongs to its owners. | **Yes,** with credit. |
| Snap counts (Pro Football Reference via nflverse) | [Sports Reference's terms](https://www.sports-reference.com/termsofuse.html) welcome reuse with credit but bar using its content to prompt, train or instruct AI. nflverse cites no permission. | **Not cleared, so not used** in cards. |

**This blocks weekly, in-season cards.** The participation file comes out only after the season. An in-season card needs permission for the snap-count file or another licensed source.

## 3. What a person sees

This is a real player-week, calculated from the 2023 files:

> **Trey McBride, TE, Arizona, 2023 Week 8**
>
> **McBride played full-time and was the main target.**
>
> | | This game | Previous 4 games |
> | --- | --- | --- |
> | Snaps | 59 of 71 (83%) | 43% average |
> | Targets | 14 of 36 (39%) | 15 of 142 (11%) |
> | Average target depth | 8.4 yards | 6.7 yards |
> | Carries | 0 of 32 | 0 |
> | Red-zone targets | 3 of 7 | 1 of 14 |
>
> **Change:** snaps +40 points, *first game at this level*. Target share +28 points.
> **Team context:** 41 dropbacks.
> **Tight end:** snap share is a weak guide to passing-down use. In 2024 and 2025 it was more than 10 points off his share of pass plays in about one game in three, and it usually ran high.
> **Can't tell from this data:** routes run, where he lined up, or why his role grew.
> This describes games already played. It is not a forecast.
> **Check on tape:** Is he staying in on passing downs? Are the targets designed for him, or checkdowns?

**How to read it.** Start with the sentence, check it against the counts, then watch the tape for what the card says it can't see. In this case the reason was outside the data: Zach Ertz had gone on injured reserve. A person supplies that. Over the next three games McBride averaged 82% of snaps and 26% of targets, so the playing time lasted and the target spike partly did.

**Where the words come from.** Each word maps to one number. These are starting cutoffs:

| Word | Rule |
| --- | --- |
| Full-time / regular / part-time / spot | Snap share 80%+ / 60–79% / 35–59% / under 35% |
| Main / regular / secondary / minor target | Target share 25%+ / 15–24% / 8–14% / under 8% |
| Lead / shared / minor runner | Carry share 50%+ / 25–49% / under 25% |
| Snap change (WR, TE, RB) and carry change (RB only) | Share moves 15+ points from the four games before the change began |
| "First game at this level" / "held two games" / "held more than two games" | How many games in a row, ending with this one, are past the cutoff in the same direction |

**The comparison doesn't move.** While a change holds, every game is compared with the same four games from before it began, with that team. Otherwise the first big game would raise the average the second is judged against. The tests covered first and second games only; "held more than two games" carries the same rule forward.

**Target share gets no change label, at any position.** The card shows the share, the previous four games and the size of the change, and leaves it there. The label [failed for WRs in 2025](simple-role-card-v0-results.md) and had too few TE and RB cases to judge.

**The words describe, they don't predict.** "Held two games" means two games were played at that level, not that a third will follow. The card says so. Every TE card also carries the snap-share warning shown above.

**Missing data stays unknown.** It is never filled with zero or an average.

- No snap record for a week means no card, and that week is not counted as zero.
- If any play in a game has no on-field list, that game's snap counts are unknown for the whole team. The week stays as unknown, not skipped, for players whose nearest confirmed games before and after were both with that team. Joining or leaving a team never adds a game. The same goes for a player with an official target or carry who is on no list.
- Played, but no stats row: targets and carries are zero only if play-by-play confirms it. Otherwise they are unknown.
- If any input to a share, team total or four-game comparison is unknown, the result is unknown.
- Fewer than four earlier games with the team means no comparison.

Red-zone work is always shown as counts, because teams throw only about four red-zone passes a game.

## 4. What we lose

- **Routes.** A blocking tight end and a receiving tight end can have the same snap share. This is the biggest loss, and it hits TEs hardest.
- **Alignment.** No slot, wide or inline, so the `SLOT` and `HYBRID` labels go.
- **First-read share.** We see that he was targeted, not that the play was for him.
- **Outlook.** No vacated targets, competition, injury risk or role-stability score. The card describes what happened and doesn't say what comes next.
- **Team environment.** Only dropbacks remain. Readers go to Teamstate for the rest.
- **One sortable number.** Anything that expects a composite, verdict or confidence score can't use this card as a drop-in replacement.
- **Reasons.** An early injury exit looks the same as a benching. The current model can't tell them apart either.

Much of this is a loss on paper: the scorer has slots for these inputs, but no public weekly source fills them. **What we gain** is running backs, real players, and numbers anyone can recount.

## 5. How to test it

**Seasons.** 2021–2023 regular seasons are for development and produced every result in this doc, from nflverse files downloaded December 23, 2026. 2024 and 2025 were held back as the test, with the rules frozen first. **Those checks have now run:** see the [results](simple-role-card-v0-results.md). The table below is the plan as it was set.

| Test | Question | Proposed pass mark |
| --- | --- | --- |
| **1. Counts** | Do targets and carries match our own recount from play-by-play? (nflverse builds its stats from the same plays, so this catches our mistakes, not theirs.) | 99.9% of player-games match, and every mismatch is explained |
| **2. Snap share** | Is it a fair stand-in for being on the field for passes? | Within 10 points in 75% of WR and RB games and 65% of TE games, each season |
| **3. Usefulness** | Do the four-game shares describe the next game better than the last game alone? | Lower average error, both seasons: snap and target share at each position, carry share for RBs |
| **4. Change wording** | Do two-game changes last more often than one-game changes? | At least 15 points more often, both seasons |
| **5. Tape** | Does the card match what a person sees? | See below |

Development results: test 1 matched every target row and all but 4 of about 6,800 carry rows. Tests 2 to 4 would pass, though test 4 has only been checked in full for snaps, WR targets and RB carries. In that last group, WR targets lasted 49% against 27%.

**Tests 1 to 4 decide whether to build it.** They need no tape, and their pass marks are frozen first.

**Test 5 is an ongoing check.** Joe will watch as many games as he can, but after seeing the cards. That makes it weaker evidence than a blind check: someone who has read the card tends to see what it says. Three steps help:

- **Look for misses.** For each game, note what the card got wrong or left out, not whether it seems right.
- **Plant a few errors.** Each batch includes some cards with one wrong role word. Joe knows they are there, but not which ones, until his notes are done. If he doesn't catch them, his agreement with the other cards tells us little. Planted cards stay out of any published output.
- **Report the count.** Say how many games were watched and how many misses and planted errors were found. A handful of games can't support a pass rate.

Until enough games are checked, the card should say that its wording has not been confirmed against tape. The notes are Joe's own, with no Fantasy Points charting.

**Each field has to keep its place.** In a 2023 check, adding air yards and red-zone share did not improve estimates of next-game target share over recent target and snap share. They are here to describe the role, not predict it. If tape notes show one of them never helps explain a player, cut it.

**What we can't test:** a fair head-to-head with the current scorer. Several of its inputs have no public source or no definition, and filling them with guesses would prove nothing.

**If it fails:** on test 2, the card must warn that snap share is a weak guide to passing-down use at that position. On tests 1, 3 or 4, fix or drop the part that failed before building. If test 5 keeps finding the same kind of miss, change the wording or remove that part of the card.

## Decisions

Joe decided these on December 23, 2026:

1. **No overall score.** The card replaces the composite.
2. **Running backs are included from the start,** alongside WR and TE. This overlaps [#23](https://github.com/Prometheus-Frameworks/Role-and-opportunity-model/issues/23), which stays inactive until Joe activates it.
3. **Tape checks happen as Joe has time, after he has seen the cards.** Test 5 is written around that.

After seeing the 2024 and 2025 results, he added:

4. **No held-change label for target share,** at any position. Raw shares and changes stay.
5. **Snap and RB carry wording is descriptive,** not predictive.
6. **Cards are for film review only.** No new data intake, production use or replacement of the current scorer is approved.

`scripts/build_role_card.py` builds a card from local files under these rules, and `tests/test_role_card.py` checks them.
