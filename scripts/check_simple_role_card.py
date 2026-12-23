"""Tests 1 to 4 from docs/design/simple-role-card-v0.md, on local nflverse files.

Research check only: not part of the service, downloads nothing. Needs pandas.
Usage: python3 scripts/check_simple_role_card.py DATA_DIR SEASON [SEASON ...]

DATA_DIR holds the nflverse-data release files for each season:
  play_by_play_Y.csv.gz  stats_player_week_Y.csv  snap_counts_Y.csv
  pbp_participation_Y.csv  and players.csv

Rules fixed before 2024 and 2025 were run (pass marks are from the design doc):
- Regular season only. FB and HB count as RB. Windows stay within one season and team,
  and count games the player had an offensive snap in.
- Test 1 covers every position: match rate over player-games with any target (or carry),
  at least 99.9% for each.
- Test 2: |snap share - share of team dropbacks on the field| <= 10 points, in at least
  75% of WR and RB games and 65% of TE games.
- Test 3: mean absolute error for the next game; the last four games (this one included)
  must beat this game alone. Snaps and targets for WR, TE, RB; carries for RB.
- Test 4: a change is 15+ points (snaps, carries) or 10+ (targets) from the four games
  before it. "Two-game" means the next game is also past the cutoff, same direction,
  against that same baseline. "Lasted" means the three games after those two kept at
  least half the first move. Two-game changes must last 15+ points more often.
- Test 4 cells with under 30 changes in either group are "too few to judge", not passes.
"""
import hashlib
import sys
from pathlib import Path

import pandas as pd

POSITIONS = ("WR", "TE", "RB")
WITHIN = {"WR": 0.75, "RB": 0.75, "TE": 0.65}
KEYS = ["season", "gsis_id", "team"]
# measure: (share column, numerator, denominator, change cutoff, positions)
MEASURES = {
    "snaps": ("offense_pct", None, None, 0.15, POSITIONS),
    "targets": ("target_share", "targets", "team_targets", 0.10, POSITIONS),
    "carries": ("carry_share", "carries", "team_carries", 0.15, ("RB",)),
}


def verdict(ok):
    return "PASS" if ok else "FAIL"


def load(data, year):
    names = [f"play_by_play_{year}.csv.gz", f"stats_player_week_{year}.csv",
             f"snap_counts_{year}.csv", f"pbp_participation_{year}.csv"]
    for n in names:
        print(f"  {hashlib.sha256((data / n).read_bytes()).hexdigest()}  {n}")
    pbp = pd.read_csv(data / names[0], low_memory=False, usecols=[
        "game_id", "play_id", "season_type", "week", "posteam", "two_point_attempt",
        "play_type", "pass_attempt", "sack", "rush_attempt", "qb_dropback",
        "receiver_player_id", "rusher_player_id", "desc"])
    pbp = pbp[(pbp.season_type == "REG") & (pbp.two_point_attempt != 1) & (pbp.play_type != "no_play")]
    stats = pd.read_csv(data / names[1], low_memory=False)
    stats = stats[stats.season_type == "REG"].rename(columns={"player_id": "gsis_id"})
    snaps = pd.read_csv(data / names[2])
    snaps = snaps[(snaps.game_type == "REG") & (snaps.offense_snaps > 0)].copy()
    snaps["pos"] = snaps.position.replace({"FB": "RB", "HB": "RB"})
    part = pd.read_csv(data / names[3], low_memory=False,
                       usecols=["nflverse_game_id", "play_id", "offense_players"])
    return pbp, stats, snaps[snaps.pos.isin(POSITIONS)], part.rename(columns={"nflverse_game_id": "game_id"})


def test_counts(pbp, stats, targets, carries):
    for name, plays, who in (("targets", targets, "receiver_player_id"), ("carries", carries, "rusher_player_id")):
        ours = plays.groupby(["game_id", who]).size().rename("ours").rename_axis(["game_id", "gsis_id"])
        both = stats.set_index(["game_id", "gsis_id"])[[name, "player_display_name"]].join(ours, how="outer")
        both[[name, "ours"]] = both[[name, "ours"]].fillna(0)
        both = both[(both[name] > 0) | (both.ours > 0)]
        bad = both[both[name] != both.ours]
        rate = 1 - len(bad) / len(both)
        print(f"  T1 {name}: {len(both)} player-games, {len(bad)} mismatched, {rate:.3%} {verdict(rate >= .999)}")
        for (game, pid), row in bad.iterrows():
            print(f"     {game} {row.player_display_name} ({pid}): nflverse {row[name]:.0f}, recount {row.ours:.0f}")


