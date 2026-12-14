from pipeline.acquire_espn import events_to_dataframe, parse_event

from unittest.mock import MagicMock, patch

import pytest
import requests

from pipeline.acquire_espn import fetch_week

def make_event(home_score="31", away_score="25", completed=True):
    return {
        "id": "1",
        "date": "2025-11-09T14:30Z",
        "season": {"year": 2025, "type": 2},
        "week": {"number": 10},
        "status": {"type": {"completed": completed}},
        "competitions": [{
            "competitors": [
                {"homeAway": "home", "score": home_score,
                 "team": {"abbreviation": "TEN"}},
                {"homeAway": "away", "score": away_score,
                 "team": {"abbreviation": "CHI"}},
            ]
        }],
    }


def test_parse_event_flattens_home_and_away():
    row = parse_event(make_event())
    assert row["home_team"] == "TEN"
    assert row["away_team"] == "CHI"
    assert row["home_score"] == 31
    assert row["away_score"] == 25


def test_events_to_dataframe_drops_unfinished_games():
    data = {"events": [make_event(), make_event(completed=False)]}
    assert len(events_to_dataframe(data)) == 1


def test_events_to_dataframe_skips_malformed_events():
    data = {"events": [make_event(), {"id": "bad"}]}
    assert len(events_to_dataframe(data)) == 1

def test_fetch_week_does_not_retry_client_errors():
    bad = MagicMock(status_code=400, url="http://example.com")
    bad.raise_for_status.side_effect = requests.HTTPError(response=bad)
    with patch("pipeline.acquire_espn.requests.get", return_value=bad) as fake_get:
        with pytest.raises(RuntimeError):
            fetch_week(2025, 1, use_cache=False)
    assert fake_get.call_count == 1