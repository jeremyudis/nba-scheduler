from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


_BASE_LAYOUT = {
    "paper_bgcolor": "rgba(0,0,0,0)",
    "plot_bgcolor": "rgba(0,0,0,0)",
    "font": {"family": "Rajdhani, sans-serif", "color": "#E8F4FF", "size": 13},
    "margin": {"l": 32, "r": 24, "t": 48, "b": 36},
    "height": 420,
}


def _empty_figure(title: str) -> go.Figure:
    fig = go.Figure()
    fig.add_annotation(
        text="No data available for current filters",
        x=0.5,
        y=0.5,
        xref="paper",
        yref="paper",
        showarrow=False,
        font={"size": 15, "color": "#CDE4FF"},
    )
    fig.update_layout(title=title, **_BASE_LAYOUT)
    return fig


def fairness_ranking_figure(df: pd.DataFrame, metric: str, metric_title: str, top_n: int) -> go.Figure:
    if df.empty or metric not in df.columns:
        return _empty_figure("Team Ranking")

    ranked = df.groupby("team_id", as_index=False)[metric].mean().sort_values(metric, ascending=False).head(top_n)
    fig = px.bar(
        ranked,
        x="team_id",
        y=metric,
        color=metric,
        color_continuous_scale=["#17C3B2", "#5BC0EB", "#FFD166", "#FF4D6D"],
        labels={"team_id": "Team", metric: metric_title},
        title=f"Top {top_n} Teams by {metric_title}",
    )
    fig.update_layout(**_BASE_LAYOUT, coloraxis_colorbar={"title": metric_title})
    return fig


def fairness_trend_figure(df: pd.DataFrame, metric: str, metric_title: str, teams: list[str]) -> go.Figure:
    if df.empty or metric not in df.columns:
        return _empty_figure("Season Trend")

    trend = df
    if teams:
        trend = trend[trend["team_id"].isin(teams)]
    trend = trend.groupby(["season", "team_id"], as_index=False)[metric].mean()
    if trend.empty:
        return _empty_figure("Season Trend")

    fig = px.line(
        trend,
        x="season",
        y=metric,
        color="team_id",
        markers=True,
        labels={"season": "Season", metric: metric_title},
        title=f"{metric_title} Across Seasons",
    )
    fig.update_layout(**_BASE_LAYOUT, legend={"orientation": "h", "y": -0.2})
    return fig


def fairness_map_figure(df: pd.DataFrame, teams: pd.DataFrame, metric: str, metric_title: str) -> go.Figure:
    if df.empty or metric not in df.columns:
        return _empty_figure("League Map")

    map_df = df.groupby("team_id", as_index=False)[metric].mean().merge(
        teams[["team_id", "team_name", "conference", "lat", "lon"]],
        on="team_id",
        how="left",
    )
    map_df = map_df.dropna(subset=["lat", "lon"])
    if map_df.empty:
        return _empty_figure("League Map")

    map_df["size_value"] = map_df[metric].abs() + 0.1
    fig = px.scatter_geo(
        map_df,
        lat="lat",
        lon="lon",
        color=metric,
        size="size_value",
        hover_name="team_name",
        hover_data={"conference": True, metric: ":.3f", "size_value": False},
        scope="usa",
        title=f"{metric_title} by Team Geography",
        color_continuous_scale=["#17C3B2", "#00A6FB", "#FFD166", "#FF4D6D"],
    )
    fig.update_geos(bgcolor="rgba(0,0,0,0)", lakecolor="rgba(0,0,0,0)", showcountries=False, showsubunits=True)
    fig.update_layout(**_BASE_LAYOUT)
    return fig


def cup_delta_figure(cup_team: pd.DataFrame, metric: str, title_suffix: str, top_n: int) -> go.Figure:
    subset = cup_team[cup_team["metric"] == metric].copy()
    if subset.empty:
        return _empty_figure("Cup Impact")

    subset = subset.head(top_n)
    colors = ["#FF4D6D" if v >= 0 else "#17C3B2" for v in subset["delta"]]

    fig = go.Figure(
        go.Bar(
            x=subset["delta"],
            y=subset["team_id"],
            orientation="h",
            marker_color=colors,
            hovertemplate="Team=%{y}<br>Delta=%{x:.3f}<extra></extra>",
        )
    )
    fig.update_layout(
        title=f"Cup Delta by Team ({title_suffix})",
        xaxis_title="Cup Mean - Pre Mean",
        yaxis_title="Team",
        **_BASE_LAYOUT,
    )
    fig.add_vline(x=0.0, line_dash="dash", line_color="#D5E4FF")
    return fig


