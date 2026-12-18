"""Streamlit application for AI-49: Weather Report & Farm Advisory."""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from ai_service import (
    AIServiceError,
    generate_daywise_advisories,
    generate_weekly_summary,
    get_groq_config,
    list_available_chat_models,
    translate_report,
)
from weather_logic import (
    HEAT_THRESHOLD_C,
    HEAVY_RAIN_THRESHOLD_MM,
    add_weather_flags,
    compute_range_kpis,
    compute_weekly_summary,
    filter_weather_data,
    find_missing_calendar_dates,
    load_and_validate_csv,
)

BASE_DIR = Path(__file__).resolve().parent


def resolve_sample_csv_path(base_dir: Path = BASE_DIR) -> Path:
    """Resolve bundled weather_daily.csv relative to app.py, independent of cwd."""
    candidates = [
        base_dir / "data" / "weather_daily.csv",
        base_dir / "weather_daily.csv",
        base_dir / "4-Mini-Project" / "AI-49-Weather-Farm-Advisory" / "data" / "weather_daily.csv",
        base_dir / "AI_WEATHER_PROJECT" / "data" / "weather_daily.csv",
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return candidates[0]


SAMPLE_CSV_PATH = resolve_sample_csv_path()

REGIONAL_LANGUAGES = [
    "Tamil",
    "Hindi",
    "Telugu",
    "Marathi",
    "Kannada",
    "Bengali",
    "Gujarati",
    "Punjabi",
]


def _build_temperature_chart(flagged_df: pd.DataFrame) -> alt.Chart:
    """Create a temperature line chart with >40 °C heat-flagged day markers."""
    plot_df = flagged_df.copy()
    plot_df["date_str"] = plot_df["date"].dt.strftime("%Y-%m-%d")

    melted = plot_df.melt(
        id_vars=["date", "date_str", "heat_flag", "flag_label"],
        value_vars=["temp_max_c", "temp_min_c"],
        var_name="metric",
        value_name="temperature_c",
    ).dropna(subset=["temperature_c"])

    melted["metric"] = melted["metric"].replace(
        {"temp_max_c": "Max Temp (°C)", "temp_min_c": "Min Temp (°C)"}
    )

    lines = (
        alt.Chart(melted)
        .mark_line(point=True)
        .encode(
            x=alt.X("date:T", title="Date"),
            y=alt.Y("temperature_c:Q", title="Temperature (°C)"),
            color=alt.Color(
                "metric:N",
                title="Reading",
                scale=alt.Scale(
                    domain=["Max Temp (°C)", "Min Temp (°C)"],
                    range=["#e6550d", "#3182bd"],
                ),
            ),
            tooltip=["date_str:N", "metric:N", "temperature_c:Q", "flag_label:N"],
        )
    )

    threshold_rule = (
        alt.Chart(pd.DataFrame({"threshold": [HEAT_THRESHOLD_C]}))
        .mark_rule(color="#d62728", strokeDash=[6, 4], size=2)
        .encode(y="threshold:Q")
    )

    heat_points_df = plot_df[plot_df["heat_flag"]].dropna(subset=["temp_max_c"])
    heat_points = (
        alt.Chart(heat_points_df)
        .mark_point(color="#d62728", size=140, shape="diamond", filled=True)
        .encode(
            x="date:T",
            y="temp_max_c:Q",
            tooltip=[
                alt.Tooltip("date_str:N", title="Date"),
                alt.Tooltip("temp_max_c:Q", title="Max Temp (°C)"),
                alt.Tooltip("flag_label:N", title="Flag"),
            ],
        )
    )

    return (
        (lines + threshold_rule + heat_points)
        .properties(height=320, title="Daily Temperature with Heat Flag (>40 °C)")
        .interactive()
    )


def _build_rainfall_chart(flagged_df: pd.DataFrame) -> alt.Chart:
    """Create a rainfall bar chart highlighting >64.5 mm heavy rain days."""
    plot_df = flagged_df.dropna(subset=["rain_mm"]).copy()
    plot_df["date_str"] = plot_df["date"].dt.strftime("%Y-%m-%d")
    plot_df["rain_status"] = plot_df["heavy_rain_flag"].map(
        {True: "Heavy Rain (>64.5 mm)", False: "Normal Rain"}
    )

    bars = (
        alt.Chart(plot_df)
        .mark_bar()
        .encode(
            x=alt.X("date:T", title="Date"),
            y=alt.Y("rain_mm:Q", title="Rainfall (mm)"),
            color=alt.Color(
                "rain_status:N",
                title="Status",
                scale=alt.Scale(
                    domain=["Normal Rain", "Heavy Rain (>64.5 mm)"],
                    range=["#1f77b4", "#d62728"],
                ),
            ),
            tooltip=[
                alt.Tooltip("date_str:N", title="Date"),
                alt.Tooltip("rain_mm:Q", title="Rainfall (mm)"),
                alt.Tooltip("flag_label:N", title="Flag"),
            ],
        )
    )

    threshold_rule = (
        alt.Chart(pd.DataFrame({"threshold": [HEAVY_RAIN_THRESHOLD_MM]}))
        .mark_rule(color="#d62728", strokeDash=[6, 4], size=2)
        .encode(y="threshold:Q")
    )

    return (
        (bars + threshold_rule)
        .properties(height=320, title="Daily Rainfall with Heavy Rain Flag (>64.5 mm)")
        .interactive()
    )


def main() -> None:
    st.set_page_config(
        page_title="Weather Report & Farm Advisory",
        page_icon="🌦️",
        layout="wide",
    )

    st.title("🌦️ Weather Report & Farm Advisory")
    st.caption("Mini-Project AI-49 · Powered by Pandas, Streamlit & Groq API")

    # Responsible AI disclosure banner
    st.info(
        "**Historical Data Notice:** This tool summarizes **historical uploaded weather readings** "
        "and is **not an official weather forecast**. Advisories do not predict future weather "
        "and never recommend specific chemical products."
    )

    api_key, configured_model = get_groq_config()

    with st.sidebar:
        st.header("Configuration")
        available_models = list_available_chat_models(api_key)
        default_idx = (
            available_models.index(configured_model)
            if configured_model in available_models
            else 0
        )
        model_name = st.selectbox(
            "Groq Model",
            options=available_models,
            index=default_idx,
            help="Fetched from your Groq account; enable blocked models in Groq Console -> Settings -> Limits.",
        )
        if api_key:
            st.success("Groq API Key: Configured")
        else:
            st.warning(
                "Groq API Key not found. Add `GROQ_API_KEY` to `.env` or Streamlit Secrets "
                "to enable AI summaries, advisories, and translations."
            )

        st.markdown("---")
        st.markdown("**Thresholds (Pandas)**")
        st.write(f"- Heavy Rain Flag: `> {HEAVY_RAIN_THRESHOLD_MM} mm`")
        st.write(f"- Extreme Heat Flag: `> {HEAT_THRESHOLD_C} °C`")

    # Step 1: CSV Upload & Sample Data Option
    st.subheader("1. Upload Weather Dataset (CSV)")
    col_up, col_sample = st.columns([3, 1])
    with col_up:
        uploaded_file = st.file_uploader(
            "Upload weather CSV (`date, location, temp_max_c, temp_min_c, rain_mm, humidity_pct, wind_kmph`)",
            type=["csv"],
        )
    with col_sample:
        sample_available = SAMPLE_CSV_PATH.is_file()
        use_sample = st.checkbox(
            "Use sample dataset",
            value=(uploaded_file is None and sample_available),
            disabled=not sample_available,
            help="Loads data/weather_daily.csv when no custom CSV is uploaded.",
        )

    if uploaded_file is not None:
        data_source = uploaded_file
    elif use_sample and sample_available:
        data_source = SAMPLE_CSV_PATH
    else:
        data_source = None

    if data_source is None:
        if not sample_available:
            st.warning(
                f"Bundled sample CSV was not found at `{SAMPLE_CSV_PATH}`. "
                "Please upload a weather CSV file above, or ensure `data/weather_daily.csv` is committed alongside `app.py`."
            )
        else:
            st.info("Please upload a weather CSV file or check **Use sample dataset** to begin.")
        return

    df, load_warning = load_and_validate_csv(data_source)
    if df is None:
        st.error(load_warning or "Failed to load CSV.")
        return

    if load_warning:
        st.warning(load_warning)

    st.success(
        f"Loaded **{len(df)}** valid weather rows across **{df['location'].nunique()}** location(s)."
    )
    with st.expander("Preview Uploaded Data (`st.dataframe`)", expanded=False):
        st.dataframe(df, width="stretch", height=250)

    # Step 2: Location and Date Range Filter
    st.subheader("2. Select Location & Date Range")
    locations = sorted(df["location"].unique().tolist())
    col_loc, col_dates = st.columns([1, 2])
    with col_loc:
        selected_location = st.selectbox("Location", locations)

    loc_df = df[df["location"] == selected_location]
    min_date = loc_df["date"].min().date()
    max_date = loc_df["date"].max().date()
    default_start = max(min_date, max_date - timedelta(days=6))

    with col_dates:
        date_selection = st.date_input(
            "Date Range (Historical Readings)",
            value=(default_start, max_date),
            min_value=min_date,
            max_value=max_date,
        )

    if isinstance(date_selection, tuple) and len(date_selection) == 2:
        start_date, end_date = date_selection
    elif isinstance(date_selection, tuple) and len(date_selection) == 1:
        start_date = end_date = date_selection[0]
    else:
        start_date = end_date = date_selection  # type: ignore[assignment]

    if start_date > end_date:
        st.error("Start date cannot be after end date.")
        return

    filtered_df = filter_weather_data(df, selected_location, start_date, end_date)
    if filtered_df.empty:
        st.warning(
            f"No weather readings found for **{selected_location}** between "
            f"**{start_date}** and **{end_date}**."
        )
        return

    flagged_df = add_weather_flags(filtered_df)
    missing_dates = find_missing_calendar_dates(flagged_df, start_date, end_date)
    kpis = compute_range_kpis(flagged_df)
    weekly_df = compute_weekly_summary(flagged_df)

    if missing_dates:
        st.warning(
            f"Missing calendar day(s) in selected range ({len(missing_dates)}): "
            f"{', '.join(missing_dates)}. Summaries and advisories only cover recorded dates."
        )
    if kpis["rows_with_missing_sensors"] > 0:
        st.warning(
            f"{kpis['rows_with_missing_sensors']} recorded day(s) have blank/missing sensor readings (NaN). "
            "Averages skip missing cells automatically."
        )

    # Step 3: Pandas KPIs, Weekly Summary & Charts
    st.subheader("3. Weather Summary & Flagged Days (Pandas)")
    m1, m2, m3, m4, m5 = st.columns(5)
    m1.metric("Recorded Days", kpis["recorded_days"])
    m2.metric(
        "Peak Max Temp",
        f"{kpis['max_temp_c']} °C" if kpis["max_temp_c"] is not None else "N/A",
    )
    m3.metric("Total Rainfall", f"{kpis['total_rain_mm']} mm")
    m4.metric("Heavy Rain Days (>64.5 mm)", kpis["heavy_rain_days"])
    m5.metric("Extreme Heat Days (>40 °C)", kpis["heat_days"])

    st.markdown("**Weekly Summary Table**")
    st.dataframe(weekly_df, width="stretch")

    chart_col1, chart_col2 = st.columns(2)
    with chart_col1:
        st.altair_chart(_build_temperature_chart(flagged_df), width="stretch")
    with chart_col2:
        st.altair_chart(_build_rainfall_chart(flagged_df), width="stretch")

    with st.expander("View Flagged Daily Readings", expanded=False):
        display_daily = flagged_df.copy()
        display_daily["date"] = display_daily["date"].dt.strftime("%Y-%m-%d")
        st.dataframe(display_daily, width="stretch")

    # Clear cached AI output if selection changed
    selection_key = (selected_location, start_date.isoformat(), end_date.isoformat())
    if st.session_state.get("selection_key") != selection_key:
        st.session_state["selection_key"] = selection_key
        st.session_state.pop("weekly_summary_text", None)
        st.session_state.pop("advisory_df", None)
        st.session_state.pop("advisory_warnings", None)
        st.session_state.pop("translated_summary", None)
        st.session_state.pop("translated_df", None)
        st.session_state.pop("translated_language", None)

    # Step 4: Groq AI Weekly Summary & Day-wise Advisories
    st.subheader("4. AI Weekly Summary & Day-Wise Farm Advisories (Groq API)")
    if len(flagged_df) > 31:
        st.info(
            f"You selected {len(flagged_df)} days. For clearest day-wise advisories, "
            "a 7–14 day range is recommended."
        )

    if st.button("Generate AI Summary & Advisories", type="primary"):
        if not api_key:
            st.error(
                "Missing `GROQ_API_KEY`. Please set it in `.env` or `.streamlit/secrets.toml` and restart."
            )
        else:
            with st.spinner("Generating date-grounded summary and day-wise advisories via Groq..."):
                try:
                    summary_text = generate_weekly_summary(
                        location=selected_location,
                        start_date=start_date.isoformat(),
                        end_date=end_date.isoformat(),
                        weekly_df=weekly_df,
                        total_days=len(flagged_df),
                        missing_dates=missing_dates,
                        api_key=api_key,
                        model=model_name,
                    )
                    advisory_df, warnings = generate_daywise_advisories(
                        location=selected_location,
                        flagged_df=flagged_df,
                        api_key=api_key,
                        model=model_name,
                    )
                    st.session_state["weekly_summary_text"] = summary_text
                    st.session_state["advisory_df"] = advisory_df
                    st.session_state["advisory_warnings"] = warnings
                    # Reset stale translation when regenerating English report
                    st.session_state.pop("translated_summary", None)
                    st.session_state.pop("translated_df", None)
                except AIServiceError as exc:
                    st.error(f"AI Error: {exc}")
                except Exception as exc:
                    st.error(f"Unexpected error calling Groq API: {exc}")

    if "weekly_summary_text" in st.session_state:
        st.markdown("#### Weekly Weather Summary (Historical Observations)")
        st.write(st.session_state["weekly_summary_text"])

    if "advisory_df" in st.session_state:
        for warn in st.session_state.get("advisory_warnings", []):
            st.warning(warn)
        st.markdown("#### Day-Wise Farm Advisory Table")
        st.dataframe(st.session_state["advisory_df"], width="stretch")

        # Step 5: Regional Language Translation
        st.subheader("5. Regional Language Translation (Groq API)")
        t_col1, t_col2 = st.columns([2, 1])
        with t_col1:
            target_lang = st.selectbox("Choose Regional Language", REGIONAL_LANGUAGES)
        with t_col2:
            st.write("")
            st.write("")
            translate_clicked = st.button("Translate Report")

        if translate_clicked:
            if not api_key:
                st.error("Missing `GROQ_API_KEY`. Cannot translate without an API key.")
            else:
                with st.spinner(f"Translating summary and advisories into {target_lang}..."):
                    try:
                        t_summary, t_df, t_warnings = translate_report(
                            weekly_summary=st.session_state["weekly_summary_text"],
                            advisory_df=st.session_state["advisory_df"],
                            target_language=target_lang,
                            api_key=api_key,
                            model=model_name,
                        )
                        st.session_state["translated_summary"] = t_summary
                        st.session_state["translated_df"] = t_df
                        st.session_state["translated_language"] = target_lang
                        st.session_state["translated_warnings"] = t_warnings
                    except AIServiceError as exc:
                        st.error(f"Translation Error: {exc}")
                    except Exception as exc:
                        st.error(f"Unexpected translation error: {exc}")

        if "translated_summary" in st.session_state:
            lang_label = st.session_state.get("translated_language", "Regional")
            for warn in st.session_state.get("translated_warnings", []):
                st.warning(warn)
            st.markdown(f"#### Translated Summary ({lang_label})")
            st.write(st.session_state["translated_summary"])
            st.markdown(f"#### Translated Advisory Table ({lang_label})")
            st.dataframe(st.session_state["translated_df"], width="stretch")


if __name__ == "__main__":
    main()
