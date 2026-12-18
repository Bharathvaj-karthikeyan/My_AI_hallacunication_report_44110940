"""Pandas-based CSV validation, weather flagging, and summary calculations.

All counts, totals, averages, filters, and threshold flags are computed
strictly in Python/pandas (never by the LLM).
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

import pandas as pd

REQUIRED_COLUMNS: list[str] = [
    "date",
    "location",
    "temp_max_c",
    "temp_min_c",
    "rain_mm",
    "humidity_pct",
    "wind_kmph",
]

NUMERIC_COLUMNS: list[str] = [
    "temp_max_c",
    "temp_min_c",
    "rain_mm",
    "humidity_pct",
    "wind_kmph",
]

HEAVY_RAIN_THRESHOLD_MM: float = 64.5
HEAT_THRESHOLD_C: float = 40.0


def load_and_validate_csv(file_source: Any) -> tuple[pd.DataFrame | None, str | None]:
    """Load a CSV file and validate that all required columns and rows exist.

    Returns (dataframe, None) on success or (None, error_message) on failure.
    """
    if file_source is None:
        return None, "No CSV file was provided."

    try:
        # Reset stream pointer if it's an uploaded file-like object
        if hasattr(file_source, "seek"):
            file_source.seek(0)
        df = pd.read_csv(file_source)
    except pd.errors.EmptyDataError:
        return None, "The uploaded CSV file is empty. Please upload a file with headers and weather rows."
    except UnicodeDecodeError:
        return None, "Could not decode the file as UTF-8 text. Please upload a standard CSV file."
    except Exception as exc:
        return None, f"Could not read the CSV file: {exc}"

    if df.empty:
        return None, "The uploaded CSV file has headers but contains 0 data rows."

    # Normalize column names (strip accidental whitespace)
    df.columns = [str(col).strip() for col in df.columns]

    missing_cols = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing_cols:
        return (
            None,
            f"Missing required column(s): {', '.join(missing_cols)}. "
            f"Expected columns: {', '.join(REQUIRED_COLUMNS)}.",
        )

    # Keep required columns cleanly ordered
    df = df[REQUIRED_COLUMNS].copy()

    # Parse date column
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    invalid_date_count = int(df["date"].isna().sum())
    df = df.dropna(subset=["date"])

    # Clean location strings
    df["location"] = df["location"].astype(str).str.strip()
    df = df[df["location"].ne("") & df["location"].ne("nan")]

    if df.empty:
        return None, "No valid rows remain after checking dates and locations."

    # Parse numeric columns safely (missing sensor values stay NaN)
    for col in NUMERIC_COLUMNS:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df = df.sort_values(["location", "date"]).reset_index(drop=True)

    warning_msg = None
    if invalid_date_count > 0:
        warning_msg = f"Skipped {invalid_date_count} row(s) with unreadable dates."

    return df, warning_msg


def filter_weather_data(
    df: pd.DataFrame,
    location: str,
    start_date: date,
    end_date: date,
) -> pd.DataFrame:
    """Filter weather rows for one location and an inclusive date range."""
    if df.empty or start_date > end_date:
        return df.iloc[0:0].copy()

    start_ts = pd.Timestamp(start_date)
    end_ts = pd.Timestamp(end_date)

    mask = (
        (df["location"] == location)
        & (df["date"] >= start_ts)
        & (df["date"] <= end_ts)
    )
    filtered = df.loc[mask].sort_values("date").reset_index(drop=True)
    return filtered


def add_weather_flags(df: pd.DataFrame) -> pd.DataFrame:
    """Flag heavy rain (>64.5 mm) and extreme heat (>40 °C) days with pandas."""
    flagged = df.copy()
    flagged["heavy_rain_flag"] = (flagged["rain_mm"] > HEAVY_RAIN_THRESHOLD_MM).fillna(False)
    flagged["heat_flag"] = (flagged["temp_max_c"] > HEAT_THRESHOLD_C).fillna(False)

    def _label_row(row: pd.Series) -> str:
        rain = bool(row["heavy_rain_flag"])
        heat = bool(row["heat_flag"])
        if rain and heat:
            return "Heavy Rain & Extreme Heat"
        if rain:
            return "Heavy Rain (>64.5 mm)"
        if heat:
            return "Extreme Heat (>40 °C)"
        return "Normal"

    flagged["flag_label"] = flagged.apply(_label_row, axis=1)
    return flagged


def find_missing_calendar_dates(
    df: pd.DataFrame,
    start_date: date,
    end_date: date,
) -> list[str]:
    """Return ISO date strings inside [start_date, end_date] absent from df."""
    if start_date > end_date:
        return []

    present_dates = set(df["date"].dt.date.tolist()) if not df.empty else set()
    missing: list[str] = []
    cur = start_date
    while cur <= end_date:
        if cur not in present_dates:
            missing.append(cur.isoformat())
        cur += timedelta(days=1)
    return missing


def compute_weekly_summary(flagged_df: pd.DataFrame) -> pd.DataFrame:
    """Compute weekly weather summaries and flag counts using pandas."""
    if flagged_df.empty:
        return pd.DataFrame()

    work = flagged_df.copy()
    # Align each date to the Monday of its calendar week
    work["week_start"] = work["date"] - pd.to_timedelta(work["date"].dt.day_of_week, unit="D")
    work["week_end"] = work["week_start"] + pd.Timedelta(days=6)
    work["week_label"] = (
        work["week_start"].dt.strftime("%Y-%m-%d")
        + " to "
        + work["week_end"].dt.strftime("%Y-%m-%d")
    )

    summary = (
        work.groupby(["week_start", "week_label"], as_index=False)
        .agg(
            recorded_days=("date", "count"),
            avg_temp_max_c=("temp_max_c", "mean"),
            max_temp_max_c=("temp_max_c", "max"),
            avg_temp_min_c=("temp_min_c", "mean"),
            min_temp_min_c=("temp_min_c", "min"),
            total_rain_mm=("rain_mm", "sum"),
            max_rain_mm=("rain_mm", "max"),
            avg_humidity_pct=("humidity_pct", "mean"),
            avg_wind_kmph=("wind_kmph", "mean"),
            heavy_rain_days=("heavy_rain_flag", "sum"),
            heat_days=("heat_flag", "sum"),
        )
        .sort_values("week_start")
        .drop(columns=["week_start"])
        .reset_index(drop=True)
    )

    float_cols = [
        "avg_temp_max_c",
        "max_temp_max_c",
        "avg_temp_min_c",
        "min_temp_min_c",
        "total_rain_mm",
        "max_rain_mm",
        "avg_humidity_pct",
        "avg_wind_kmph",
    ]
    for col in float_cols:
        summary[col] = summary[col].round(1)

    summary["heavy_rain_days"] = summary["heavy_rain_days"].astype(int)
    summary["heat_days"] = summary["heat_days"].astype(int)
    return summary


def compute_range_kpis(flagged_df: pd.DataFrame) -> dict[str, Any]:
    """Compute overall KPIs for the selected location and date range."""
    if flagged_df.empty:
        return {
            "recorded_days": 0,
            "max_temp_c": None,
            "min_temp_c": None,
            "total_rain_mm": 0.0,
            "heavy_rain_days": 0,
            "heat_days": 0,
            "rows_with_missing_sensors": 0,
        }

    missing_sensor_mask = flagged_df[NUMERIC_COLUMNS].isna().any(axis=1)
    max_temp = flagged_df["temp_max_c"].max(skipna=True)
    min_temp = flagged_df["temp_min_c"].min(skipna=True)
    total_rain = flagged_df["rain_mm"].sum(skipna=True)

    return {
        "recorded_days": int(len(flagged_df)),
        "max_temp_c": round(float(max_temp), 1) if pd.notna(max_temp) else None,
        "min_temp_c": round(float(min_temp), 1) if pd.notna(min_temp) else None,
        "total_rain_mm": round(float(total_rain), 1),
        "heavy_rain_days": int(flagged_df["heavy_rain_flag"].sum()),
        "heat_days": int(flagged_df["heat_flag"].sum()),
        "rows_with_missing_sensors": int(missing_sensor_mask.sum()),
    }


def prepare_prompt_rows(flagged_df: pd.DataFrame) -> list[dict[str, Any]]:
    """Extract only the filtered rows and required columns for LLM prompts."""
    if flagged_df.empty:
        return []

    records: list[dict[str, Any]] = []
    for _, row in flagged_df.iterrows():
        records.append(
            {
                "date": row["date"].strftime("%Y-%m-%d"),
                "temp_max_c": None if pd.isna(row["temp_max_c"]) else round(float(row["temp_max_c"]), 1),
                "temp_min_c": None if pd.isna(row["temp_min_c"]) else round(float(row["temp_min_c"]), 1),
                "rain_mm": None if pd.isna(row["rain_mm"]) else round(float(row["rain_mm"]), 1),
                "humidity_pct": None if pd.isna(row["humidity_pct"]) else round(float(row["humidity_pct"]), 1),
                "wind_kmph": None if pd.isna(row["wind_kmph"]) else round(float(row["wind_kmph"]), 1),
                "heavy_rain_flag": bool(row["heavy_rain_flag"]),
                "heat_flag": bool(row["heat_flag"]),
                "flag_label": str(row["flag_label"]),
            }
        )
    return records
