import json
import logging
import time
from pathlib import Path

import pandas as pd
import requests

BASE_URL = "https://site.api.espn.com/apis/site/v2/sports/football/nfl/scoreboard"
CACHE_DIR = Path("data/raw_cache")

logger = logging.getLogger(__name__)


def _is_permanent_error(err):
    """True for 4xx errors (except 429 rate limiting): retrying can't fix them."""
    response = getattr(err, "response", None)
    return (
        response is not None
        and 400 <= response.status_code < 500
        and response.status_code != 429
    )


def fetch_week(season, week, season_type=2, retries=3, timeout=10, use_cache=True):
    """Fetch raw scoreboard JSON for one week (season_type 2 = regular season).

    Results are cached on disk so repeat runs don't hit the API again.
    Retries with a growing delay on temporary failures only.
    """
    cache_file = CACHE_DIR / f"scoreboard_{season}_type{season_type}_week{week}.json"
    if use_cache and cache_file.exists():
        logger.info("Loading %s from cache", cache_file)
        return json.loads(cache_file.read_text())

    params = {"dates": season, "seasontype": season_type, "week": week, "limit": 1000}
    for attempt in range(1, retries + 1):
        try:
            response = requests.get(BASE_URL, params=params, timeout=timeout)
            response.raise_for_status()
            data = response.json()
            break
        except (requests.RequestException, ValueError) as err:
            if _is_permanent_error(err):
                raise RuntimeError(f"ESPN rejected the request: {err}") from err
            logger.warning("Attempt %d/%d failed: %s", attempt, retries, err)
            if attempt == retries:
                raise RuntimeError(
                    f"ESPN request failed after {retries} attempts"
                ) from err
            time.sleep(2 ** attempt)

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache_file.write_text(json.dumps(data))
    return data


def parse_event(event):
    """Flatten one ESPN event (a game) into a single dict (one row)."""
    competition = event["competitions"][0]
    teams = {c["homeAway"]: c for c in competition["competitors"]}
    home, away = teams["home"], teams["away"]
    return {
        "espn_id": event["id"],
        "date": event["date"],
        "season": event["season"]["year"],
        "season_type": event["season"]["type"],
        "week": event["week"]["number"],
        "completed": event["status"]["type"]["completed"],
        "home_team": home["team"]["abbreviation"],
        "away_team": away["team"]["abbreviation"],
        "home_score": int(home["score"]),
        "away_score": int(away["score"]),
    }


def events_to_dataframe(data):
    """Turn the raw JSON into a DataFrame of completed games."""
    rows = []
    for event in data.get("events", []):
        try:
            rows.append(parse_event(event))
        except (KeyError, IndexError, ValueError, TypeError) as err:
            logger.warning("Skipping malformed event %s: %r", event.get("id"), err)

    df = pd.DataFrame(rows)
    if df.empty:
        return df
    df = df[df["completed"]].drop(columns="completed")
    df["date"] = pd.to_datetime(df["date"], utc=True)
    return df.reset_index(drop=True)


def get_season(season, weeks=range(1, 19), season_type=2, **kwargs):
    """Fetch every week of a season and stack the results into one table."""
    frames = []
    for week in weeks:
        try:
            frames.append(events_to_dataframe(fetch_week(season, week, season_type, **kwargs)))
        except RuntimeError as err:
            logger.error("Skipping week %s: %s", week, err)
    frames = [f for f in frames if not f.empty]
    if not frames:
        return pd.DataFrame()
    return pd.concat(frames, ignore_index=True)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    games = get_season(2025)
    print(games.shape)
    print(games.head())