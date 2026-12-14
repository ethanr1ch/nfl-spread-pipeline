import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT))

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
import streamlit as st

from pipeline.transform import team_summary

DATA_FILE = ROOT / "data" / "team_games.parquet"

st.set_page_config(page_title="NFL Spread Pipeline", layout="wide")


@st.cache_data
def load_team_games():
    """Read the pipeline output once and reuse it on every rerun."""
    return pd.read_parquet(DATA_FILE)


st.title("NFL: Who Beats the Spread? (2025)")
st.caption(
    "The spread is Vegas's predicted margin of victory. A team 'covers' when it "
    "does better than that prediction. Data: ESPN results + nflverse betting lines."
)

if not DATA_FILE.exists():
    st.error("No data found. Run `python -m pipeline.run_pipeline` first.")
    st.stop()

team_games = load_team_games()

st.sidebar.header("Filters")
min_week, max_week = int(team_games["week"].min()), int(team_games["week"].max())
week_range = st.sidebar.slider("Weeks", min_week, max_week, (min_week, max_week))
side = st.sidebar.radio("Games", ["All", "Home", "Away"])
team = st.sidebar.selectbox("Team to inspect", sorted(team_games["team"].unique()))

filtered = team_games[team_games["week"].between(*week_range)]
if side != "All":
    filtered = filtered[filtered["side"] == side.lower()]
if filtered.empty:
    st.warning("No games match these filters.")
    st.stop()

summary = team_summary(filtered)

st.subheader(f"{team}")
team_row = summary[summary["team"] == team]
if team_row.empty:
    st.info("This team has no games under the current filters.")
else:
    row = team_row.iloc[0]
    c1, c2, c3 = st.columns(3)
    c1.metric("Record vs spread (W-L-P)", f"{row['covers']}-{row['no_covers']}-{row['pushes']}")
    c2.metric("Cover %", f"{row['cover_pct']:.0%}")
    c3.metric("Avg points vs spread", f"{row['avg_cover_margin']:+.1f}")

left, right = st.columns(2)

with left:
    st.subheader("All teams: average points vs the spread")
    ranked = summary.sort_values("avg_cover_margin", ascending=False).copy()
    ranked["beat_spread"] = ranked["avg_cover_margin"] > 0
    fig, ax = plt.subplots(figsize=(6, 9))
    sns.barplot(
        data=ranked, x="avg_cover_margin", y="team", hue="beat_spread",
        palette={True: "#2a9d8f", False: "#e76f51"}, legend=False, ax=ax,
    )
    ax.axvline(0, color="black", linewidth=1)
    ax.set_xlabel("Average points above (+) or below (-) the spread")
    ax.set_ylabel("")
    st.pyplot(fig)
    plt.close(fig)
    st.caption("Green teams beat Vegas's expectations on average; orange teams fell short.")

with right:
    st.subheader(f"{team}: spread vs actual margin")
    games = filtered[filtered["team"] == team]
    if games.empty:
        st.info("No games to plot.")
    else:
        fig2, ax2 = plt.subplots(figsize=(6, 6))
        sns.scatterplot(
            data=games, x="team_spread", y="team_margin",
            hue="ats_result", s=90, ax=ax2,
        )
        low = min(games["team_spread"].min(), games["team_margin"].min()) - 3
        high = max(games["team_spread"].max(), games["team_margin"].max()) + 3
        ax2.plot([low, high], [low, high], "--", color="gray")
        ax2.set_xlabel("Spread (positive = team was favored)")
        ax2.set_ylabel("Actual margin of victory")
        st.pyplot(fig2)
        plt.close(fig2)
        st.caption("Points above the dashed line beat the spread; points below missed it.")

st.subheader("Team table")
table = summary[["team", "games", "covers", "no_covers", "pushes",
                 "cover_pct", "avg_cover_margin"]].round(3)
st.dataframe(table, use_container_width=True, hide_index=True)