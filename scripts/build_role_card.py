"""Build one Simple Role Card (docs/design/simple-role-card-v0.md) from local nflverse files.

Standalone research tool: not part of the service, downloads nothing. Needs pandas.
Usage: python3 scripts/build_role_card.py DATA_DIR SEASON WEEK PLAYER_ID

DATA_DIR holds play_by_play_Y.csv.gz, stats_player_week_Y.csv, pbp_participation_Y.csv
and players.csv. Snaps are counted from the on-field lists (FTN Data via nflverse,
CC-BY-SA 4.0), not from the Pro Football Reference snap file, whose terms are not cleared.
The on-field file is published after the season, so this covers past seasons only.

Unknown values are None or NaN throughout. They are never replaced with zero.
"""
import sys
from pathlib import Path

import pandas as pd

POSITIONS = ("WR", "TE", "RB")
CUTOFF = {"snaps": 0.15, "targets": 0.10, "carries": 0.15}
COLUMNS = {"snaps": ("snaps", "team_snaps"), "targets": ("targets", "team_targets"),
           "carries": ("carries", "team_carries")}
WORDS = {
    "snaps": ((0.80, "full-time"), (0.60, "regular"), (0.35, "part-time"), (0, "spot")),
    "targets": ((0.25, "main target"), (0.15, "regular target"), (0.08, "secondary target"), (0, "minor target")),
    "carries": ((0.50, "lead runner"), (0.25, "shared runner"), (0, "minor runner")),
}
TE_WARNING = ("Tight end: snap share is a weak guide to passing-down use. In 2024 and 2025 it was more than "
              "10 points off his share of pass plays in about one game in three, and it usually ran high.")
DESCRIPTIVE = "This describes games already played. It is not a forecast."


def counted_plays(pbp):
    """Plays that count in official stats. nflverse labels some plays `no_play` even though
    the run stood and only a later penalty was enforced, so the label alone is not enough."""
    wiped_out = (pbp.play_type == "no_play") & pbp.desc.fillna("").str.contains("No Play", case=False)
    return pbp[(pbp.two_point_attempt != 1) & ~wiped_out]


def _strict_sum(values):
    return values.sum(skipna=False)


def _per_player(plays, who, name):
    return plays.groupby(["game_id", "posteam", who]).size().rename(name).rename_axis(["game_id", "team", "player_id"])


def _between_appearances(seen, gaps, weeks):
    """Players to keep for games with incomplete lists: only those whose nearest confirmed games
    before and after, for any team, were both with this team. Joining or leaving never adds a game."""
    out = []
    for game, team in gaps:
        week = weeks[game]
        others = seen[seen.game_id != game].sort_values("week")
        before = others[others.week <= week].groupby("player_id").team.last()
        after = others[others.week >= week].groupby("player_id").team.first()
        both = before[before == team].index.intersection(after[after == team].index)
        out += [(game, team, player) for player in both]
    return out


