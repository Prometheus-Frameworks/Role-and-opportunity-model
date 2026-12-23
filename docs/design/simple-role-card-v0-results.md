# Simple Role Card v0: results on 2024 and 2025

**Run:** December 23, 2026. **Design:** [simple-role-card-v0.md](simple-role-card-v0.md). **Script:** [`scripts/check_simple_role_card.py`](../../scripts/check_simple_role_card.py).

**Result: three of the four number checks passed in both seasons. The fourth, change wording, passed for snaps and carries but not for targets.** The card is worth building if it drops the "held two games" label for target share.

The rules and script were committed in `d9eb443` before 2024 or 2025 was calculated, and nothing was changed afterwards. The pass marks came from the design doc, which set them after seeing 2021–2023.

## Results

| Test | Pass mark | 2024 | 2025 | Result |
| --- | --- | --- | --- | --- |
| **1. Counts:** targets match our recount | 99.9% | 100% | 100% | **Pass** |
| Carries match our recount | 99.9% | 99.96% | 100% | **Pass** |
| **2. Snap share** within 10 points of share of pass plays on the field: WR | 75% | 81.2% | 77.2% | **Pass** |
| RB | 75% | 78.8% | 78.9% | **Pass** |
| TE | 65% | 67.1% | 66.2% | **Pass, narrowly** |
| **3. Usefulness:** four-game share beats the last game alone | Lower error | All 7 | All 7 | **Pass** |
| **4. Change wording:** snaps (WR, TE, RB) | 15+ points | +29, +30, +29 | +26, +28, +20 | **Pass** |
| Carries (RB) | 15+ points | +30 | +30 | **Pass** |
| Targets (WR) | 15+ points | +31 | **+12** | **Fail** |
| Targets (TE, RB) | 15+ points | Too few | Too few | **Not shown** |

Test 4 compares how often a big change lasted when it repeated the next game with how often it lasted when it didn't. "Too few" means under 30 cases in a group. That minimum isn't in the design doc; it was added in the script before the run.

## What this means for the card

- **Snap and carry changes: keep the wording.** Over both seasons, repeated snap changes lasted 56–61% of the time, against 29–32% for one-game changes. For RB carries it was 58% against 28%.
- **Target changes: show the numbers, drop the label.** For WRs in 2025, repeated changes lasted 37% of the time (16 of 43) and one-game changes 25%. With 43 cases the true gap could be well above or below 15 points, so this doesn't prove the label is useless, but it did not earn its place. TE and RB repeats are too rare to judge.
- **Tight ends need a visible warning.** Snap share was more than 10 points off for about one TE game in three. It usually ran high, by about 3 points on average. The card should say so on every TE.
- **Four-game shares are better, not precise.** They cut the average next-game error by 3–9% for snaps, 14–20% for targets and 10–13% for RB carries. A next-game snap share still missed by about 11 to 14 points on average.

## Two gaps in the design doc

1. **"Held two games" needs a fixed starting point.** The test compares both games with the four games *before the change began*. Read literally, the design doc would let the first changed game into the second game's average. The card should use the test's version.
2. **Penalty plays need a rule.** The one mismatch was a Houston fake punt in 2024 Week 15. The run counted, but a penalty made nflverse label the play `no_play`, which our recount skips. The four development mismatches are also runs from punt formation with a penalty. Three fell in 2022, enough to put that season's carries at 99.87%, just under the mark. The card should use nflverse's official weekly totals for targets and carries. Red-zone counts come from play-by-play, so they can miss an occasional play like this.

## What this doesn't show

These checks show that the numbers are right and that most of the wording holds up. They don't show that the card matches tape or helps anyone read a role. That still depends on Joe's tape checks. Test 4 also leaves out players without enough games before and after a change, which includes many who got hurt or lost their job.

## Proposed next step

If Joe agrees, update the design doc with the target-label change, the TE warning and the two fixes above. Then build a small batch of cards for him to check against tape. Neither is started here.

## Follow-up, December 23, 2026

Added after the run. Everything above, and the output below, is as first reported.