def rest_scatter_figure(df: pd.DataFrame, show_trendline: bool) -> go.Figure:
    required = {"rest_adv_per_game", "win_pct", "team_id", "season"}
    if df.empty or not required.issubset(df.columns):
        return _empty_figure("Rest vs Performance")

    fig = px.scatter(
        df,
        x="rest_adv_per_game",
        y="win_pct",
        color="conference" if "conference" in df.columns else None,
        hover_data=["team_id", "season"],
        labels={"rest_adv_per_game": "Rest Advantage / Game", "win_pct": "Win %"},
        title="Rest Equity vs Team Performance",
    )

    if show_trendline and len(df) >= 2:
        x = df["rest_adv_per_game"].to_numpy()
        y = df["win_pct"].to_numpy()
        if np.std(x) > 0:
            coeffs = np.polyfit(x, y, deg=1)
            x_line = np.linspace(float(np.min(x)), float(np.max(x)), 100)
            y_line = coeffs[0] * x_line + coeffs[1]
            fig.add_trace(
                go.Scatter(
                    x=x_line,
                    y=y_line,
                    mode="lines",
                    line={"color": "#FFD166", "width": 3},
                    name="Trendline",
                    hovertemplate="Rest=%{x:.3f}<br>Win%%=%{y:.3f}<extra></extra>",
                )
            )

    fig.update_layout(**_BASE_LAYOUT)
    return fig


def regression_coeff_figure(coeffs: pd.DataFrame) -> go.Figure:
    if coeffs.empty:
        return _empty_figure("Regression Coefficients")

    plot_df = coeffs[coeffs["term"] != "intercept"].copy()
    if plot_df.empty:
        return _empty_figure("Regression Coefficients")

    plot_df = plot_df.sort_values("coef")
    colors = ["#17C3B2" if p <= 0.05 else "#5BC0EB" for p in plot_df["p_value_approx"]]

    fig = go.Figure(
        go.Bar(
            x=plot_df["coef"],
            y=plot_df["term"],
            orientation="h",
            marker_color=colors,
            error_x={"type": "data", "array": plot_df["std_err"].fillna(0.0), "visible": True},
            hovertemplate="Term=%{y}<br>Coef=%{x:.4f}<extra></extra>",
        )
    )
    fig.update_layout(title="Controlled Regression Coefficients", xaxis_title="Coefficient", yaxis_title="Term", **_BASE_LAYOUT)
    fig.add_vline(x=0.0, line_dash="dash", line_color="#D5E4FF")
    return fig


def optimizer_slope_figure(before_df: pd.DataFrame, after_df: pd.DataFrame, metric: str, selected_teams: list[str]) -> go.Figure:
    needed = {"team_id", metric}
    if before_df.empty or after_df.empty or not needed.issubset(before_df.columns) or not needed.issubset(after_df.columns):
        return _empty_figure("Optimizer Before vs After")

    merged = before_df[["team_id", metric]].merge(
        after_df[["team_id", metric]],
        on="team_id",
        how="inner",
        suffixes=("_before", "_after"),
    )
    if selected_teams:
        merged = merged[merged["team_id"].isin(selected_teams)]
    if merged.empty:
        return _empty_figure("Optimizer Before vs After")

    merged = merged.sort_values(f"{metric}_after", ascending=False)
    fig = go.Figure()
    for row in merged.itertuples(index=False):
        fig.add_trace(
            go.Scatter(
                x=["Before", "After"],
                y=[getattr(row, f"{metric}_before"), getattr(row, f"{metric}_after")],
                mode="lines+markers",
                name=row.team_id,
                hovertemplate=f"Team={row.team_id}<br>%{{x}}=%{{y:.3f}}<extra></extra>",
            )
        )

    fig.update_layout(
        title=f"Optimizer Trade-offs: {metric}",
        yaxis_title=metric,
        legend={"orientation": "h", "y": -0.2},
        **_BASE_LAYOUT,
    )
    return fig
