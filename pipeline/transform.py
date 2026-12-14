import logging
import pandas as pd

from pipeline.acquire_espn import get_season
from pipeline.acquire_nflverse import load_lines

logger = logging.getLogger(__name__)

TEAM_FIXES = {"WSH": "WAS", "LAR": "LA"}
MERGE_KEYS = ["season", "week", "home_team", "away_team"]


def normalize_teams(df):
    """Standardize team abbreviations so both sources use the same codes."""
    df = df.copy()
    for col in ("home_team", "away_team"):
        df[col] = df[col].str.strip().str.upper().replace(TEAM_FIXES)
    return df


def merge_games(espn, lines):
    """Join ESPN results to nflverse lines. Unmatched games are logged and dropped."""
    lines = lines.rename(columns={
        "home_score": "home_score_nflverse",
        "away_score": "away_score_nflverse",
    })
    merged = espn.merge(lines, on=MERGE_KEYS, how="left", indicator=True)

    usable = (
        (merged["_merge"] == "both")
        & merged["spread_line"].notna()
        & merged["total_line"].notna()
    )
    if not usable.all():
        logger.warning(
            "Dropping %d games with no nflverse match or no line: %s",
            (~usable).sum(),
            merged.loc[~usable, MERGE_KEYS].values.tolist()[:5],
        )
    merged = merged[usable].drop(columns="_merge").reset_index(drop=True)

    scores_differ = (merged["home_score"] != merged["home_score_nflverse"]) | (
        merged["away_score"] != merged["away_score_nflverse"]
    )
    if scores_differ.any():
        logger.warning("%d games have different scores in the two sources", scores_differ.sum())
    return merged


def add_game_columns(df):
    """Add margin, total points and over/under result for each game."""
    df = df.copy()
    df["home_margin"] = df["home_score"] - df["away_score"]
    df["total_points"] = df["home_score"] + df["away_score"]
    df["ou_result"] = (df["total_points"] - df["total_line"]).apply(
        lambda d: "over" if d > 0 else ("under" if d < 0 else "push")
    )
    return df


def to_team_games(df):
    """Reshape from one row per game to one row per team per game (melt)."""
    id_cols = ["espn_id", "date", "season", "week", "home_margin",
               "spread_line", "total_points", "total_line", "ou_result"]
    long = df.melt(id_vars=id_cols, value_vars=["home_team", "away_team"],
                   var_name="side", value_name="team")
    long["side"] = long["side"].str.replace("_team", "", regex=False)

    is_home = long["side"] == "home"
    long["team_margin"] = long["home_margin"].where(is_home, -long["home_margin"])
    long["team_spread"] = long["spread_line"].where(is_home, -long["spread_line"])
    long["cover_margin"] = long["team_margin"] - long["team_spread"]
    long["ats_result"] = long["cover_margin"].apply(
        lambda m: "cover" if m > 0 else ("push" if m == 0 else "no cover")
    )
    return long.sort_values(["date", "team"]).reset_index(drop=True)


def team_summary(team_games):
    """One row per team: record against the spread and average margins."""
    summary = team_games.groupby("team").agg(
        games=("espn_id", "count"),
        covers=("ats_result", lambda s: (s == "cover").sum()),
        pushes=("ats_result", lambda s: (s == "push").sum()),
        avg_cover_margin=("cover_margin", "mean"),
        avg_margin=("team_margin", "mean"),
    ).reset_index()
    summary["no_covers"] = summary["games"] - summary["covers"] - summary["pushes"]
    summary["cover_pct"] = summary["covers"] / (summary["games"] - summary["pushes"])
    return summary.sort_values(
        ["cover_pct", "avg_cover_margin"], ascending=False
    ).reset_index(drop=True)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    espn = normalize_teams(get_season(2025))
    lines = normalize_teams(load_lines(2025))
    games = add_game_columns(merge_games(espn, lines))
    print("games after merge:", len(games))
    print(team_summary(to_team_games(games)).head())