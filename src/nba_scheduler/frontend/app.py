from __future__ import annotations

from typing import Any

import pandas as pd
import streamlit as st

from nba_scheduler.frontend.charts import (
    cup_delta_figure,
    fairness_map_figure,
    fairness_ranking_figure,
    fairness_trend_figure,
    optimizer_slope_figure,
    regression_coeff_figure,
    rest_scatter_figure,
)
from nba_scheduler.frontend.data_store import FrontendDataError, load_all_frontend_data
from nba_scheduler.frontend.filters import (
    SORT_MODES,
    STORY_MODES,
    FilterState,
    available_teams,
    filter_rest_performance_data,
    filter_team_metrics,
    metric_label,
    metric_options,
    sort_cup_deltas,
)
from nba_scheduler.frontend.theme import apply_broadcast_theme


def _season_sort_key(season: str) -> int:
    return int(season.split("-")[0])


def _story_defaults(story_mode: str, seasons: list[str]) -> dict[str, Any]:
    latest = seasons[-1] if seasons else ""
    cup_era = [s for s in seasons if _season_sort_key(s) >= 2023]

    defaults: dict[str, dict[str, Any]] = {
        "League Pulse": {
            "seasons": [latest] if latest else [],
            "conference": "All",
            "metric": "rest_disadv_games",
            "top_n": 12,
            "sort_mode": "Most Worsened",
        },
        "Cup Pressure": {
            "seasons": cup_era or ([latest] if latest else []),
            "conference": "All",
            "metric": "travel_heavy_b2b",
            "top_n": 15,
            "sort_mode": "Most Worsened",
        },
        "Optimization Lens": {
            "seasons": ["2025-26"] if "2025-26" in seasons else ([latest] if latest else []),
            "conference": "All",
            "metric": "rest_adv_per_game",
            "top_n": 20,
            "sort_mode": "Most Improved",
        },
    }
    return defaults[story_mode]


def _metric_card(title: str, value: str, subtitle: str = "") -> None:
    st.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-title">{title}</div>
            <div class="metric-value">{value}</div>
            <div class="metric-sub">{subtitle}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _ensure_defaults(data: dict[str, pd.DataFrame]) -> None:
    seasons = sorted(data["team_metrics"]["season"].unique().tolist(), key=_season_sort_key)

    if "story_mode" not in st.session_state:
        st.session_state["story_mode"] = "League Pulse"

    defaults = _story_defaults(st.session_state["story_mode"], seasons)
    st.session_state.setdefault("seasons", defaults["seasons"])
    st.session_state.setdefault("conference", defaults["conference"])
    st.session_state.setdefault("metric", defaults["metric"])
    st.session_state.setdefault("top_n", defaults["top_n"])
    st.session_state.setdefault("sort_mode", defaults["sort_mode"])
    st.session_state.setdefault("show_trendline", True)
    st.session_state.setdefault("include_incomplete_seasons", False)
    st.session_state.setdefault("teams", [])


def _sanitize_state(data: dict[str, pd.DataFrame]) -> None:
    seasons = sorted(data["team_metrics"]["season"].unique().tolist(), key=_season_sort_key)
    metric_choices = metric_options()

    selected_seasons = [s for s in st.session_state.get("seasons", []) if s in seasons]
    if not selected_seasons and seasons:
        selected_seasons = [seasons[-1]]
    st.session_state["seasons"] = selected_seasons

    if st.session_state.get("conference") not in {"All", "East", "West"}:
        st.session_state["conference"] = "All"

    if st.session_state.get("metric") not in metric_choices:
        st.session_state["metric"] = metric_choices[0]

    if st.session_state.get("sort_mode") not in SORT_MODES:
        st.session_state["sort_mode"] = SORT_MODES[0]

    top_n = int(st.session_state.get("top_n", 12))
    st.session_state["top_n"] = max(5, min(30, top_n))

    team_options = available_teams(
        data["team_metrics"],
        data["teams"],
        seasons=st.session_state["seasons"],
        conference=st.session_state["conference"],
    )
    selected_teams = [t for t in st.session_state.get("teams", []) if t in team_options]
    if not selected_teams and team_options:
        selected_teams = team_options[: min(8, len(team_options))]
    st.session_state["teams"] = selected_teams


@st.cache_data(show_spinner=False)
def _load_data_cached() -> dict[str, pd.DataFrame]:
    return load_all_frontend_data()