def player_games(pbp, stats, participation):
    """One row per player with an offensive snap. Player and team totals share one rule each:
    targets and carries from official weekly stats, everything else from counted plays."""
    plays = counted_plays(pbp)
    targets = plays[(plays.pass_attempt == 1) & (plays.sack != 1) & plays.receiver_player_id.notna()]
    carries = plays[(plays.rush_attempt == 1) & plays.rusher_player_id.notna()]
    flags = ["pass_attempt", "rush_attempt", "qb_kneel", "qb_spike", "qb_dropback"]
    snaps = plays[plays[flags].eq(1).any(axis=1)].merge(participation, on=["game_id", "play_id"], how="left")
    snaps["listed"] = snaps.offense_players.fillna("") != ""

    team = snaps.groupby(["game_id", "posteam"]).agg(team_snaps=("listed", "size"), all_listed=("listed", "all"),
                                                     week=("week", "first"))
    team["team_snaps"] = team.team_snaps.astype(float).where(team.all_listed)
    team["team_dropbacks"] = plays[plays.qb_dropback == 1].groupby(["game_id", "posteam"]).size()
    team["team_dropbacks"] = team.team_dropbacks.fillna(0)
    team = team.rename_axis(["game_id", "team"])

    official = stats.set_index(["game_id", "team", "player_id"])[["targets", "carries", "receiving_air_yards"]]
    on = snaps[snaps.listed].assign(player_id=lambda d: d.offense_players.str.split(";")).explode("player_id")
    x = _per_player(on, "player_id", "snaps").reset_index()
    # A missing list is not proof that someone sat out. Keep the game, with snaps unknown, for anyone
    # with an official target or carry, and for players the incomplete lists may have left out.
    weeks = pd.concat([d[["game_id", "week"]] for d in (pbp, stats)]).drop_duplicates("game_id").set_index("game_id").week
    ids = ["game_id", "team", "player_id"]
    used = official[(official.targets > 0) | (official.carries > 0)].reset_index()[ids]
    seen = pd.concat([x[ids], used]).drop_duplicates()
    gaps = team.index[~team.all_listed]
    extra = pd.DataFrame(_between_appearances(seen.assign(week=seen.game_id.map(weeks)), gaps, weeks), columns=ids)
    x = pd.concat([x, used, extra]).drop_duplicates(ids).reset_index(drop=True)
    x = x.join(team.drop(columns="week"), on=["game_id", "team"])
    x["week"] = x.game_id.map(weeks)
    x["snaps"] = x.snaps.astype(float).where(x.all_listed.eq(True))
    x = x.drop(columns="all_listed")
    x = x.join(official, on=["game_id", "team", "player_id"])
    has_row = pd.MultiIndex.from_frame(x[["game_id", "team", "player_id"]]).isin(official.index)

    for name, source, who in (("targets", targets, "receiver_player_id"), ("carries", carries, "rusher_player_id")):
        near = source[source.yardline_100 <= 20]
        unlocated = source[source.yardline_100.isna()].groupby(["game_id", "posteam"]).size()
        x = x.join(_per_player(source, who, f"re_{name}"), on=["game_id", "team", "player_id"])
        x = x.join(_per_player(near, who, f"rz_{name}"), on=["game_id", "team", "player_id"])
        totals = pd.DataFrame({
            f"team_{name}": official[name].groupby(level=[0, 1]).agg(_strict_sum),
            f"team_re_{name}": source.groupby(["game_id", "posteam"]).size().rename_axis(["game_id", "team"]),
            f"team_rz_{name}": near.groupby(["game_id", "posteam"]).size().rename_axis(["game_id", "team"]),
            f"unlocated_{name}": unlocated.rename_axis(["game_id", "team"]),
        })
        x = x.join(totals, on=["game_id", "team"])
        recount = [f"re_{name}", f"rz_{name}", f"team_re_{name}", f"team_rz_{name}", f"unlocated_{name}"]
        x[recount] = x[recount].fillna(0)  # no counted play is a real zero in the recount only
        team_agrees = x[f"team_{name}"] == x[f"team_re_{name}"]
        # Played, but no stats row: zero only if the plays confirm it. Otherwise unknown.
        x.loc[~has_row & team_agrees & (x[f"re_{name}"] == 0), name] = 0
        agrees = team_agrees & (x[name] == x[f"re_{name}"]) & (x[f"unlocated_{name}"] == 0)
        for col in (f"rz_{name}", f"team_rz_{name}"):
            x[col] = x[col].astype(float).where(agrees)
    return x


def share(part, whole):
    if pd.isna(part) or pd.isna(whole) or whole == 0:
        return None
    return float(part) / float(whole)


def window_share(games, measure):
    """Average snap share, or pooled target/carry share, over a list of games."""
    part, whole = COLUMNS[measure]
    if measure == "snaps":
        each = [share(g[part], g[whole]) for g in games]
        return None if None in each else sum(each) / len(each)
    return share(sum(g[part] for g in games), sum(g[whole] for g in games))


def _moved(value, base, measure):
    """+1 or -1 when past the cutoff, 0 when not, None when unknown."""
    if value is None or base is None:
        return None
    diff = round(value - base, 9)
    return 0 if abs(diff) < CUTOFF[measure] else (1 if diff > 0 else -1)


def compare(games, measure):
    """Compare the last game in `games` (one player, team and season, in order) with earlier ones.

    The baseline is the four games before the change began, and stays fixed while it holds.
    Target share gets raw numbers only: its held-change label failed testing."""
    last = len(games) - 1
    now = share(*(games[last][c] for c in COLUMNS[measure]))
    out = {"share": now, "baseline": None, "baseline_weeks": None, "change": None, "label": None}
    if last < 4:
        return out
    start, length = last, 0
    if measure != "targets":
        for s in range(4, last + 1):
            base = window_share(games[s - 4:s], measure)
            moves = [_moved(share(*(g[c] for c in COLUMNS[measure])), base, measure) for g in games[s:]]
            if moves[0] in (1, -1) and all(m == moves[0] for m in moves):
                start, length = s, len(moves)
                break
    before = games[start - 4:start]
    out["baseline"] = window_share(before, measure)
    out["baseline_weeks"] = [int(g["week"]) for g in before]
    if now is not None and out["baseline"] is not None:
        out["change"] = now - out["baseline"]
    if length:
        out["label"] = "first game at this level" if length == 1 else "held two games" if length == 2 else "held more than two games"
    return out


def word(measure, value):
    if value is None:
        return "unknown"
    return next(w for floor, w in WORDS[measure] if value >= floor)