def build(data, year, ids):
    pbp, stats, snaps, part = load(data, year)
    targets = pbp[(pbp.pass_attempt == 1) & (pbp.sack != 1) & pbp.receiver_player_id.notna()]
    carries = pbp[(pbp.rush_attempt == 1) & pbp.rusher_player_id.notna()]
    test_counts(pbp, stats, targets, carries)

    x = snaps.merge(ids, left_on="pfr_player_id", right_on="pfr_id", how="left")
    print(f"  snap rows {len(x)}, without an nflverse player ID {x.gsis_id.isna().sum()}")
    x = x[x.gsis_id.notna()].merge(stats[["game_id", "gsis_id", "targets", "carries"]],
                                   on=["game_id", "gsis_id"], how="left")
    x[["targets", "carries"]] = x[["targets", "carries"]].fillna(0)  # played, no stats row: true zero
    for name, plays in (("team_targets", targets), ("team_carries", carries)):
        t = plays.groupby(["game_id", "posteam"]).size().rename(name).rename_axis(["game_id", "team"])
        x = x.join(t, on=["game_id", "team"])
    x["target_share"] = x.targets / x.team_targets
    x["carry_share"] = x.carries / x.team_carries

    db = pbp[pbp.qb_dropback == 1].merge(part, on=["game_id", "play_id"], how="left")
    listed = db[db.offense_players.fillna("") != ""]
    print(f"  dropbacks with an on-field list: {len(listed) / len(db):.1%}")
    team = listed.groupby(["game_id", "posteam"]).size().rename("listed").rename_axis(["game_id", "team"])
    on = listed.assign(gsis_id=listed.offense_players.str.split(";")).explode("gsis_id")
    on = on.groupby(["game_id", "gsis_id"]).size().rename("on_field")
    x = x.join(team, on=["game_id", "team"]).join(on, on=["game_id", "gsis_id"])
    x["pass_play_share"] = x.on_field.fillna(0) / x.listed
    return x


def report(x):
    x = x.sort_values(KEYS + ["week"]).reset_index(drop=True)
    g = x.groupby(KEYS)

    def lag(col, k):
        return g[col].shift(k)

    def window(m, ks):
        col, num, den = MEASURES[m][:3]
        if num is None:
            return sum(lag(col, k) for k in ks) / len(ks)
        return sum(lag(num, k) for k in ks) / sum(lag(den, k) for k in ks)

    for p in POSITIONS:
        d = x[(x.pos == p) & x.pass_play_share.notna()]
        gap = d.pass_play_share - d.offense_pct
        rate = (gap.abs() <= 0.10).mean()
        print(f"  T2 {p}: n={len(d)}, within 10 points {rate:.1%}, average gap {gap.mean() * 100:+.1f} points {verdict(rate >= WITHIN[p])}")
    for m, (col, _, _, cut, positions) in MEASURES.items():
        nxt, four = lag(col, -1), window(m, range(4))
        base = window(m, range(2, 6))
        first, second = lag(col, 1) - base, x[col] - base
        kept = (window(m, (-1, -2, -3)) - base) / first
        big = kept.notna() & (first.abs() >= cut)
        two = big & (second.abs() >= cut) & (first * second > 0)
        for p in positions:
            ok = (x.pos == p) & nxt.notna() & four.notna()
            last_err, four_err = (nxt - x[col])[ok].abs().mean(), (nxt - four)[ok].abs().mean()
            print(f"  T3 {m} {p}: n={ok.sum()}, error last game {last_err * 100:.2f}, last four {four_err * 100:.2f} {verdict(four_err < last_err)}")
            a, b = kept[two & (x.pos == p)], kept[big & ~two & (x.pos == p)]
            ra, rb = (a >= 0.5).mean(), (b >= 0.5).mean()
            result = "TOO FEW TO JUDGE" if min(len(a), len(b)) < 30 else verdict(ra - rb >= 0.15)
            print(f"  T4 {m} {p}: two-game {ra:.0%} of {len(a)}, one-game {rb:.0%} of {len(b)}, difference {(ra - rb) * 100:+.0f} points {result}")


def main():
    data, years = Path(sys.argv[1]), [int(y) for y in sys.argv[2:]]
    ids = pd.read_csv(data / "players.csv", low_memory=False)[["gsis_id", "pfr_id"]].dropna().drop_duplicates("pfr_id")
    frames = []
    for y in years:
        print(f"== {y}")
        frames.append(build(data, y, ids))
        report(frames[-1])
    if len(frames) > 1:
        print("== all seasons together")
        report(pd.concat(frames))


if __name__ == "__main__":
    main()