def _build_sidebar(data: dict[str, pd.DataFrame]) -> FilterState:
    seasons = sorted(data["team_metrics"]["season"].unique().tolist(), key=_season_sort_key)

    st.sidebar.header("Control Desk")
    st.sidebar.selectbox("Story preset", STORY_MODES, key="story_mode")
    if st.sidebar.button("Apply Story Preset", use_container_width=True):
        defaults = _story_defaults(st.session_state["story_mode"], seasons)
        st.session_state["seasons"] = defaults["seasons"]
        st.session_state["conference"] = defaults["conference"]
        st.session_state["metric"] = defaults["metric"]
        st.session_state["top_n"] = defaults["top_n"]
        st.session_state["sort_mode"] = defaults["sort_mode"]
        st.session_state["teams"] = available_teams(
            data["team_metrics"],
            data["teams"],
            seasons=st.session_state["seasons"],
            conference=st.session_state["conference"],
        )[:8]
        st.rerun()

    st.sidebar.multiselect("Seasons", options=seasons, key="seasons")
    st.sidebar.selectbox("Conference", ["All", "East", "West"], key="conference")

    team_options = available_teams(
        data["team_metrics"],
        data["teams"],
        seasons=st.session_state["seasons"],
        conference=st.session_state["conference"],
    )
    st.sidebar.multiselect("Teams", options=team_options, key="teams")

    choices = metric_options()
    st.sidebar.selectbox("Metric", choices, key="metric", format_func=metric_label)
    st.sidebar.slider("Top N teams", min_value=5, max_value=30, key="top_n")
    st.sidebar.selectbox("Cup sorting", SORT_MODES, key="sort_mode")
    st.sidebar.toggle("Show trendline", key="show_trendline")
    st.sidebar.toggle("Include incomplete seasons", key="include_incomplete_seasons")

    return FilterState(
        seasons=st.session_state["seasons"],
        conference=st.session_state["conference"],
        teams=st.session_state["teams"],
        metric=st.session_state["metric"],
        top_n=int(st.session_state["top_n"]),
        sort_mode=st.session_state["sort_mode"],
        show_trendline=bool(st.session_state["show_trendline"]),
        include_incomplete_seasons=bool(st.session_state["include_incomplete_seasons"]),
        story_mode=st.session_state["story_mode"],
    )


def _render_fairness_tab(data: dict[str, pd.DataFrame], state: FilterState) -> None:
    filtered = filter_team_metrics(data["team_metrics"], data["teams"], state)
    if filtered.empty:
        st.warning("No rows match the current filter set.")
        return

    metric_title = metric_label(state.metric)
    grouped = filtered.groupby("team_id", as_index=False).mean(numeric_only=True)

    cards = st.columns(4)
    with cards[0]:
        _metric_card("Teams in Scope", f"{grouped['team_id'].nunique()}", "Unique franchises")
    with cards[1]:
        _metric_card("Avg Selected Metric", f"{grouped[state.metric].mean():.2f}", metric_title)
    with cards[2]:
        _metric_card("Avg Miles", f"{grouped['total_miles'].mean():,.0f}", "Travel per team")
    with cards[3]:
        _metric_card("Avg B2B", f"{grouped['b2b_count'].mean():.1f}", "Back-to-backs")

    ranking = fairness_ranking_figure(filtered, state.metric, metric_title, state.top_n)
    trend = fairness_trend_figure(filtered, state.metric, metric_title, state.teams)
    league_map = fairness_map_figure(filtered, data["teams"], state.metric, metric_title)

    st.plotly_chart(ranking, use_container_width=True)
    left, right = st.columns(2)
    with left:
        st.plotly_chart(trend, use_container_width=True)
    with right:
        st.plotly_chart(league_map, use_container_width=True)


def _render_cup_tab(data: dict[str, pd.DataFrame], state: FilterState) -> None:
    metric_title = metric_label(state.metric)

    league = data["cup_impact_league"]
    league_row = league[league["metric"] == state.metric]
    team_rows = data["cup_impact_team"]
    team_rows = team_rows[team_rows["metric"] == state.metric]
    team_rows = sort_cup_deltas(team_rows, state.sort_mode)

    if league_row.empty:
        st.info(f"Cup impact metric `{state.metric}` is not available in artifacts.")
        return

    row = league_row.iloc[0]
    card_cols = st.columns(4)
    with card_cols[0]:
        _metric_card("Pre-Cup Mean", f"{row['pre_mean']:.3f}", metric_title)
    with card_cols[1]:
        _metric_card("Cup-Era Mean", f"{row['cup_mean']:.3f}", metric_title)
    with card_cols[2]:
        _metric_card("Delta", f"{row['delta']:.3f}", "Cup - Pre")
    with card_cols[3]:
        _metric_card("Effect Size", f"{row['effect_size']:.3f}", "Cohen-style proxy")

    fig = cup_delta_figure(team_rows, state.metric, state.sort_mode, state.top_n)
    st.plotly_chart(fig, use_container_width=True)

    summary_row = data["cup_window_summary"].iloc[0]
    summary_cols = st.columns(3)
    with summary_cols[0]:
        _metric_card(
            "Cup Window Games Delta",
            f"{summary_row['delta_cup_window_games']:.2f}",
            "Cup-era - pre era",
        )
    with summary_cols[1]:
        _metric_card(
            "Cup Window Rest Delta",
            f"{summary_row['delta_cup_window_rest_adv']:.2f}",
            "Cup-era - pre era",
        )
    with summary_cols[2]:
        _metric_card("Teams Ranked", f"{len(team_rows)}", "Current selected metric")


