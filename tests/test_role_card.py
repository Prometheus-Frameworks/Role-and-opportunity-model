"""Regression checks for the revised Simple Role Card rules. All players and games are invented.

Run: python3 -m unittest tests.test_role_card   (needs pandas)
"""
from __future__ import annotations

import hashlib
import sys
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import build_role_card as rc  # noqa: E402


def play(play_id, kind="run", who=None, **over):
    row = dict(game_id="G1", play_id=play_id, week=1, posteam="AAA", two_point_attempt=0, play_type=kind, desc="",
               pass_attempt=int(kind == "pass"), sack=0, rush_attempt=int(kind == "run"), qb_kneel=0, qb_spike=0,
               qb_dropback=int(kind == "pass"), receiver_player_id=who if kind == "pass" else None,
               rusher_player_id=who if kind == "run" else None, yardline_100=50)
    return {**row, **over}


def stat(pid, targets=0, carries=0, air=0, game="G1", week=1):
    return dict(game_id=game, week=week, team="AAA", player_id=pid, targets=targets, carries=carries, receiving_air_yards=air)


def table(plays, stats, lists=None):
    pbp = pd.DataFrame(plays)
    part = pbp[["game_id", "play_id"]].copy()
    part["offense_players"] = "QB;RB1;WR1;TE1" if lists is None else lists
    return rc.player_games(pbp, pd.DataFrame(stats), part).set_index("player_id")


def season(shares, part="snaps", whole="team_snaps"):
    """Games with a given share of 100 for one measure and steady values for the others."""
    base = dict(game_id="G", team="AAA", snaps=50, team_snaps=100, targets=10, team_targets=100, carries=0,
                team_carries=100, rz_targets=0, team_rz_targets=1, rz_carries=0, team_rz_carries=1,
                team_dropbacks=40, receiving_air_yards=50)
    return [{**base, "week": i + 1, part: s, whole: 100} for i, s in enumerate(shares)]


class PenaltyPlays(unittest.TestCase):
    def test_run_that_stood_counts_despite_no_play_label(self):
        plays = [play(1, who="RB1"), play(2, who="RB1", play_type="no_play", desc="RB1 right end for 5 yards. PENALTY, enforced at AAA 40")]
        x = table(plays, [stat("RB1", carries=2)])
        self.assertEqual((x.carries["RB1"], x.team_carries["RB1"], x.re_carries["RB1"]), (2, 2, 2))
        self.assertEqual((x.snaps["RB1"], x.team_snaps["RB1"]), (2, 2))

    def test_wiped_out_play_never_counts(self):
        plays = [play(1, who="RB1"), play(2, who="RB1", play_type="no_play", desc="PENALTY, 10 yards - No Play.")]
        x = table(plays, [stat("RB1", carries=1)])
        self.assertEqual((x.re_carries["RB1"], x.team_snaps["RB1"]), (1, 1))

    def test_no_play_text_alone_does_not_remove_a_live_play(self):
        x = table([play(1, "pass", "WR1", desc="The ruling was reversed: No Play. WR1 for 6 yards")], [stat("WR1", targets=1)])
        self.assertEqual(x.re_targets["WR1"], 1)

    def test_two_point_tries_are_excluded(self):
        x = table([play(1, who="RB1"), play(2, who="RB1", two_point_attempt=1)], [stat("RB1", carries=1)])
        self.assertEqual(x.re_carries["RB1"], 1)


class ConsistentTotals(unittest.TestCase):
    def test_team_total_is_the_sum_of_every_official_player_total(self):
        plays = [play(1, who="RB1"), play(2, who="QB"), play(3, who="WR1")]
        x = table(plays, [stat("RB1", carries=1), stat("QB", carries=1), stat("WR1", carries=1)])
        self.assertTrue((x.team_carries == 3).all())
        self.assertEqual(x.carries.sum(), 3)

    def test_red_zone_is_unknown_when_plays_and_official_totals_disagree(self):
        x = table([play(1, who="RB1", yardline_100=5)], [stat("RB1", carries=2)])
        self.assertEqual(x.carries["RB1"], 2)
        self.assertTrue(pd.isna(x.rz_carries["RB1"]) and pd.isna(x.team_rz_carries["RB1"]))


