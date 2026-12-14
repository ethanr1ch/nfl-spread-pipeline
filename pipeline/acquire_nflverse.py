import requests
import pandas as pd

from pipeline.acquire_espn import CACHE_DIR

NFLVERSE_URL = "https://raw.githubusercontent.com/nflverse/nfldata/master/data/games.csv"
KEEP_COLUMNS = [
    "season", "week", "home_team", "away_team", "home_score", "away_score",
    "result", "total", "spread_line", "total_line", "roof", "home_rest", "away_rest",
]


def download_games_csv(url=NFLVERSE_URL, use_cache=True, timeout=30):
    """Download games.csv once and keep a local copy. Returns the file path."""
    cache_file = CACHE_DIR / "nflverse_games.csv"
    if use_cache and cache_file.exists():
        return cache_file
    try:
        response = requests.get(url, timeout=timeout)
        response.raise_for_status()
    except requests.RequestException as err:
        raise RuntimeError(f"Could not download nflverse games.csv: {err}") from err
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache_file.write_bytes(response.content)
    return cache_file


def load_lines(season, **kwargs):
    """Load regular-season games with betting lines for one season."""
    df = pd.read_csv(download_games_csv(**kwargs))
    missing = [c for c in KEEP_COLUMNS + ["game_type"] if c not in df.columns]
    if missing:
        raise ValueError(f"games.csv is missing expected columns: {missing}")
    df = df[(df["season"] == season) & (df["game_type"] == "REG")]
    return df[KEEP_COLUMNS].reset_index(drop=True)