def _render_rest_tab(data: dict[str, pd.DataFrame], state: FilterState) -> None:
    perf_df = filter_rest_performance_data(data["team_metrics"], data["teams"], state)
    if perf_df.empty:
        st.warning("No rest-performance rows match these filters.")
        return

    corr = data["rest_vs_win_correlation"].iloc[0]
    meta = data["rest_vs_win_regression_meta"].iloc[0]

    cards = st.columns(3)
    with cards[0]:
        _metric_card("Pearson r", f"{corr['pearson_rest_vs_win_pct']:.3f}", "Rest adv vs win %")
    with cards[1]:
        _metric_card("Spearman r", f"{corr['spearman_rest_vs_win_pct']:.3f}", "Rank association")
    with cards[2]:
        _metric_card("Model R²", f"{meta['r2']:.3f}", f"n={int(meta['n_obs'])}, dof={int(meta['dof'])}")

    scatter = rest_scatter_figure(perf_df, state.show_trendline)
    coeffs = regression_coeff_figure(data["rest_vs_win_regression_coeffs"])

    left, right = st.columns(2)
    with left:
        st.plotly_chart(scatter, use_container_width=True)
    with right:
        st.plotly_chart(coeffs, use_container_width=True)


def _render_optimizer_tab(data: dict[str, pd.DataFrame], state: FilterState) -> None:
    before = data["optimization_before_metrics"]
    after = data["optimization_after_metrics"]
    teams = data["teams"]

    if state.conference != "All":
        keep = teams[teams["conference"] == state.conference]["team_id"]
        before = before[before["team_id"].isin(keep)]
        after = after[after["team_id"].isin(keep)]
    if state.teams:
        before = before[before["team_id"].isin(state.teams)]
        after = after[after["team_id"].isin(state.teams)]

    delta = data["optimization_deltas"].iloc[0]
    cards = st.columns(4)
    with cards[0]:
        _metric_card("Rest Stddev Delta", f"{delta['delta_rest_stddev']:.3f}", "Negative is better")
    with cards[1]:
        _metric_card("Rest Max Gap Delta", f"{delta['delta_rest_max_gap']:.3f}", "Negative is better")
    with cards[2]:
        _metric_card("Mean Miles Delta", f"{delta['delta_mean_miles']:.1f}", "Positive = more travel")
    with cards[3]:
        efficiency = 100.0 * float(delta["accepted_swaps"]) / max(1.0, float(delta["attempted_swaps"]))
        _metric_card("Swap Efficiency", f"{efficiency:.2f}%", f"{int(delta['accepted_swaps'])}/{int(delta['attempted_swaps'])}")

    if state.metric not in before.columns or state.metric not in after.columns:
        st.info("Selected metric is not available in optimizer before/after artifacts.")
        return

    slope = optimizer_slope_figure(before, after, state.metric, state.teams)
    st.plotly_chart(slope, use_container_width=True)


def main() -> None:
    st.set_page_config(page_title="NBA Schedule Visual Desk", page_icon="🏀", layout="wide")
    apply_broadcast_theme()

    st.title("NBA Schedule Fairness Visual Desk")
    st.caption("Artifact-first interactive broadcast board for fairness, Cup impact, and optimization trade-offs.")

    try:
        data = _load_data_cached()
    except FrontendDataError as exc:
        st.error(str(exc))
        st.stop()

    _ensure_defaults(data)
    _sanitize_state(data)
    state = _build_sidebar(data)

    tabs = st.tabs(["Fairness Overview", "Cup Impact", "Rest vs Performance", "Optimizer Trade-offs"])
    with tabs[0]:
        _render_fairness_tab(data, state)
    with tabs[1]:
        _render_cup_tab(data, state)
    with tabs[2]:
        _render_rest_tab(data, state)
    with tabs[3]:
        _render_optimizer_tab(data, state)


if __name__ == "__main__":
    main()