class MissingStaysUnknown(unittest.TestCase):
    def test_no_stats_row_is_zero_only_when_the_plays_confirm_it(self):
        x = table([play(1, who="RB1"), play(2, "pass", "WR1")], [stat("RB1", carries=1), stat("WR1", targets=1)])
        self.assertEqual(x.targets["TE1"], 0)
        x = table([play(1, "pass", "TE1"), play(2, "pass", "WR1")], [stat("WR1", targets=1)])
        self.assertTrue(pd.isna(x.targets["TE1"]))

    def test_game_missing_from_the_stats_file_is_unknown(self):
        x = table([play(1, who="RB1")], [stat("RB1", carries=1, game="OTHER", week=2)])
        x = x[x.game_id == "G1"]
        self.assertEqual(len(x), 4)
        self.assertTrue(x[["targets", "carries", "team_targets", "team_carries"]].isna().all().all())

    def test_game_missing_from_play_by_play_keeps_its_week_as_unknown(self):
        x = table([play(1, who="RB1")], [stat("RB1", carries=1), stat("RB1", carries=3, game="OTHER", week=2)])
        gap = x[x.week == 2].loc["RB1"]
        self.assertEqual(gap.carries, 3)
        self.assertTrue(gap[["snaps", "team_snaps", "team_dropbacks", "rz_carries", "team_rz_carries"]].isna().all())

    def test_missing_official_value_makes_the_team_total_unknown(self):
        x = table([play(1, "pass", "WR1")], [stat("WR1", targets=1), stat("TE1", targets=None)])
        self.assertTrue(pd.isna(x.targets["TE1"]) and x.team_targets.isna().all())

    def test_incomplete_on_field_lists_make_snap_share_unknown(self):
        x = table([play(1, who="RB1"), play(2, who="RB1")], [stat("RB1", carries=2)], lists=["RB1;QB", None])
        self.assertTrue(pd.isna(x.team_snaps["RB1"]))
        self.assertTrue(pd.isna(x.snaps["RB1"]))  # one listed play is not a game total
        card = rc.build_card([{**x.loc["RB1"].to_dict()}], "Player A", "RB")
        self.assertIn("unknown of unknown (unknown)", rc.markdown(card))

    def gap_in_week_two(self, *weeks):
        """Weeks 1 to 3 as (team, on-field list). Week 2 also has a play with no list."""
        plays, lists = [], []
        for i, (team, listed) in enumerate(weeks, 1):
            over = dict(game_id=f"G{i}", week=i, posteam=team, rusher_player_id=None)
            plays.append(play(len(plays) + 1, **over))
            lists.append(listed)
            if i == 2:
                plays.append(play(len(plays) + 1, **over))
                lists.append(None)
        return table(plays, [stat("RB1", game="G1")], lists=lists)

    def test_player_missing_from_incomplete_lists_keeps_the_week_as_unknown(self):
        x = self.gap_in_week_two(("AAA", "RB1;TE1"), ("AAA", "RB1"), ("AAA", "RB1;TE1"))
        self.assertEqual(sorted(x.loc["TE1"].week), [1, 2, 3])
        self.assertTrue(pd.isna(x[x.week == 2].snaps["TE1"]))
        self.assertEqual(x[x.week == 1].snaps["TE1"], 1)

    def test_no_unknown_week_before_joining_or_after_leaving(self):
        x = self.gap_in_week_two(("AAA", "RB1;LEFT"), ("AAA", "RB1"), ("AAA", "RB1;JOINED"))
        self.assertEqual(x[x.week == 2].index.tolist(), ["RB1"])

    def test_traded_player_gets_no_unknown_week_for_either_team(self):
        for first, last in (("BBB", "AAA"), ("AAA", "BBB")):
            x = self.gap_in_week_two((first, "RB1"), ("AAA", "QB"), (last, "RB1"))
            self.assertNotIn("RB1", x[x.week == 2].index)

    def test_player_seen_for_another_team_that_week_gets_no_unknown_week(self):
        plays = [play(1, who="RB1"), play(2, game_id="G2", week=2), play(3, game_id="X2", week=2, posteam="BBB"),
                 play(4, game_id="G3", week=3)]
        x = table(plays, [stat("RB1", carries=1)], lists=["RB1", None, "RB1", "RB1"])
        self.assertEqual(x[x.week == 2].team.tolist(), ["BBB"])

    def test_player_with_an_official_touch_but_no_listing_has_unknown_snaps(self):
        x = table([play(1, who="RB1")], [stat("RB1", carries=1)], lists=["QB;WR1"])
        self.assertEqual(x.carries["RB1"], 1)
        self.assertTrue(pd.isna(x.snaps["RB1"]))
        self.assertEqual(x.team_snaps["RB1"], 1)

    def test_unknown_values_reach_the_card_as_unknown(self):
        games = season([50] * 5)
        games[2]["snaps"] = float("nan")
        games[4]["targets"] = float("nan")
        card = rc.build_card(games, "Player A", "WR")
        self.assertIsNone(card["measures"]["snaps"]["change"])
        self.assertEqual(card["words"]["targets"], "unknown")
        self.assertIn("unknown of 100 (unknown)", rc.markdown(card))

    def test_short_history_has_no_comparison(self):
        got = rc.compare(season([50] * 4), "snaps")
        self.assertIsNone(got["baseline"])
        self.assertIsNone(got["label"])

    def test_week_without_snaps_is_not_available(self):
        x = pd.DataFrame(season([50]))
        x["player_id"] = "P"
        with self.assertRaises(LookupError):
            rc.card_for(x, pd.DataFrame(), "P", 2)