def build_card(games, name, position):
    """`games`: this player's games for one team and season, in order, ending with the card's week."""
    if position not in POSITIONS:
        raise ValueError(f"{position} is not covered")
    g = games[-1]
    measures = {m: compare(games, m) for m in ("snaps", "targets", "carries")}
    if position != "RB":
        measures["carries"]["label"] = None  # carry-change wording was tested for RBs only
    show_runner = position == "RB" or not g["carries"] == 0
    known = {k: (None if pd.isna(g[k]) else float(g[k])) for k in (
        "snaps", "team_snaps", "targets", "team_targets", "carries", "team_carries", "rz_targets",
        "team_rz_targets", "rz_carries", "team_rz_carries", "team_dropbacks", "receiving_air_yards")}
    known["target_depth"] = share(known["receiving_air_yards"], known["targets"]) if known["targets"] else None
    return {
        "player": name, "position": position, "team": g["team"], "week": int(g["week"]), "game_id": g["game_id"],
        "words": {m: word(m, measures[m]["share"]) for m in measures if m != "carries" or show_runner},
        "measures": measures, "counts": known,
        "warnings": [TE_WARNING] if position == "TE" else [], "note": DESCRIPTIVE,
    }


def _n(v):
    return "unknown" if v is None else f"{v:.0f}"


def _pct(v):
    return "unknown" if v is None else f"{v:.0%}"


def rows(card):
    """Table rows: measure, this game, comparison games, change."""
    c, out = card["counts"], []
    for m, title in (("snaps", "Snaps"), ("targets", "Targets"), ("carries", "Carries")):
        k, r = COLUMNS[m], card["measures"][m]
        weeks = "fewer than four earlier games" if r["baseline_weeks"] is None else (
            f"{_pct(r['baseline'])} (Weeks {', '.join(map(str, r['baseline_weeks']))})")
        change = "unknown" if r["change"] is None else f"{r['change'] * 100:+.0f} points"
        out.append((title, f"{_n(c[k[0]])} of {_n(c[k[1]])} ({_pct(r['share'])})", weeks,
                    change + (f"; {r['label']}" if r["label"] else "")))
    depth = "no targets" if c["targets"] == 0 else "unknown" if c["target_depth"] is None else f"{c['target_depth']:.1f} yards"
    out.append(("Average target depth", depth, "", ""))
    out.append(("Red-zone targets", f"{_n(c['rz_targets'])} of {_n(c['team_rz_targets'])}", "", ""))
    out.append(("Red-zone carries", f"{_n(c['rz_carries'])} of {_n(c['team_rz_carries'])}", "", ""))
    out.append(("Team dropbacks", _n(c["team_dropbacks"]), "", ""))
    return out


def markdown(card):
    lines = [f"**{card['player']}, {card['position']}, {card['team']}, Week {card['week']}**", "",
             "Role: " + ", ".join(card["words"].values()) + ".", "",
             "| | This game | Previous four games | Change |", "| --- | --- | --- | --- |"]
    lines += ["| " + " | ".join(r) + " |" for r in rows(card)]
    return "\n".join(lines + [""] + card["warnings"] + [card["note"],
        "Can't tell from this data: routes run, where he lined up, or why anything changed.",
        "On-field data: FTN Data via nflverse, CC-BY-SA 4.0."])


def load_games(data, season):
    pbp = pd.read_csv(data / f"play_by_play_{season}.csv.gz", low_memory=False, usecols=[
        "game_id", "play_id", "season_type", "week", "posteam", "two_point_attempt", "play_type", "desc",
        "pass_attempt", "sack", "rush_attempt", "qb_kneel", "qb_spike", "qb_dropback",
        "receiver_player_id", "rusher_player_id", "yardline_100"])
    stats = pd.read_csv(data / f"stats_player_week_{season}.csv", low_memory=False, usecols=[
        "game_id", "week", "team", "player_id", "season_type", "targets", "carries", "receiving_air_yards"])
    part = pd.read_csv(data / f"pbp_participation_{season}.csv", low_memory=False,
                       usecols=["nflverse_game_id", "play_id", "offense_players"])
    return player_games(pbp[pbp.season_type == "REG"], stats[stats.season_type == "REG"],
                        part.rename(columns={"nflverse_game_id": "game_id"}))


def card_for(x, players, player_id, week):
    mine = x[(x.player_id == player_id) & (x.week <= week)].sort_values("week")
    if mine.empty or mine.iloc[-1].week != week:
        raise LookupError(f"No snap record for {player_id} in Week {week}: not available, not zero")
    mine = mine[mine.team == mine.iloc[-1].team]
    who = players[players.gsis_id == player_id].iloc[0]
    position = {"FB": "RB", "HB": "RB"}.get(who.position, who.position)
    return build_card(mine.to_dict("records"), who.display_name, position)


if __name__ == "__main__":
    folder, season, week, player = Path(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    print(markdown(card_for(load_games(folder, season), pd.read_csv(folder / "players.csv", low_memory=False), player, week)))
