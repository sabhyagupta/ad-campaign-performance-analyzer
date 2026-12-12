from __future__ import annotations

import hashlib
from io import BytesIO
from pathlib import Path
from typing import Any

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots


st.set_page_config(
    page_title="Ad Campaign Performance Analyzer",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

BASE_DIR = Path(__file__).resolve().parent
ASSIGNMENT_DATA = BASE_DIR / "social_media_advertising_sample.csv"
ALTERNATE_DATA = BASE_DIR / "Adcampainge_dashboard.csv"
CHANNELS = ["Facebook", "Instagram", "Pinterest", "Twitter"]
CHANNEL_COLORS = {
    "Facebook": "#4267B2",
    "Instagram": "#C13584",
    "Pinterest": "#BD081C",
    "Twitter": "#1D9BF0",
}


st.markdown(
    """
    <style>
      .stApp { background: #f6f8fb; }
      [data-testid="stHeader"] { background: rgba(246,248,251,.92); }
      .block-container { padding-top: 1.7rem; padding-bottom: 3rem; max-width: 1500px; }
      [data-testid="stMetric"] {
        background: #fff; border: 1px solid #e5eaf1; border-radius: 14px;
        padding: 15px 17px; box-shadow: 0 2px 8px rgba(25,42,70,.035);
      }
      [data-testid="stMetricLabel"] { color: #65738a; }
      div[data-testid="stPlotlyChart"] { background: #fff; border: 1px solid #e5eaf1; border-radius: 14px; padding: 8px; }
      .eyebrow { color: #62718a; font-size: .8rem; font-weight: 700; letter-spacing: .1em; text-transform: uppercase; }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner=False)
def load_data(file_bytes: bytes) -> pd.DataFrame:
    """Read CSV bytes once per unique file and return the source table."""
    return pd.read_csv(BytesIO(file_bytes))


def _column_map(raw: pd.DataFrame) -> dict[str, str]:
    return {str(column).strip().casefold(): column for column in raw.columns}


def _numeric(values: pd.Series) -> pd.Series:
    text = values.astype("string").str.strip()
    text = text.str.replace(r"[$,%]", "", regex=True).str.replace(",", "", regex=False)
    return pd.to_numeric(text, errors="coerce")


def clean_data(raw: pd.DataFrame) -> tuple[pd.DataFrame, str, int]:
    """Normalize the assignment CSV or the earlier optional dashboard dataset."""
    columns = _column_map(raw)
    if "acquisition_cost" in columns and "campaign_id" in columns:
        profile = "assignment"
        aliases = {
            "Campaign_ID": "campaign_id",
            "Target_Audience": "target_audience",
            "Campaign_Goal": "campaign_goal",
            "Duration": "duration",
            "Channel_Used": "channel_used",
            "Conversion_Rate": "conversion_rate",
            "Acquisition_Cost": "acquisition_cost",
            "ROI": "roi",
            "Location": "location",
            "Language": "language",
            "Clicks": "clicks",
            "Impressions": "impressions",
            "Engagement_Score": "engagement_score",
            "Customer_Segment": "customer_segment",
            "Date": "date",
            "Company": "company",
        }
        missing = [name for name, key in aliases.items() if key not in columns]
        if missing:
            raise ValueError("Missing assignment dataset columns: " + ", ".join(missing))
        df = pd.DataFrame({name: raw[columns[key]] for name, key in aliases.items()})
        df["Spend"] = _numeric(df["Acquisition_Cost"])
        duration = df["Duration"].astype("string").str.extract(r"(\d+)", expand=False)
        df["Duration_Days"] = pd.to_numeric(duration, errors="coerce")
        raw_rate = df["Conversion_Rate"].astype("string").str.strip()
        rate = _numeric(raw_rate)
        percent_strings = raw_rate.str.contains("%", regex=False, na=False)
        df["Conversion_Rate"] = (rate / 100).where(percent_strings | rate.gt(1), rate)
        df["Clicks"] = _numeric(df["Clicks"])
        df["Impressions"] = _numeric(df["Impressions"])
        df["ROI_Pct"] = _numeric(df["ROI"])
        df["Conversions"] = (df["Clicks"] * df["Conversion_Rate"]).round()
        df["Revenue"] = pd.NA
    elif "campaign" in columns and "spend" in columns and "conversions" in columns:
        profile = "alternate"
        def pick(name: str, default: Any = pd.NA, *candidates: str) -> pd.Series:
            for candidate in (name, *candidates):
                if candidate.casefold() in columns:
                    return raw[columns[candidate.casefold()]]
            return pd.Series([default] * len(raw), index=raw.index)

        df = pd.DataFrame(
            {
                "Campaign_ID": pick("campaign"),
                "Target_Audience": pick("audience"),
                "Campaign_Goal": pick("goal"),
                "Duration": pd.NA,
                "Channel_Used": pick("channel"),
                "Conversion_Rate": pd.NA,
                "Acquisition_Cost": pick("spend"),
                "ROI": pick("roi"),
                "Location": pd.NA,
                "Language": pd.NA,
                "Clicks": pick("clicks"),
                "Impressions": pick("impressions"),
                "Engagement_Score": pd.NA,
                "Customer_Segment": pick("customer_segment", "Not provided"),
                "Date": pick("date"),
                "Company": pick("company", "Not provided"),
                "Conversions": pick("conversions"),
                "Spend": pick("spend"),
                "ROI_Pct": pick("roi"),
                "Revenue": pick("revenue"),
            }
        )
        df["Spend"] = _numeric(df["Spend"])
        df["Clicks"] = _numeric(df["Clicks"])
        df["Impressions"] = _numeric(df["Impressions"])
        df["Conversions"] = _numeric(df["Conversions"])
        # The earlier dashboard-ready file stores ROI as a decimal ratio.
        df["ROI_Pct"] = _numeric(df["ROI_Pct"]) * 100
        if df["Revenue"].notna().any():
            df["Revenue"] = _numeric(df["Revenue"])
        df["Conversion_Rate"] = df["Conversions"].div(df["Clicks"].where(df["Clicks"].ne(0)))
        df["Duration_Days"] = pd.NA
    else:
        raise ValueError(
            "Unrecognized CSV layout. Use the assignment dataset columns or the earlier dashboard CSV format."
        )

    df["Date"] = pd.to_datetime(df["Date"], errors="coerce", format="mixed")
    for column in ["Campaign_ID", "Target_Audience", "Campaign_Goal", "Channel_Used", "Customer_Segment", "Company"]:
        df[column] = df[column].astype("string").str.strip()
    df["Customer_Segment"] = df["Customer_Segment"].fillna("Not provided").replace("", "Not provided")
    df["Channel_Used"] = df["Channel_Used"].str.casefold().map(
        {channel.casefold(): channel for channel in CHANNELS}
    ).astype("string")

    required_numeric = ["Spend", "Clicks", "Impressions", "Conversions", "ROI_Pct"]
    for column in required_numeric:
        df[column] = pd.to_numeric(df[column], errors="coerce")
    invalid = df["Date"].isna() | df["Channel_Used"].isna()
    invalid |= df[required_numeric].isna().any(axis=1)
    invalid |= df[["Campaign_ID", "Campaign_Goal"]].isna().any(axis=1)
    invalid |= df["Spend"].lt(0) | df[["Clicks", "Impressions", "Conversions"]].lt(0).any(axis=1)
    dropped = int(invalid.sum())
    df = df.loc[~invalid].copy()
    if df.empty:
        raise ValueError("No usable campaign rows remain after cleaning. Check the dates and numeric fields.")
    df["CTR_Pct"] = df["Clicks"].div(df["Impressions"].where(df["Impressions"].ne(0))).mul(100)
    return df, profile, dropped


def fmt_currency(value: float) -> str:
    return "—" if pd.isna(value) else f"${value:,.2f}"


def fmt_num(value: float | int) -> str:
    return "—" if pd.isna(value) else f"{value:,.0f}"


def fmt_pct(value: float) -> str:
    return "—" if pd.isna(value) else f"{value:.2f}%"


def compute_metrics(df: pd.DataFrame) -> dict[str, float]:
    spend = float(df["Spend"].sum()) if not df.empty else 0.0
    clicks = float(df["Clicks"].sum()) if not df.empty else 0.0
    impressions = float(df["Impressions"].sum()) if not df.empty else 0.0
    conversions = float(df["Conversions"].sum()) if not df.empty else 0.0
    return {
        "total_spend": spend,
        "total_clicks": clicks,
        "total_impressions": impressions,
        "total_conversions": conversions,
        "ctr": (clicks / impressions * 100) if impressions else float("nan"),
        "cpc": (spend / clicks) if clicks else float("nan"),
        "cvr": (float(df["Conversion_Rate"].mean()) * 100) if df["Conversion_Rate"].notna().any() else float("nan"),
        "cpa": (spend / conversions) if conversions else float("nan"),
        "avg_roi": float(df["ROI_Pct"].mean()) if not df.empty else float("nan"),
    }


def compute_platform_metrics(df: pd.DataFrame) -> pd.DataFrame:
    records = []
    for channel, group in df.groupby("Channel_Used", dropna=False):
        metrics = compute_metrics(group)
        records.append({"Channel": channel, **metrics})
    return pd.DataFrame(records).sort_values("Channel")


def render_sidebar(df: pd.DataFrame, source_id: str) -> dict[str, Any]:
    min_date = df["Date"].min().date()
    max_date = df["Date"].max().date()
    defaults = {
        "date_filter": (min_date, max_date),
        "channel_filter": sorted(df["Channel_Used"].dropna().unique().tolist()),
        "goal_filter": sorted(df["Campaign_Goal"].dropna().unique().tolist()),
        "segment_filter": sorted(df["Customer_Segment"].dropna().unique().tolist()),
    }
    if st.session_state.get("_filter_source") != source_id:
        for key, value in defaults.items():
            st.session_state[key] = value
        st.session_state["_filter_source"] = source_id

    st.sidebar.markdown("<div class='eyebrow'>Global filters</div>", unsafe_allow_html=True)
    if st.sidebar.button("Reset Filters", use_container_width=True):
        for key, value in defaults.items():
            st.session_state[key] = value
        st.rerun()

    date_range = st.sidebar.date_input(
        "Date range",
        min_value=min_date,
        max_value=max_date,
        key="date_filter",
    )
    selected_channels = st.sidebar.multiselect(
        "Channel", CHANNELS, key="channel_filter"
    )
    selected_goals = st.sidebar.multiselect(
        "Campaign goal", defaults["goal_filter"], key="goal_filter"
    )
    selected_segments = st.sidebar.multiselect(
        "Customer segment", defaults["segment_filter"], key="segment_filter"
    )
    return {
        "date_range": date_range,
        "channels": selected_channels,
        "goals": selected_goals,
        "segments": selected_segments,
    }


def apply_filters(df: pd.DataFrame, filters: dict[str, Any]) -> pd.DataFrame:
    result = df.copy()
    date_range = filters["date_range"]
    if isinstance(date_range, (tuple, list)):
        if len(date_range) == 2:
            start, end = date_range
            result = result.loc[result["Date"].dt.date.between(start, end)]
        elif len(date_range) == 1:
            result = result.loc[result["Date"].dt.date.eq(date_range[0])]
    elif date_range:
        result = result.loc[result["Date"].dt.date.eq(date_range)]
    result = result.loc[
        result["Channel_Used"].isin(filters["channels"])
        & result["Campaign_Goal"].isin(filters["goals"])
        & result["Customer_Segment"].isin(filters["segments"])
    ]
    return result


def _time_series(df: pd.DataFrame, metric: str, use_weekly: bool) -> pd.DataFrame:
    data = df[["Date", metric]].dropna().copy()
    if data.empty:
        return pd.DataFrame(columns=["Date", metric])
    if use_weekly:
        data["Date"] = data["Date"].dt.to_period("W").dt.start_time
    agg = "mean" if metric == "ROI_Pct" else "sum"
    return data.groupby("Date", as_index=False)[metric].agg(agg).sort_values("Date")


def _use_weekly(df: pd.DataFrame) -> bool:
    return (df["Date"].max() - df["Date"].min()).days > 90


def _empty_tab(df: pd.DataFrame) -> bool:
    if df.empty:
        st.info("No data for selected filters. Widen the date range or select more options in the sidebar.")
        return True
    return False


def render_tab_overview(df: pd.DataFrame) -> None:
    if _empty_tab(df):
        return
    metrics = compute_metrics(df)
    cards = st.columns(5)
    cards[0].metric("Total Spend", fmt_currency(metrics["total_spend"]))
    cards[1].metric("Total Conversions", fmt_num(metrics["total_conversions"]))
    cards[2].metric("Avg CTR", fmt_pct(metrics["ctr"]))
    cards[3].metric("Avg CPC", fmt_currency(metrics["cpc"]))
    cards[4].metric("Avg ROI", fmt_pct(metrics["avg_roi"]), help="Average of the dataset's ROI values, shown with the percent unit used in the project brief.")

    st.subheader("Spend and conversions over time")
    weekly = _use_weekly(df)
    spend_series = _time_series(df, "Spend", weekly)
    conversion_series = _time_series(df, "Conversions", weekly)
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(
        go.Scatter(x=spend_series["Date"], y=spend_series["Spend"], name="Spend", mode="lines+markers", line={"color": "#4267B2", "width": 3}),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(x=conversion_series["Date"], y=conversion_series["Conversions"], name="Conversions", mode="lines+markers", line={"color": "#19A889", "width": 3}),
        secondary_y=True,
    )
    fig.update_layout(legend={"orientation": "h", "y": 1.12}, margin={"l": 28, "r": 30, "t": 30, "b": 20}, hovermode="x unified")
    fig.update_xaxes(title_text="Week" if weekly else "Date")
    fig.update_yaxes(title_text="Spend ($)", secondary_y=False, tickprefix="$", separatethousands=True)
    fig.update_yaxes(title_text="Conversions", secondary_y=True, separatethousands=True)
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

    st.subheader("Top 5 campaigns by ROI")
    top = df.nlargest(5, "ROI_Pct")[["Campaign_ID", "Company", "Channel_Used", "Campaign_Goal", "ROI_Pct", "Spend", "Conversions"]].copy()
    top = top.rename(columns={"Campaign_ID": "Campaign", "Channel_Used": "Channel", "Campaign_Goal": "Goal", "ROI_Pct": "ROI", "Spend": "Spend ($)"})
    top["ROI"] = top["ROI"].map(fmt_pct)
    top["Spend ($)"] = top["Spend ($)"].map(fmt_currency)
    top["Conversions"] = top["Conversions"].map(fmt_num)
    st.dataframe(top, hide_index=True, use_container_width=True)


def render_tab_platform(df: pd.DataFrame) -> None:
    if _empty_tab(df):
        return
    summary = compute_platform_metrics(df)
    st.subheader("Platform comparison")
    fig = make_subplots(rows=1, cols=3, subplot_titles=("Spend", "Conversions", "Average ROI"), horizontal_spacing=0.1)
    measures = [("total_spend", "Spend", "$", ".2f"), ("total_conversions", "Conversions", "", ",.0f"), ("avg_roi", "ROI", "", ".2f")]
    for col, (metric, label, prefix, number_format) in enumerate(measures, start=1):
        fig.add_trace(
            go.Bar(
                x=summary["Channel"],
                y=summary[metric],
                name=label,
                marker_color=[CHANNEL_COLORS.get(channel, "#64748b") for channel in summary["Channel"]],
                text=[(f"${value:,.2f}" if prefix else (f"{value:,.0f}" if label == "Conversions" else f"{value:.2f}%")) for value in summary[metric]],
                textposition="outside",
                cliponaxis=False,
                showlegend=False,
            ),
            row=1,
            col=col,
        )
        fig.update_yaxes(title_text=label + (" ($)" if prefix else (" (%)" if label == "ROI" else "")), row=1, col=col, separatethousands=True)
    fig.update_layout(height=420, margin={"l": 24, "r": 24, "t": 60, "b": 20})
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

    st.subheader("Platform metrics")
    display = summary[["Channel", "total_spend", "total_clicks", "total_impressions", "total_conversions", "ctr", "cpc", "cvr", "cpa", "avg_roi"]].copy()
    display.columns = ["Channel", "Spend", "Clicks", "Impressions", "Conversions", "CTR", "CPC", "CVR", "CPA", "Avg ROI"]
    for column in ["Spend", "CPC", "CPA"]:
        display[column] = display[column].map(fmt_currency)
    for column in ["Clicks", "Impressions", "Conversions"]:
        display[column] = display[column].map(fmt_num)
    for column in ["CTR", "CVR", "Avg ROI"]:
        display[column] = display[column].map(fmt_pct)
    st.dataframe(display, hide_index=True, use_container_width=True)


def render_tab_campaigns(df: pd.DataFrame) -> None:
    if _empty_tab(df):
        return
    st.subheader("Campaign performance")
    query = st.text_input("Search campaigns", placeholder="Search campaign, company, channel, goal, or segment")
    campaign_view = df.copy()
    if query.strip():
        searchable = ["Campaign_ID", "Company", "Channel_Used", "Campaign_Goal", "Target_Audience", "Customer_Segment"]
        mask = campaign_view[searchable].fillna("").astype(str).apply(lambda col: col.str.contains(query, case=False, regex=False)).any(axis=1)
        campaign_view = campaign_view.loc[mask]
    if campaign_view.empty:
        st.info("No campaigns match that search. Try another term.")
    else:
        table = campaign_view[["Campaign_ID", "Company", "Channel_Used", "Campaign_Goal", "Spend", "Clicks", "Impressions", "Conversions", "CTR_Pct", "ROI_Pct"]].copy()
        table = table.rename(columns={"Campaign_ID": "Campaign", "Channel_Used": "Channel", "Campaign_Goal": "Goal", "Spend": "Spend ($)", "CTR_Pct": "CTR", "ROI_Pct": "ROI"})
        for column in ["Spend ($)"]:
            table[column] = table[column].map(fmt_currency)
        for column in ["Clicks", "Impressions", "Conversions"]:
            table[column] = table[column].map(fmt_num)
        for column in ["CTR", "ROI"]:
            table[column] = table[column].map(fmt_pct)
        st.caption("Click a column heading to sort the campaign table.")
        st.dataframe(table, hide_index=True, use_container_width=True)

    st.subheader("Campaign funnel")
    clicks = float(df["Clicks"].sum())
    impressions = float(df["Impressions"].sum())
    conversions = float(df["Conversions"].sum())
    click_rate = (clicks / impressions * 100) if impressions else 0
    conversion_rate = (conversions / clicks * 100) if clicks else 0
    funnel = go.Figure(
        go.Bar(
            x=[impressions, clicks, conversions],
            y=["Impressions", "Clicks", "Conversions"],
            orientation="h",
            marker_color=["#4267B2", "#19A889", "#F59E0B"],
            text=[f"{impressions:,.0f}", f"{clicks:,.0f} ({click_rate:.2f}% of impressions)", f"{conversions:,.0f} ({conversion_rate:.2f}% of clicks)"],
            textposition="outside",
            cliponaxis=False,
            hovertemplate="%{y}: %{x:,.0f}<extra></extra>",
        )
    )
    funnel.update_layout(height=330, margin={"l": 42, "r": 190, "t": 18, "b": 20}, showlegend=False)
    funnel.update_xaxes(title_text="Count", separatethousands=True)
    funnel.update_yaxes(autorange="reversed")
    st.plotly_chart(funnel, use_container_width=True, config={"displayModeBar": False})


def render_tab_trends(df: pd.DataFrame) -> None:
    if _empty_tab(df):
        return
    controls = st.columns([1, 2])
    metric_label = controls[0].selectbox("Metric", ["Spend", "Clicks", "Conversions", "ROI"], key="trend_metric")
    metric_column = {"Spend": "Spend", "Clicks": "Clicks", "Conversions": "Conversions", "ROI": "ROI_Pct"}[metric_label]
    weekly = _use_weekly(df)
    trend = _time_series(df, metric_column, weekly)
    fig = go.Figure(
        go.Scatter(x=trend["Date"], y=trend[metric_column], mode="lines+markers", line={"color": "#4267B2", "width": 3}, name=metric_label)
    )
    fig.update_layout(margin={"l": 30, "r": 24, "t": 30, "b": 20}, hovermode="x unified")
    fig.update_xaxes(title_text="Week" if weekly else "Date")
    fig.update_yaxes(title_text="Spend ($)" if metric_label == "Spend" else ("ROI (%)" if metric_label == "ROI" else metric_label), separatethousands=True)
    if metric_label == "Spend":
        fig.update_yaxes(tickprefix="$", tickformat=",.2f")
    elif metric_label == "ROI":
        fig.update_yaxes(ticksuffix="%", tickformat=".2f")
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
    st.caption("Values are grouped by week for date ranges over 90 days, and by day otherwise. ROI is averaged; other metrics are summed.")


st.markdown("<div class='eyebrow'>Marketing analytics</div>", unsafe_allow_html=True)
st.title("Ad Campaign Performance Analyzer")
st.write("See which campaigns and social platforms are delivering results. Filter once and explore the same data across every tab.")

with st.sidebar:
    st.markdown("<div class='eyebrow'>Data source</div>", unsafe_allow_html=True)
    source_choice = st.selectbox(
        "Choose a dataset",
        ["Assignment dataset (recommended)", "Earlier supplied dataset (alternate)", "Upload a CSV"],
        key="source_choice",
    )
    uploaded = None
    if source_choice == "Upload a CSV":
        uploaded = st.file_uploader("Campaign CSV", type=["csv"])
    st.caption("Expected columns are cleaned automatically. Assignment data derives conversions from clicks × conversion rate.")

if source_choice == "Assignment dataset (recommended)":
    if not ASSIGNMENT_DATA.exists():
        st.error("The bundled assignment dataset is missing.")
        st.stop()
    file_bytes = ASSIGNMENT_DATA.read_bytes()
    source_label = ASSIGNMENT_DATA.name
elif source_choice == "Earlier supplied dataset (alternate)":
    if not ALTERNATE_DATA.exists():
        st.error("The alternate dataset is missing.")
        st.stop()
    file_bytes = ALTERNATE_DATA.read_bytes()
    source_label = ALTERNATE_DATA.name
else:
    if uploaded is None:
        st.info("Upload the assignment CSV or choose one of the included datasets in the sidebar.")
        st.stop()
    file_bytes = uploaded.getvalue()
    source_label = uploaded.name

try:
    source_df = load_data(file_bytes)
    cleaned, data_profile, dropped_rows = clean_data(source_df)
except Exception as exc:
    st.error(f"Could not load this campaign dataset: {exc}")
    st.stop()

if dropped_rows:
    st.warning(f"Skipped {dropped_rows} invalid row(s) while cleaning the dataset.")
if data_profile == "alternate":
    st.info("Using the earlier dataset. Its audience labels are synthetic, and customer segment is not present in that source.")

source_id = hashlib.sha1(file_bytes).hexdigest()
filters = render_sidebar(cleaned, source_id)
filtered = apply_filters(cleaned, filters)

overview_tab, platform_tab, campaigns_tab, trends_tab = st.tabs(
    ["Overview", "Platform Performance", "Campaign Deep-Dive", "Trends Over Time"]
)
with overview_tab:
    render_tab_overview(filtered)
with platform_tab:
    render_tab_platform(filtered)
with campaigns_tab:
    render_tab_campaigns(filtered)
with trends_tab:
    render_tab_trends(filtered)
