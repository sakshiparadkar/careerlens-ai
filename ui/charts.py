"""Interactive Plotly charts in the dark theme."""
from __future__ import annotations

import plotly.graph_objects as go

TEXT, MUTED, GRID = "#E6EBF5", "#93A1B8", "#223049"
OK, WARN, BAD, TEAL = "#34A373", "#D4A23A", "#D2556A", "#14A38B"


def _base(fig: go.Figure, height: int) -> go.Figure:
    fig.update_layout(height=height, margin=dict(l=0, r=10, t=10, b=0), paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)", font=dict(color=TEXT))
    return fig


def status_donut(counts: dict) -> go.Figure:
    fig = go.Figure(go.Pie(
        labels=["Matched", "Weak", "Missing"],
        values=[counts.get("matched", 0), counts.get("weak", 0), counts.get("missing", 0)],
        hole=0.62, sort=False, marker=dict(colors=[OK, WARN, BAD], line=dict(color="#0B1220", width=2)),
        textinfo="value", hovertemplate="%{label}: %{value}<extra></extra>"))
    fig = _base(fig, 270)
    fig.update_layout(legend=dict(orientation="h", y=-0.05, x=0.5, xanchor="center"))
    return fig


def ranking_bar(titles, percents) -> go.Figure:
    fig = go.Figure(go.Bar(
        x=percents, y=titles, orientation="h", marker_color=TEAL,
        text=[f"{p}%" for p in percents], textposition="outside",
        hovertemplate="%{y}: %{x}%<extra></extra>"))
    fig = _base(fig, max(200, 60 * len(titles) + 40))
    fig.update_xaxes(range=[0, 110], gridcolor=GRID, title="Compatibility %")
    fig.update_yaxes(autorange="reversed")
    return fig


def skill_demand_bar(skills, percents, in_resume) -> go.Figure:
    fig = go.Figure(go.Bar(
        x=skills, y=percents, marker_color=[TEAL if have else BAD for have in in_resume],
        hovertemplate="%{x}: %{y}% of jobs<extra></extra>"))
    fig = _base(fig, 330)
    fig.update_yaxes(range=[0, 100], gridcolor=GRID, title="% of job descriptions")
    return fig