class FixedBaseline(unittest.TestCase):
    def test_baseline_stays_on_the_four_games_before_the_change(self):
        for shares, label in (([40] * 4 + [80], "first game at this level"), ([40] * 4 + [80, 80], "held two games"),
                              ([40] * 4 + [80, 80, 80], "held more than two games")):
            got = rc.compare(season(shares), "snaps")
            self.assertEqual((got["label"], got["baseline_weeks"]), (label, [1, 2, 3, 4]))
            self.assertAlmostEqual(got["baseline"], 0.40)
            self.assertAlmostEqual(got["change"], 0.40)

    def test_change_that_did_not_repeat_has_no_label(self):
        self.assertIsNone(rc.compare(season([40] * 4 + [60, 40]), "snaps")["label"])

    def test_opposite_moves_are_not_held(self):
        self.assertNotIn("held", rc.compare(season([50] * 4 + [80, 20]), "snaps")["label"])

    def test_cutoff_is_inclusive(self):
        self.assertIsNotNone(rc.compare(season([40] * 4 + [55]), "snaps")["label"])
        self.assertIsNone(rc.compare(season([40] * 4 + [54]), "snaps")["label"])


class Wording(unittest.TestCase):
    def test_target_share_never_gets_a_change_label(self):
        for position in rc.POSITIONS:
            card = rc.build_card(season([10] * 4 + [40, 40], "targets", "team_targets"), "Player A", position)
            got = card["measures"]["targets"]
            self.assertIsNone(got["label"])
            self.assertAlmostEqual(got["share"], 0.40)
            self.assertEqual(got["baseline_weeks"], [2, 3, 4, 5])
            self.assertAlmostEqual(got["change"], 0.225)
            line = next(r for r in rc.rows(card) if r[0] == "Targets")
            self.assertRegex(line[3], r"^\+\d+ points$")

    def test_carry_change_label_is_for_running_backs_only(self):
        games = season([10] * 4 + [40, 40], "carries", "team_carries")
        self.assertEqual(rc.build_card(games, "Player A", "RB")["measures"]["carries"]["label"], "held two games")
        self.assertIsNone(rc.build_card(games, "Player A", "WR")["measures"]["carries"]["label"])

    def test_every_te_card_carries_the_snap_warning(self):
        self.assertIn(rc.TE_WARNING, rc.markdown(rc.build_card(season([90] * 5), "Player A", "TE")))
        self.assertNotIn(rc.TE_WARNING, rc.markdown(rc.build_card(season([90] * 5), "Player A", "WR")))

    def test_card_says_it_is_not_a_forecast(self):
        text = rc.markdown(rc.build_card(season([40] * 4 + [80, 80]), "Player A", "RB"))
        self.assertIn(rc.DESCRIPTIVE, text)
        for claim in ("will ", "likely", "expect", "should "):
            self.assertNotIn(claim, text)


class FrozenResults(unittest.TestCase):
    """The original 2024 and 2025 run stays as it was, including what failed."""

    def test_frozen_script_is_unchanged(self):
        got = hashlib.sha256((ROOT / "scripts/check_simple_role_card.py").read_bytes()).hexdigest()
        self.assertEqual(got, "985a7b35ed8e6cd4ffef3a8cfbe060028bd4b13eee4a47d6c56c06eb2cb1e6c7")

    def test_frozen_output_is_unchanged(self):
        blocks = (ROOT / "docs/design/simple-role-card-v0-results.md").read_text().split("```text\n")[1:]
        got = [hashlib.sha256(b.split("```")[0].encode()).hexdigest() for b in blocks[:2]]
        self.assertEqual(got, ["e63a3327d2d233d9858a65510467ca878e9bf0f7702956ae84b15d9ad177ebdd", "c58d3d82f76b63cdd287673a2611e124930bb634e7779bfa71dbcbb5fbb9577b"])
        self.assertIn("T4 targets WR: two-game 37% of 43, one-game 25% of 132, difference +12 points FAIL", blocks[0])
        self.assertEqual(blocks[0].count("TOO FEW TO JUDGE"), 6)


if __name__ == "__main__":
    unittest.main()
