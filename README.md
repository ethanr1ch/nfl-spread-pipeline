# NFL Spread Pipeline

This project is a data pipeline that answers one question: which NFL teams beat the Vegas point spread, and by how much? It gets 2025 regular season game results from ESPN's public scoreboard API, gets betting lines from the nflverse games.csv file, and uses pandas to clean and merge the two. It then reshapes the data to one row per team per game, saves the output as Parquet and CSV files, and shows the results in a Streamlit dashboard with seaborn charts. It is meant for football fans and bettors who want to see which teams did better or worse than expected.

## Data sources

- ESPN public scoreboard API (site.api.espn.com). This gives final scores, one request per week. It is undocumented but public and needs no API key.
- nflverse games.csv (github.com/nflverse/nfldata). This gives the point spreads and over/under lines. It is a free public file and needs no key.

No secrets or API keys are used anywhere in this project.

## Project folders

- pipeline: the pipeline code. acquire_espn.py gets the ESPN data, acquire_nflverse.py gets the betting lines, transform.py cleans, merges and reshapes, and run_pipeline.py runs everything with one command.
- app: streamlit_app.py is the dashboard.
- tests: pytest tests for each stage.
- data: the saved output files.

## How to install and run

Run all commands from the main project folder.

Option A: dev container (the class setup). Install Docker Desktop and the VS Code Dev Containers extension, open the project folder in VS Code, and choose Reopen in Container. The packages are already installed.

Option B: local Python. Create and activate a virtual environment, then install the packages:

    python -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt

On Windows, activate with .venv\Scripts\activate instead.

Step 1, run the pipeline. This downloads the data, transforms it, and saves the output files to the data folder:

    python -m pipeline.run_pipeline

You can add --season 2025 to pick a season (2025 is the default). You can add --refresh to ignore saved downloads and get fresh data. Saved raw downloads go in data/raw_cache, which git does not track.

Step 2, open the dashboard:

    streamlit run app/streamlit_app.py

In the dev container, open http://localhost:18501 in your browser. Otherwise, Streamlit prints the address to use, usually http://localhost:8501.

Step 3, run the tests:

    pytest

## Output files

The pipeline saves three files in the data folder. team_games.parquet and team_games.csv have one row per team per game, with the margin, the spread, and whether the team covered. team_summary.csv has one row per team, with its record against the spread, cover percentage, and average margins. The saved output is included in the repo, so the dashboard works right after cloning.

## How it works

1. Acquire: get the ESPN results (with retries, timeouts and caching) and the nflverse betting lines.
2. Transform: make team abbreviations match, merge the two sources on season, week and teams, work out cover and over/under results, reshape to one row per team per game with melt, and summarize with groupby.
3. Save: write Parquet and CSV files.
4. Visualize: a Streamlit app with filters and seaborn charts.

## Known limitations

- ESPN's API is undocumented and could change without notice.
- Two team abbreviations are fixed by hand. Matching on a shared game ID would be more reliable.
- It handles one season at a time, regular season only.
- The betting lines come from one source, so records can differ by about a game from other sportsbooks. Also, 17 games per team is a small sample.
- The dashboard has no automated tests.

## AI use statement

I used Claude for more efficient ways to write my code. I also checked my code often with Claude but still wrote the code in by hand and made changes where I saw fit. I also had Claude help me make this README.md to make it as clean and understandable as possible.