- **Joe's decision:** the target-share label is dropped at every position. The failure and the small samples stand as recorded; nothing was retested to rescue them.
- **Penalty rule fixed.** The revised rule matches official player and team targets and carries exactly in all five seasons. It lives in `scripts/build_role_card.py`. The frozen script is unchanged.
- **Snap source.** The frozen tests used the Pro Football Reference snap file. Its terms were checked afterwards and are not cleared for this use, so cards count snaps from the FTN on-field file instead ([details](simple-role-card-v0.md#2-the-smallest-useful-set-of-fields)).
- **Does the switch matter?** A later comparison, not part of the frozen test, found the two snap shares within 2.5 points in 95% of games. Rerunning the snap checks on the new source gave the same passes:

| On the FTN source | 2024 | 2025 |
| --- | --- | --- |
| Within 10 points: WR, TE, RB | 80.6%, 66.5%, 79.1% | 75.8%, 65.7%, 77.9% |
| Snap-change gap: WR, TE, RB | +26, +31, +26 | +31, +24, +22 |

WR in 2025 and TE in both seasons clear their marks by less than 2 points.

## Data

Public nflverse-data releases, downloaded December 23, 2026. No Fantasy Points Data was used. On-field data is from FTN Data via nflverse (CC-BY-SA 4.0). No source data is committed. nflverse can revise its files, so the full output below includes a fingerprint of each one.

<details>
<summary>Full output for 2024 and 2025</summary>

```text
== 2024
  2d6117e819056c81b94edd1b44650e9b0a7b49b8c159cebe4688489ef92f6224  play_by_play_2024.csv.gz
  c5157f045df4dfefe25ebe915f54980d712299551fa27e4c8cd48a2be5d0518e  stats_player_week_2024.csv
  a2aa58efe093f8aa0ad5aadf09f81d8ec690a1183bd2dde68d20e7f109a9c335  snap_counts_2024.csv
  b1f436a98b2a7759eb4ed1181e072a35c2666f9aeb356a49c943d28d6be6b0b9  pbp_participation_2024.csv
  T1 targets: 4255 player-games, 0 mismatched, 100.000% PASS
  T1 carries: 2254 player-games, 1 mismatched, 99.956% PASS
     2024_15_MIA_HOU Dare Ogunbowale (00-0033854): nflverse 1, recount 0
  snap rows 5942, without an nflverse player ID 0
  dropbacks with an on-field list: 100.0%
  T2 WR: n=2655, within 10 points 81.2%, average gap +2.9 points PASS
  T2 TE: n=1674, within 10 points 67.1%, average gap -2.8 points PASS
  T2 RB: n=1613, within 10 points 78.8%, average gap -1.3 points PASS
  T3 snaps WR: n=1717, error last game 13.35, last four 12.78 PASS
  T4 snaps WR: two-game 60% of 146, one-game 32% of 133, difference +29 points PASS
  T3 snaps TE: n=1139, error last game 11.81, last four 11.43 PASS
  T4 snaps TE: two-game 60% of 81, one-game 31% of 95, difference +30 points PASS
  T3 snaps RB: n=1059, error last game 12.85, last four 11.88 PASS
  T4 snaps RB: two-game 59% of 70, one-game 30% of 104, difference +29 points PASS
  T3 targets WR: n=1717, error last game 6.70, last four 5.75 PASS
  T4 targets WR: two-game 58% of 45, one-game 26% of 129, difference +31 points PASS
  T3 targets TE: n=1139, error last game 5.00, last four 4.28 PASS
  T4 targets TE: two-game 38% of 16, one-game 28% of 57, difference +9 points TOO FEW TO JUDGE
  T3 targets RB: n=1059, error last game 5.01, last four 4.04 PASS
  T4 targets RB: two-game 43% of 7, one-game 17% of 41, difference +26 points TOO FEW TO JUDGE
  T3 carries RB: n=1059, error last game 12.09, last four 10.93 PASS
  T4 carries RB: two-game 55% of 62, one-game 25% of 101, difference +30 points PASS
== 2025
  ed82f544391a286eb602961ca0adaba5a810ba50df896e67fd8720af445506c3  play_by_play_2025.csv.gz
  a188e8e99a825beb9c7a4f54b56c02cb224ecb9e9cb371f62bb85d2feb97d861  stats_player_week_2025.csv
  3fc2deb0e9ad86d34d4578cb80bb21c95253e088ee22ca028adf46f7485eff1f  snap_counts_2025.csv
  59069adfee7b0f464befba8a5e8be331e523633cc6a7ab403d37bcbcdfbe66ac  pbp_participation_2025.csv
  T1 targets: 4316 player-games, 0 mismatched, 100.000% PASS
  T1 carries: 2253 player-games, 0 mismatched, 100.000% PASS
  snap rows 5917, without an nflverse player ID 0
  dropbacks with an on-field list: 100.0%
  T2 WR: n=2637, within 10 points 77.2%, average gap +3.3 points PASS
  T2 TE: n=1647, within 10 points 66.2%, average gap -3.1 points PASS
  T2 RB: n=1633, within 10 points 78.9%, average gap -1.2 points PASS
  T3 snaps WR: n=1688, error last game 14.12, last four 13.50 PASS
  T4 snaps WR: two-game 53% of 135, one-game 27% of 145, difference +26 points PASS
  T3 snaps TE: n=1109, error last game 12.33, last four 11.40 PASS
  T4 snaps TE: two-game 61% of 56, one-game 33% of 85, difference +28 points PASS
  T3 snaps RB: n=1070, error last game 11.80, last four 10.78 PASS
  T4 snaps RB: two-game 53% of 66, one-game 33% of 93, difference +20 points PASS
  T3 targets WR: n=1688, error last game 6.88, last four 5.92 PASS
  T4 targets WR: two-game 37% of 43, one-game 25% of 132, difference +12 points FAIL
  T3 targets TE: n=1109, error last game 5.27, last four 4.22 PASS
  T4 targets TE: two-game 57% of 7, one-game 11% of 54, difference +46 points TOO FEW TO JUDGE
  T3 targets RB: n=1070, error last game 4.66, last four 3.93 PASS
  T4 targets RB: two-game 57% of 7, one-game 28% of 32, difference +29 points TOO FEW TO JUDGE
  T3 carries RB: n=1070, error last game 10.80, last four 9.43 PASS
  T4 carries RB: two-game 61% of 61, one-game 31% of 91, difference +30 points PASS
== all seasons together
  T2 WR: n=5292, within 10 points 79.2%, average gap +3.1 points PASS
  T2 TE: n=3321, within 10 points 66.7%, average gap -2.9 points PASS
  T2 RB: n=3246, within 10 points 78.9%, average gap -1.2 points PASS
  T3 snaps WR: n=3405, error last game 13.73, last four 13.14 PASS
  T4 snaps WR: two-game 57% of 281, one-game 29% of 278, difference +28 points PASS
  T3 snaps TE: n=2248, error last game 12.07, last four 11.42 PASS
  T4 snaps TE: two-game 61% of 137, one-game 32% of 180, difference +29 points PASS
  T3 snaps RB: n=2129, error last game 12.32, last four 11.33 PASS
  T4 snaps RB: two-game 56% of 136, one-game 31% of 197, difference +24 points PASS
  T3 targets WR: n=3405, error last game 6.79, last four 5.84 PASS
  T4 targets WR: two-game 48% of 88, one-game 26% of 261, difference +22 points PASS
  T3 targets TE: n=2248, error last game 5.13, last four 4.25 PASS
  T4 targets TE: two-game 43% of 23, one-game 20% of 111, difference +24 points TOO FEW TO JUDGE
  T3 targets RB: n=2129, error last game 4.83, last four 3.99 PASS
  T4 targets RB: two-game 50% of 14, one-game 22% of 73, difference +28 points TOO FEW TO JUDGE
  T3 carries RB: n=2129, error last game 11.44, last four 10.17 PASS
  T4 carries RB: two-game 58% of 123, one-game 28% of 192, difference +30 points PASS
```

</details>

<details>
<summary>Full output for 2021–2023 (development seasons)</summary>

```text
== 2021
  628abda01bd851d379bb29e57c94b550754b96da5ce047aa5e5e83ffd956dc17  play_by_play_2021.csv.gz
  9eb5bbeb70aba94878e19c9aba24700ec269b2b50bb87b9f8fad4ee3bea0ff46  stats_player_week_2021.csv
  8e4dae054a4749cf2d4919508d9161a6068fd67509979aefa385bfb3803d0ee5  snap_counts_2021.csv
  b58e79cd91ea078396c91f9c06452da0b9d650fa42203ee580e1df06e306e785  pbp_participation_2021.csv
  T1 targets: 4409 player-games, 0 mismatched, 100.000% PASS
  T1 carries: 2273 player-games, 1 mismatched, 99.956% PASS
     2021_18_NE_MIA Michael Palardy (00-0031363): nflverse 1, recount 0
  snap rows 5999, without an nflverse player ID 0
  dropbacks with an on-field list: 100.0%
  T2 WR: n=2700, within 10 points 80.9%, average gap +3.2 points PASS
  T2 TE: n=1604, within 10 points 70.8%, average gap -3.2 points PASS
  T2 RB: n=1695, within 10 points 77.5%, average gap -1.3 points PASS
  T3 snaps WR: n=1734, error last game 14.42, last four 13.34 PASS
  T4 snaps WR: two-game 65% of 130, one-game 31% of 154, difference +34 points PASS
  T3 snaps TE: n=1062, error last game 13.14, last four 11.77 PASS
  T4 snaps TE: two-game 62% of 66, one-game 24% of 95, difference +38 points PASS
  T3 snaps RB: n=1053, error last game 13.37, last four 12.46 PASS
  T4 snaps RB: two-game 56% of 71, one-game 24% of 91, difference +32 points PASS
  T3 targets WR: n=1734, error last game 7.03, last four 5.77 PASS
  T4 targets WR: two-game 55% of 42, one-game 28% of 123, difference +26 points PASS
  T3 targets TE: n=1062, error last game 4.68, last four 4.08 PASS
  T4 targets TE: two-game 64% of 11, one-game 14% of 43, difference +50 points TOO FEW TO JUDGE
  T3 targets RB: n=1053, error last game 5.36, last four 4.45 PASS
  T4 targets RB: two-game 36% of 11, one-game 13% of 62, difference +23 points TOO FEW TO JUDGE
  T3 carries RB: n=1053, error last game 12.50, last four 11.28 PASS
  T4 carries RB: two-game 59% of 70, one-game 36% of 90, difference +23 points PASS
== 2022
  d440da9e436a59455b0b09591dc8a40c45f35080c6e2a6ebf0739a3f752b280d  play_by_play_2022.csv.gz
  b6ccf847fe1aba3b4dae9af502a734c66a0b410a30dfd6acb62bdc6a84199f4e  stats_player_week_2022.csv
  0018a4833fbf0f825286c1c27450c6254391b548d6c55bcde728e93e4816815a  snap_counts_2022.csv
  37eae0a8c388d0974c6df9a1f9a1d01f09f63a21440d3b03d7f208c1438c51e4  pbp_participation_2022.csv
  T1 targets: 4350 player-games, 0 mismatched, 100.000% PASS
  T1 carries: 2286 player-games, 3 mismatched, 99.869% FAIL
     2022_08_LV_NO Matthias Farley (00-0032496): nflverse 1, recount 0
     2022_14_MIN_DET C.J. Moore (00-0035327): nflverse 1, recount 0
     2022_14_PHI_NYG Jamie Gillan (00-0035042): nflverse 1, recount 0
  snap rows 5957, without an nflverse player ID 0
  dropbacks with an on-field list: 100.0%
  T2 WR: n=2608, within 10 points 80.6%, average gap +3.1 points PASS
  T2 TE: n=1644, within 10 points 69.0%, average gap -3.1 points PASS
  T2 RB: n=1705, within 10 points 78.7%, average gap -1.3 points PASS
  T3 snaps WR: n=1681, error last game 13.71, last four 13.60 PASS
  T4 snaps WR: two-game 62% of 156, one-game 27% of 143, difference +36 points PASS
  T3 snaps TE: n=1121, error last game 12.14, last four 11.26 PASS
  T4 snaps TE: two-game 58% of 73, one-game 38% of 116, difference +20 points PASS
  T3 snaps RB: n=1076, error last game 12.29, last four 11.11 PASS
  T4 snaps RB: two-game 51% of 37, one-game 32% of 107, difference +20 points PASS
  T3 targets WR: n=1681, error last game 7.06, last four 5.87 PASS
  T4 targets WR: two-game 48% of 48, one-game 28% of 143, difference +20 points PASS
  T3 targets TE: n=1121, error last game 5.07, last four 4.22 PASS
  T4 targets TE: two-game 17% of 12, one-game 14% of 51, difference +3 points TOO FEW TO JUDGE
  T3 targets RB: n=1076, error last game 4.90, last four 4.06 PASS
  T4 targets RB: two-game 50% of 6, one-game 36% of 39, difference +14 points TOO FEW TO JUDGE
  T3 carries RB: n=1076, error last game 11.07, last four 9.86 PASS
  T4 carries RB: two-game 57% of 42, one-game 28% of 82, difference +29 points PASS
== 2023
  de4dad9bcc3530d33bdd98b42d4fe28688eafa7788c01aa61cbe63cfe746e819  play_by_play_2023.csv.gz
  fb8918dfbfe11e39250f3a053abafb5f91377cb945da9ca73a1b755e53433587  stats_player_week_2023.csv
  303b61aa5c33ffda863f93a750fc14483f397f9187ad502b1ce71e9b516a64c0  snap_counts_2023.csv
  ad01aeb4045ee19a4f086ff38b52b14c8f427d3401e529c3078a4545921650a9  pbp_participation_2023.csv
  T1 targets: 4382 player-games, 0 mismatched, 100.000% PASS
  T1 carries: 2276 player-games, 0 mismatched, 100.000% PASS
  snap rows 5980, without an nflverse player ID 0
  dropbacks with an on-field list: 100.0%
  T2 WR: n=2731, within 10 points 80.2%, average gap +2.5 points PASS
  T2 TE: n=1610, within 10 points 70.9%, average gap -2.6 points PASS
  T2 RB: n=1639, within 10 points 79.9%, average gap -1.2 points PASS
  T3 snaps WR: n=1842, error last game 13.28, last four 13.01 PASS
  T4 snaps WR: two-game 61% of 152, one-game 27% of 142, difference +34 points PASS
  T3 snaps TE: n=1111, error last game 11.71, last four 10.85 PASS
  T4 snaps TE: two-game 62% of 65, one-game 38% of 88, difference +24 points PASS
  T3 snaps RB: n=1071, error last game 11.48, last four 10.63 PASS
  T4 snaps RB: two-game 75% of 60, one-game 35% of 83, difference +40 points PASS
  T3 targets WR: n=1842, error last game 6.76, last four 5.66 PASS
  T4 targets WR: two-game 44% of 39, one-game 23% of 141, difference +20 points PASS
  T3 targets TE: n=1111, error last game 4.80, last four 4.07 PASS
  T4 targets TE: two-game 56% of 9, one-game 21% of 48, difference +35 points TOO FEW TO JUDGE
  T3 targets RB: n=1071, error last game 4.94, last four 4.05 PASS
  T4 targets RB: two-game 100% of 3, one-game 20% of 45, difference +80 points TOO FEW TO JUDGE
  T3 carries RB: n=1071, error last game 10.65, last four 10.08 PASS
  T4 carries RB: two-game 58% of 55, one-game 30% of 76, difference +28 points PASS
== all seasons together
  T2 WR: n=8039, within 10 points 80.5%, average gap +2.9 points PASS
  T2 TE: n=4858, within 10 points 70.2%, average gap -3.0 points PASS
  T2 RB: n=5039, within 10 points 78.7%, average gap -1.3 points PASS
  T3 snaps WR: n=5257, error last game 13.79, last four 13.31 PASS
  T4 snaps WR: two-game 63% of 438, one-game 28% of 439, difference +34 points PASS
  T3 snaps TE: n=3294, error last game 12.32, last four 11.29 PASS
  T4 snaps TE: two-game 60% of 204, one-game 33% of 299, difference +27 points PASS
  T3 snaps RB: n=3200, error last game 12.37, last four 11.39 PASS
  T4 snaps RB: two-game 62% of 168, one-game 30% of 281, difference +32 points PASS
  T3 targets WR: n=5257, error last game 6.94, last four 5.76 PASS
  T4 targets WR: two-game 49% of 129, one-game 27% of 407, difference +22 points PASS
  T3 targets TE: n=3294, error last game 4.86, last four 4.12 PASS
  T4 targets TE: two-game 44% of 32, one-game 16% of 142, difference +28 points PASS
  T3 targets RB: n=3200, error last game 5.06, last four 4.18 PASS
  T4 targets RB: two-game 50% of 20, one-game 21% of 146, difference +29 points TOO FEW TO JUDGE
  T3 carries RB: n=3200, error last game 11.40, last four 10.40 PASS
  T4 carries RB: two-game 58% of 167, one-game 31% of 248, difference +27 points PASS
```

</details>
