import pandas as pd

from pipeline.transform import (
    add_game_columns, merge_games, normalize_teams, team_summary, to_team_games,
)


def sample_games():
    return pd.DataFrame({
        "espn_id": ["1", "2"],
        "date": pd.to_datetime(["2025-09-07", "2025-09-14"], utc=True),
        "season": [2025, 2025], "week": [1, 2],
        "home_team": ["KC", "BUF"], "away_team": ["LV", "MIA"],
        "home_score": [27, 20], "away_score": [13, 20],
        "spread_line": [7.0, 3.0], "total_line": [40.0, 45.0],
    })


def test_normalize_teams_fixes_abbreviations():
    df = pd.DataFrame({"home_team": [" wsh"], "away_team": ["LAR"]})
    out = normalize_teams(df)
    assert out.loc[0, "home_team"] == "WAS"
    assert out.loc[0, "away_team"] == "LA"


def test_add_game_columns_over_under():
    out = add_game_columns(sample_games())
    assert list(out["ou_result"]) == ["push", "under"]


def test_to_team_games_has_two_rows_per_game_and_correct_covers():
    long = to_team_games(add_game_columns(sample_games()))
    assert len(long) == 4
    result = long.set_index("team")["ats_result"]
    assert result["KC"] == "cover"
    assert result["LV"] == "no cover"
    assert result["BUF"] == "no cover"
    assert result["MIA"] == "cover"


def test_team_summary_cover_pct():
    long = to_team_games(add_game_columns(sample_games()))
    summary = team_summary(long).set_index("team")
    assert summary.loc["KC", "cover_pct"] == 1.0
    assert summary.loc["LV", "cover_pct"] == 0.0


def test_merge_games_joins_on_keys():
    espn = sample_games()[["espn_id", "season", "week", "home_team", "away_team",
                           "home_score", "away_score"]]
    lines = sample_games()[["season", "week", "home_team", "away_team", "home_score",
                            "away_score", "spread_line", "total_line"]]
    merged = merge_games(espn, lines)
    assert len(merged) == 2
    assert "spread_line" in merged.columns


def test_merge_games_drops_unmatched_games():
    espn = sample_games()[["espn_id", "season", "week", "home_team", "away_team",
                           "home_score", "away_score"]]
    lines = sample_games()[["season", "week", "home_team", "away_team", "home_score",
                            "away_score", "spread_line", "total_line"]].iloc[:1]
    assert len(merge_games(espn, lines)) == 1

def test_team_summary_breaks_ties_by_average_cover_margin():
    long = pd.DataFrame({
        "team": ["AAA", "AAA", "BBB", "BBB"],
        "espn_id": ["1", "2", "1", "2"],
        "ats_result": ["cover", "no cover", "cover", "no cover"],
        "cover_margin": [1.0, -1.0, 10.0, -1.0],
        "team_margin": [1.0, -1.0, 10.0, -1.0],
    })
    summary = team_summary(long)
    assert list(summary["team"]) == ["BBB", "AAA"]  # same cover %, BBB covers by more