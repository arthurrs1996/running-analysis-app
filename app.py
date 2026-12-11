from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from running_analysis.analytics import (
    ZONE_LABELS,
    activity_frame,
    filter_recent,
    format_pace,
    weekly_summary,
    window_metrics,
)
from running_analysis.demo import demo_activities
from running_analysis.importers import parse_export
from running_analysis.storage import ActivityStore

st.set_page_config(
    page_title="Stride Signal",
    page_icon="◒",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    :root {
        --ink: #132821;
        --muted: #64746e;
        --paper: #f7f5ef;
        --card: #fffdf8;
        --line: #dedfd6;
        --lime: #d7f36a;
        --green: #214f3f;
        --coral: #e9785d;
    }
    .stApp { background: var(--paper); color: var(--ink); }
    [data-testid="stSidebar"] {
        background: #19382f;
        border-right: 0;
    }
    [data-testid="stSidebar"] * { color: #f7f5ef; }
    [data-testid="stSidebar"] [data-baseweb="select"] *,
    [data-testid="stSidebar"] input {
        color: var(--ink) !important;
    }
    [data-testid="stSidebar"] .stButton button {
        background: var(--lime);
        color: var(--ink);
        border: 0;
        font-weight: 700;
    }
    [data-testid="stSidebar"] [data-testid="stFileUploader"] button {
        background: #fffdf8 !important;
        color: var(--ink) !important;
        opacity: 1;
    }
    [data-testid="stSidebar"] [data-testid="stFileUploader"] button * {
        color: var(--ink) !important;
    }
    [data-testid="stSidebar"] .stButton button:disabled {
        background: #d3ddd3 !important;
        color: #32483f !important;
        opacity: 1;
    }
    [data-testid="stSidebar"] .stButton button:disabled * {
        color: #32483f !important;
    }
    [data-testid="stSidebar"] [data-testid="stSelectbox"] button {
        color: var(--ink) !important;
    }
    [data-testid="stSidebar"] [data-testid="stSelectbox"] button svg {
        display: none;
    }
    [data-testid="stSidebar"] [data-testid="stSelectbox"] button::after {
        content: "▼";
        color: var(--ink) !important;
        display: block;
        font-size: .8rem;
        font-weight: 900;
        line-height: 1;
    }
    [data-testid="stSidebar"] [data-testid="stWidgetLabel"] svg,
    [data-testid="stSidebar"] [data-testid="stTooltipIcon"] svg {
        color: #f7f5ef !important;
        fill: #f7f5ef !important;
    }
    [data-testid="stSidebar"] [data-testid="stTooltipIcon"] button {
        background: transparent !important;
        border: 0 !important;
        border-radius: 50% !important;
        padding: 2px !important;
    }
    [data-testid="stMetric"] {
        background: var(--card);
        border: 1px solid var(--line);
        border-radius: 16px;
        padding: 18px 20px;
        box-shadow: 0 8px 26px rgba(27, 56, 47, 0.045);
    }
    [data-testid="stMetricLabel"] { color: var(--muted); }
    [data-testid="stMetricValue"] { color: var(--ink); letter-spacing: -0.035em; }
    [data-testid="stMetricDelta"] svg { display: none; }
    .hero {
        background:
          radial-gradient(circle at 85% 10%, rgba(215,243,106,.55), transparent 28%),
          linear-gradient(125deg, #173b31 0%, #285c49 100%);
        border-radius: 24px;
        color: #fffdf8;
        padding: 32px 36px;
        margin: 4px 0 22px 0;
        min-height: 160px;
    }
    .hero-kicker {
        color: var(--lime);
        font-size: .78rem;
        font-weight: 800;
        letter-spacing: .13em;
        text-transform: uppercase;
    }
    .hero h1 {
        color: #fffdf8;
        font-size: clamp(2.2rem, 5vw, 4.4rem);
        line-height: .96;
        letter-spacing: -.055em;
        margin: 13px 0 10px 0;
    }
    .hero p { color: #dce8df; max-width: 700px; margin: 0; font-size: 1.02rem; }
    .section-label {
        color: var(--muted);
        font-size: .76rem;
        font-weight: 800;
        letter-spacing: .12em;
        text-transform: uppercase;
        margin: 18px 0 9px;
    }
    .demo-note {
        background: #eef4d8;
        border: 1px solid #d5dfad;
        border-radius: 14px;
        color: #31452b;
        padding: 13px 16px;
        margin-bottom: 16px;
    }
    .load-note {
        background: var(--card);
        border: 1px solid var(--line);
        border-left: 5px solid var(--coral);
        border-radius: 14px;
        padding: 14px 18px;
        margin: 8px 0 16px;
    }
    .load-note strong { color: var(--ink); }
    .small-muted { color: var(--muted); font-size: .86rem; }
    div[data-testid="stPlotlyChart"] {
        background: var(--card);
        border: 1px solid var(--line);
        border-radius: 18px;
        padding: 6px;
        overflow: hidden;
    }
    @media (max-width: 700px) {
        .hero { padding: 25px 22px; border-radius: 18px; }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_resource
def get_store() -> ActivityStore:
    return ActivityStore()


def metric_delta(value: float) -> tuple[str, str]:
    if abs(value) < 0.5:
        return "No change vs prior 7 days", "off"
    return f"{value:+.0f}% vs prior 7 days", "normal"


def metric_card(
    label: str, value: str, delta: float, help_text: str | None = None
) -> None:
    delta_text, delta_color = metric_delta(delta)
    st.metric(
        label,
        value,
        delta_text,
        delta_color=delta_color,
        help=help_text,
    )


def load_status(ratio: float | None) -> tuple[str, str]:
    if ratio is None or pd.isna(ratio):
        return "Building a baseline", "Import a few more weeks to compare load."
    if ratio < 0.8:
        return "Recovery week", f"Load is {ratio:.2f}× your recent four-week average."
    if ratio <= 1.3:
        return "Consistent build", f"Load is {ratio:.2f}× your recent four-week average."
    return "Load stepped up", f"Load is {ratio:.2f}× your recent four-week average."


store = get_store()

with st.sidebar:
    st.markdown("## ◒ Stride Signal")
    st.caption("Your running history, kept local.")
    st.markdown("---")
    st.markdown("### Import activities")
    upload = st.file_uploader(
        "Garmin or Strava export",
        type=["zip", "csv", "json"],
        help=(
            "Upload Strava activities.csv (or its export ZIP), or Garmin "
            "summarizedActivities.json (or its export ZIP)."
        ),
    )
    if st.button("Import running data", width="stretch", disabled=upload is None):
        try:
            result = parse_export(upload.name, upload.getvalue())
            saved = store.upsert_activities(result.activities)
            st.session_state["import_notice"] = (
                f"Saved {saved} running activities from "
                f"{', '.join(sorted(result.sources)).title()}."
            )
            st.session_state["import_warnings"] = result.warnings
            st.rerun()
        except ValueError as exc:
            st.error(str(exc))

    st.markdown("---")
    st.markdown("### Analysis settings")
    max_hr_default = int(store.get_setting("max_heart_rate", "190"))
    max_heart_rate = st.number_input(
        "Maximum heart rate",
        min_value=120,
        max_value=230,
        value=max_hr_default,
        step=1,
        help="Used to estimate intensity zones and load.",
    )
    if max_heart_rate != max_hr_default:
        store.set_setting("max_heart_rate", str(max_heart_rate))

    time_window = st.selectbox(
        "History to show",
        options=[4, 8, 12, 26, 52],
        index=2,
        format_func=lambda value: f"Last {value} weeks",
    )

    st.markdown("---")
    saved_count = store.count()
    if saved_count:
        st.caption(f"{saved_count:,} activities saved in local SQLite")
    else:
        st.caption("Demo mode · no imports yet")
    with st.expander("Data controls"):
        st.caption("Deleting removes all imported activities from this device.")
        confirm_delete = st.checkbox("I understand")
        if st.button(
            "Delete imported data",
            disabled=not confirm_delete or saved_count == 0,
            width="stretch",
        ):
            store.clear()
            st.session_state["import_notice"] = "Imported data was deleted."
            st.rerun()

if "import_notice" in st.session_state:
    st.toast(st.session_state.pop("import_notice"), icon="✓")
for warning in st.session_state.pop("import_warnings", []):
    st.warning(warning)

stored_activities = store.list_activities()
is_demo = not stored_activities
activities = demo_activities() if is_demo else stored_activities
all_data = activity_frame(activities, int(max_heart_rate))

source_options = sorted(all_data["source"].dropna().unique().tolist())
selected_sources = source_options
if not is_demo and len(source_options) > 1:
    selected_sources = st.sidebar.multiselect(
        "Sources", source_options, default=source_options
    )
    all_data = all_data.loc[all_data["source"].isin(selected_sources)]

data = filter_recent(all_data, int(time_window))
weekly = weekly_summary(data)
metrics = window_metrics(all_data)

st.markdown(
    """
    <div class="hero">
      <div class="hero-kicker">Local running intelligence</div>
      <h1>Read the rhythm<br/>of your training.</h1>
      <p>Volume, intensity, and load from your own Garmin or Strava history—without sending it anywhere else.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

if is_demo:
    st.markdown(
        """
        <div class="demo-note">
          <strong>Exploring demo data.</strong> Import a Garmin or Strava export
          from the sidebar to replace this preview with your running history.
        </div>
        """,
        unsafe_allow_html=True,
    )

st.markdown(
    f'<div class="section-label">{metrics["label"]}</div>',
    unsafe_allow_html=True,
)
metric_columns = st.columns(4)
with metric_columns[0]:
    metric_card(
        "Distance",
        f'{metrics["distance"]:.1f} km',
        float(metrics["distance_delta"]),
    )
with metric_columns[1]:
    metric_card(
        "Runs",
        f'{int(metrics["runs"])}',
        float(metrics["runs_delta"]),
    )
with metric_columns[2]:
    metric_card(
        "Time on feet",
        f'{metrics["hours"]:.1f} hr',
        float(metrics["hours_delta"]),
    )
with metric_columns[3]:
    metric_card(
        "Estimated load",
        f'{metrics["load"]:.0f}',
        float(metrics["load_delta"]),
        "Minutes multiplied by an intensity weight based on average heart rate.",
    )

st.markdown('<div class="section-label">Training trend</div>', unsafe_allow_html=True)
trend_chart = make_subplots(specs=[[{"secondary_y": True}]])
trend_chart.add_trace(
    go.Bar(
        x=weekly["week"],
        y=weekly["distance_km"],
        name="Distance",
        marker_color="#214f3f",
        hoverinfo="skip",
    ),
    secondary_y=False,
)
trend_chart.add_trace(
    go.Scatter(
        x=weekly["week"],
        y=weekly["training_load"],
        name="Estimated load",
        mode="lines+markers",
        line={"color": "#e9785d", "width": 3},
        marker={"size": 7, "color": "#fffdf8", "line": {"color": "#e9785d", "width": 2}},
        hoverinfo="skip",
    ),
    secondary_y=True,
)
trend_chart.update_layout(
    height=390,
    margin={"l": 22, "r": 22, "t": 24, "b": 42},
    paper_bgcolor="#fffdf8",
    plot_bgcolor="#fffdf8",
    font={"color": "#52625c"},
    hovermode=False,
    legend={"orientation": "h", "y": 1.12, "x": 0},
    bargap=0.28,
)
trend_chart.update_xaxes(
    showgrid=False,
    tickmode="array",
    tickvals=weekly["week"],
    ticktext=weekly["week"].dt.strftime("%d %b"),
)
trend_chart.update_yaxes(
    title_text="Distance (km)", gridcolor="#ecece5", secondary_y=False
)
trend_chart.update_yaxes(
    title_text="Load", showgrid=False, rangemode="tozero", secondary_y=True
)
st.plotly_chart(
    trend_chart,
    width="stretch",
    config={"displayModeBar": False, "staticPlot": True},
)

latest_ratio = None
if not weekly.empty and not weekly["load_ratio"].dropna().empty:
    latest_ratio = float(weekly["load_ratio"].dropna().iloc[-1])
status, status_detail = load_status(latest_ratio)
st.markdown(
    f"""
    <div class="load-note">
      <strong>{status}</strong><br/>
      <span class="small-muted">{status_detail} This is a training pattern,
      not an injury or medical assessment.</span>
    </div>
    """,
    unsafe_allow_html=True,
)

left, right = st.columns([1.05, 1.45])
with left:
    st.markdown(
        '<div class="section-label">Intensity distribution</div>',
        unsafe_allow_html=True,
    )
    intensity = (
        data.groupby("intensity_zone", observed=True)["duration_min"]
        .sum()
        .reindex(ZONE_LABELS + ["No HR data"])
        .dropna()
        .reset_index()
    )
    intensity["hours"] = intensity["duration_min"] / 60
    zone_colors = ["#b8d9c8", "#72b594", "#d7f36a", "#f0ac70", "#e9785d", "#b8bdb9"]
    intensity_chart = go.Figure(
        go.Bar(
            x=intensity["hours"],
            y=intensity["intensity_zone"],
            orientation="h",
            marker_color=zone_colors[: len(intensity)],
            text=intensity["hours"].map(lambda value: f"{value:.1f} h"),
            textposition="auto",
            hovertemplate="%{y}<br>%{x:.1f} hours<extra></extra>",
        )
    )
    intensity_chart.update_layout(
        height=330,
        margin={"l": 12, "r": 18, "t": 16, "b": 22},
        paper_bgcolor="#fffdf8",
        plot_bgcolor="#fffdf8",
        showlegend=False,
        xaxis={"showgrid": True, "gridcolor": "#ecece5", "title": "Hours"},
        yaxis={"autorange": "reversed", "title": ""},
        font={"color": "#52625c"},
    )
    st.plotly_chart(
        intensity_chart, width="stretch", config={"displayModeBar": False}
    )

with right:
    st.markdown(
        '<div class="section-label">Recent activities</div>',
        unsafe_allow_html=True,
    )
    recent = data.sort_values("start_time", ascending=False).head(6).copy()
    recent["Date"] = recent["start_time"].dt.strftime("%a, %d %b")
    recent["Run"] = recent["name"]
    recent["Distance"] = recent["distance_km"].map(lambda value: f"{value:.1f} km")
    recent["Pace"] = recent["pace_min_km"].map(format_pace)
    recent["Avg HR"] = recent["average_hr"].map(
        lambda value: "—" if pd.isna(value) else f"{value:.0f} bpm"
    )
    recent["Load"] = recent["training_load"].map(lambda value: f"{value:.0f}")
    st.dataframe(
        recent[["Date", "Run", "Distance", "Pace", "Avg HR", "Load"]],
        hide_index=True,
        width="stretch",
        height=35 * (len(recent) + 1) + 4,
    )

with st.expander("How estimated load works"):
    st.markdown(
        """
        **Estimated load = moving minutes × intensity weight.** Intensity is
        derived from average heart rate as a percentage of the maximum heart
        rate in the sidebar. Zones receive weights from 1 (easy) to 5 (hard).
        Runs without heart-rate data use weight 1.

        This intentionally transparent score makes Garmin and Strava exports
        comparable. It is useful for spotting changes in training—not for
        diagnosis, injury prediction, or medical decisions.
        """
    )

st.caption(
    "Stride Signal · Local-first analysis · Imported data stays in .data/running_analysis.db"
)
