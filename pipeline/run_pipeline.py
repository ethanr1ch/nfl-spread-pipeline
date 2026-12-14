import argparse
import logging
from pathlib import Path

from pipeline.acquire_espn import get_season
from pipeline.acquire_nflverse import load_lines
from pipeline.transform import (
    add_game_columns, merge_games, normalize_teams, team_summary, to_team_games,
)

OUTPUT_DIR = Path("data")
logger = logging.getLogger(__name__)


def validate(summary):
    """Basic sanity checks on the finished team table."""
    if summary.empty:
        raise ValueError("Pipeline produced no rows. Check the data sources.")
    if len(summary) != 32:
        logger.warning("Expected 32 teams but found %d", len(summary))


def save_outputs(team_games, summary, output_dir=OUTPUT_DIR):
    """Write the pipeline output to disk and return the file paths."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    paths = {
        "team_games_parquet": output_dir / "team_games.parquet",
        "team_games_csv": output_dir / "team_games.csv",
        "team_summary_csv": output_dir / "team_summary.csv",
    }
    team_games.to_parquet(paths["team_games_parquet"], index=False)
    team_games.to_csv(paths["team_games_csv"], index=False)
    summary.to_csv(paths["team_summary_csv"], index=False)
    return paths


def run(season=2025, output_dir=OUTPUT_DIR, use_cache=True):
    """Acquire, transform and save. Returns the team-game and summary tables."""
    logger.info("Step 1/4: getting ESPN results for %s", season)
    espn = get_season(season, use_cache=use_cache)
    if espn.empty:
        raise RuntimeError("No games came back from ESPN.")

    logger.info("Step 2/4: getting nflverse betting lines")
    lines = load_lines(season, use_cache=use_cache)

    logger.info("Step 3/4: cleaning, merging and reshaping")
    games = add_game_columns(merge_games(normalize_teams(espn), normalize_teams(lines)))
    team_games = to_team_games(games)
    summary = team_summary(team_games)
    validate(summary)

    logger.info("Step 4/4: saving output")
    paths = save_outputs(team_games, summary, output_dir)
    for name, path in paths.items():
        logger.info("Saved %s -> %s", name, path)
    logger.info("Done: %d games, %d teams", len(games), len(summary))
    return team_games, summary


def main():
    parser = argparse.ArgumentParser(description="Run the NFL spread pipeline.")
    parser.add_argument("--season", type=int, default=2025, help="season year")
    parser.add_argument("--refresh", action="store_true",
                        help="ignore cached downloads and fetch fresh data")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    try:
        run(args.season, use_cache=not args.refresh)
    except (RuntimeError, ValueError) as err:
        logger.error("Pipeline failed: %s", err)
        raise SystemExit(1)


if __name__ == "__main__":
    main()