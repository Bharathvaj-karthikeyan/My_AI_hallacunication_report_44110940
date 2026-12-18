"""Automated tests for Weather Report & Farm Advisory (AI-49)."""

from __future__ import annotations

import io
import json
import sys
from datetime import date
from pathlib import Path
from unittest.mock import patch

import pandas as pd
import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ai_service import (
    AIServiceError,
    generate_daywise_advisories,
    generate_weekly_summary,
    translate_report,
    validate_and_build_advisory_table,
)
from weather_logic import (
    add_weather_flags,
    compute_range_kpis,
    compute_weekly_summary,
    filter_weather_data,
    find_missing_calendar_dates,
    load_and_validate_csv,
    prepare_prompt_rows,
)

SAMPLE_CSV = Path(__file__).resolve().parent.parent / "data" / "weather_daily.csv"


def test_01_sample_csv_minimum_rows_and_schema():
    """Sample CSV exists, has >= 180 rows, and validates cleanly."""
    df, warning = load_and_validate_csv(SAMPLE_CSV)
    assert df is not None
    assert warning is None
    assert len(df) >= 180
    assert set(df["location"].unique()) == {"Coimbatore", "Nashik", "Ludhiana"}


def test_02_empty_csv_shows_clear_error():
    """Empty CSV file returns None and a clear error message."""
    empty_buf = io.StringIO("")
    df, err = load_and_validate_csv(empty_buf)
    assert df is None
    assert err is not None and "empty" in err.lower()


def test_03_wrong_columns_csv_shows_clear_error():
    """CSV missing required columns returns clear error naming missing columns."""
    bad_buf = io.StringIO("date,city,temp\n2026-06-01,Pune,33.0\n")
    df, err = load_and_validate_csv(bad_buf)
    assert df is None
    assert err is not None and "Missing required column(s)" in err


def test_04_heavy_rain_and_heat_flags_thresholds():
    """Flags trigger strictly above 64.5 mm rain and strictly above 40 °C."""
    df, _ = load_and_validate_csv(SAMPLE_CSV)
    assert df is not None

    # Exact boundary check
    boundary_df = pd.DataFrame(
        {
            "date": pd.to_datetime(["2026-06-01", "2026-06-02", "2026-06-03"]),
            "location": ["Test", "Test", "Test"],
            "temp_max_c": [40.0, 40.1, 35.0],
            "temp_min_c": [25.0, 25.0, 24.0],
            "rain_mm": [64.5, 0.0, 64.6],
            "humidity_pct": [60.0, 40.0, 90.0],
            "wind_kmph": [10.0, 12.0, 20.0],
        }
    )
    flagged = add_weather_flags(boundary_df)
    assert flagged["heat_flag"].tolist() == [False, True, False]
    assert flagged["heavy_rain_flag"].tolist() == [False, False, True]


def test_05_extreme_rain_300mm_edge_case():
    """Extreme rainfall (300 mm in Nashik) is flagged and counted in weekly summary."""
    df, _ = load_and_validate_csv(SAMPLE_CSV)
    assert df is not None
    filtered = filter_weather_data(df, "Nashik", date(2026, 6, 22), date(2026, 6, 28))
    flagged = add_weather_flags(filtered)
    weekly = compute_weekly_summary(flagged)
    kpis = compute_range_kpis(flagged)

    assert flagged["rain_mm"].max() == 300.0
    assert kpis["heavy_rain_days"] >= 2
    assert weekly["max_rain_mm"].iloc[0] == 300.0


def test_06_missing_readings_and_missing_dates_edge_case():
    """Missing calendar dates and NaN sensor values are detected without crashing."""
    df, _ = load_and_validate_csv(SAMPLE_CSV)
    assert df is not None
    # Coimbatore skips 2026-06-10 and 2026-06-11, and has NaN humidity on 2026-06-19
    filtered = filter_weather_data(df, "Coimbatore", date(2026, 6, 9), date(2026, 6, 20))
    flagged = add_weather_flags(filtered)
    missing_dates = find_missing_calendar_dates(flagged, date(2026, 6, 9), date(2026, 6, 20))
    kpis = compute_range_kpis(flagged)

    assert missing_dates == ["2026-06-10", "2026-06-11"]
    assert kpis["rows_with_missing_sensors"] >= 1


def test_07_empty_date_range_returns_empty_dataframe():
    """Selecting a date range with zero rows returns empty DataFrame safely."""
    df, _ = load_and_validate_csv(SAMPLE_CSV)
    assert df is not None
    filtered = filter_weather_data(df, "Coimbatore", date(2025, 1, 1), date(2025, 1, 7))
    assert filtered.empty
    assert compute_range_kpis(filtered)["recorded_days"] == 0


def test_08_prompt_rows_exclude_unrelated_data():
    """Prompt payload contains only filtered rows and required columns, never whole CSV."""
    df, _ = load_and_validate_csv(SAMPLE_CSV)
    assert df is not None
    filtered = filter_weather_data(df, "Ludhiana", date(2026, 5, 18), date(2026, 5, 20))
    flagged = add_weather_flags(filtered)
    prompt_rows = prepare_prompt_rows(flagged)

    assert len(prompt_rows) == 3
    assert all("location" not in row for row in prompt_rows)
    assert [r["date"] for r in prompt_rows] == ["2026-05-18", "2026-05-19", "2026-05-20"]


def test_09_critical_ai_rule_rejects_out_of_range_dates_and_chemicals():
    """Validation drops hallucinated dates and redacts specific chemical names."""
    df, _ = load_and_validate_csv(SAMPLE_CSV)
    assert df is not None
    filtered = filter_weather_data(df, "Nashik", date(2026, 6, 24), date(2026, 6, 25))
    flagged = add_weather_flags(filtered)

    mock_ai_rows = [
        {
            "date": "2026-06-24",
            "irrigation_advice": "Skip irrigation due to 78.6 mm heavy rain.",
            "spraying_advice": "Do not apply glyphosate today due to heavy rain.",
            "outdoor_work_advice": "Avoid field work.",
        },
        {
            "date": "2026-06-25",
            "irrigation_advice": "Do not irrigate during 300 mm rain.",
            "spraying_advice": "Unsuitable for spraying due to heavy rainfall.",
            "outdoor_work_advice": "Stay indoors for safety.",
        },
        {
            "date": "2026-06-26",  # Future/out-of-range hallucinated date!
            "irrigation_advice": "Tomorrow will be sunny.",
            "spraying_advice": "Spray tomorrow.",
            "outdoor_work_advice": "Resume work.",
        },
    ]

    adv_df, warnings = validate_and_build_advisory_table(mock_ai_rows, flagged)
    assert adv_df["date"].tolist() == ["2026-06-24", "2026-06-25"]
    assert "glyphosate" not in adv_df.iloc[0]["spraying_advice"].lower()
    assert len(warnings) == 2


def test_10_invalid_ai_json_raises_clear_error():
    """Malformed AI output raises AIServiceError instead of crashing."""
    df, _ = load_and_validate_csv(SAMPLE_CSV)
    assert df is not None
    filtered = filter_weather_data(df, "Coimbatore", date(2026, 5, 14), date(2026, 5, 15))
    flagged = add_weather_flags(filtered)

    with patch("ai_service._call_groq", return_value="Sorry, I cannot output JSON right now."):
        with pytest.raises(AIServiceError, match="invalid JSON"):
            generate_daywise_advisories("Coimbatore", flagged, api_key="fake-key", model="test")


def test_11_end_to_end_mocked_summary_advisory_and_translation():
    """Mocked Groq workflow generates summary, advisories, and Tamil translation."""
    df, _ = load_and_validate_csv(SAMPLE_CSV)
    assert df is not None
    filtered = filter_weather_data(df, "Coimbatore", date(2026, 5, 14), date(2026, 5, 15))
    flagged = add_weather_flags(filtered)
    weekly = compute_weekly_summary(flagged)

    fake_advisory_json = json.dumps(
        {
            "advisories": [
                {
                    "date": "2026-05-14",
                    "irrigation_advice": "Irrigate early morning due to 40.8 °C heat.",
                    "spraying_advice": "Avoid midday spraying during high heat.",
                    "outdoor_work_advice": "Schedule heavy labor before 10 AM.",
                },
                {
                    "date": "2026-05-15",
                    "irrigation_advice": "Maintain light evening irrigation (41.4 °C).",
                    "spraying_advice": "Avoid spraying in peak afternoon heat.",
                    "outdoor_work_advice": "Provide shade and hydration breaks.",
                },
            ]
        }
    )
    fake_translation_json = json.dumps(
        {
            "translated_summary": "2026-05-14 மற்றும் 2026-05-15 ஆகிய நாட்களில் 40 °C-க்கும் அதிகமான வெப்பம் பதிவானது.",
            "translated_advisories": [
                {
                    "date": "2026-05-14",
                    "irrigation_advice": "40.8 °C வெப்பம் காரணமாக அதிகாலையில் நீர்ப்பாசனம் செய்யவும்.",
                    "spraying_advice": "மதிய வெப்பத்தில் தெளிப்பதைத் தவிர்க்கவும்.",
                    "outdoor_work_advice": "காலை 10 மணிக்கு முன் வெளிப்புற வேலைகளை முடிக்கவும்.",
                },
                {
                    "date": "2026-05-15",
                    "irrigation_advice": "மாலையில் லேசான நீர்ப்பாசனம் செய்யவும் (41.4 °C).",
                    "spraying_advice": "மதிய வெப்பத்தில் தெளிக்க வேண்டாம்.",
                    "outdoor_work_advice": "நிழல் மற்றும் குடிநீர் இடைவெளி அளிக்கவும்.",
                },
            ],
        }
    )

    with patch("ai_service._call_groq", return_value="Historical data shows 2 extreme heat days (>40 °C)."):
        summary = generate_weekly_summary(
            "Coimbatore", "2026-05-14", "2026-05-15", weekly, 2, [], "fake-key", "test"
        )
    assert "2 extreme heat days" in summary

    with patch("ai_service._call_groq", return_value=fake_advisory_json):
        adv_df, warnings = generate_daywise_advisories("Coimbatore", flagged, "fake-key", "test")
    assert len(adv_df) == 2
    assert warnings == []

    with patch("ai_service._call_groq", return_value=fake_translation_json):
        t_summary, t_df, t_warnings = translate_report(summary, adv_df, "Tamil", "fake-key", "test")
    assert "2026-05-14" in t_summary
    assert len(t_df) == 2
    assert t_warnings == []


def test_12_streamlit_ui_renders_and_handles_missing_api_key():
    """Streamlit AppTest loads sample CSV, shows metrics/charts, and handles missing key."""
    from streamlit.testing.v1 import AppTest

    with patch("ai_service.get_groq_config", return_value=(None, "openai/gpt-oss-120b")):
        at = AppTest.from_file(str(Path(__file__).resolve().parent.parent / "app.py"), default_timeout=15)
        at.run()
        assert not at.exception
        assert len(at.metric) == 5
        assert len(at.dataframe) >= 3
        at.button[0].click().run()
        assert not at.exception
        assert any("GROQ_API_KEY" in e.value for e in at.error)


def test_13_extract_json_handles_trailing_notes_and_leading_braces():
    """JSON extraction ignores trailing LLM notes and leading non-JSON braces."""
    from ai_service import _extract_json_object

    trailing_note = '{"advisories": [{"date": "2026-06-24"}]}\n\nNote: Based on historical data.'
    leading_brace = 'Here is {your} advisory JSON: {"advisories": [{"date": "2026-06-24"}]}'

    assert _extract_json_object(trailing_note) == {"advisories": [{"date": "2026-06-24"}]}
    assert _extract_json_object(leading_brace) == {"advisories": [{"date": "2026-06-24"}]}


def test_14_invalid_api_key_raises_clear_error():
    """Groq 401 invalid_api_key error surfaces a clear, user-friendly AIServiceError."""
    from unittest.mock import MagicMock
    from ai_service import _call_groq

    mock_client = MagicMock()
    mock_client.chat.completions.create.side_effect = Exception(
        "Error code: 401 - {'error': {'message': 'Invalid API Key', 'code': 'invalid_api_key'}}"
    )
    with patch("ai_service.Groq", return_value=mock_client):
        with pytest.raises(AIServiceError, match="Invalid or expired GROQ_API_KEY"):
            _call_groq("hello", api_key="invalid-test-key", model="openai/gpt-oss-120b")


def test_15_sample_csv_loads_regardless_of_working_directory(tmp_path, monkeypatch):
    """app.py resolves and loads bundled weather_daily.csv even when cwd is unrelated."""
    from streamlit.testing.v1 import AppTest
    import app as weather_app

    assert weather_app.SAMPLE_CSV_PATH.is_file()
    monkeypatch.chdir(tmp_path)

    with patch("ai_service.get_groq_config", return_value=(None, "openai/gpt-oss-120b")):
        at = AppTest.from_file(str(Path(__file__).resolve().parent.parent / "app.py"), default_timeout=15)
        at.run()
        assert not at.exception
        assert not at.error
        assert at.checkbox[0].value is True
        assert any("Loaded **210** valid weather rows" in s.value for s in at.success)


def test_16_missing_sample_csv_shows_warning_and_csv_upload_works(tmp_path, monkeypatch):
    """Missing sample CSV shows a clear warning without Errno 2, fallback resolution works, and CSV upload works."""
    import app as weather_app
    from streamlit.testing.v1 import AppTest

    # Verify fallback resolution independent of cwd
    assert not weather_app.resolve_sample_csv_path(tmp_path).is_file()
    nested_csv = tmp_path / "4-Mini-Project" / "AI-49-Weather-Farm-Advisory" / "data" / "weather_daily.csv"
    nested_csv.parent.mkdir(parents=True)
    nested_csv.write_text("date,location,temp_max_c,temp_min_c,rain_mm,humidity_pct,wind_kmph\n", encoding="utf-8")
    assert weather_app.resolve_sample_csv_path(tmp_path) == nested_csv

    # Simulate missing weather_daily.csv in AppTest without crashing with Errno 2
    orig_is_file = Path.is_file

    def _fake_is_file(self: Path) -> bool:
        if self.name == "weather_daily.csv":
            return False
        return orig_is_file(self)

    monkeypatch.setattr(Path, "is_file", _fake_is_file)
    with patch("ai_service.get_groq_config", return_value=(None, "openai/gpt-oss-120b")):
        at = AppTest.from_file(str(PROJECT_ROOT / "app.py"), default_timeout=15)
        at.run()
        assert not at.exception
        assert not at.error
        assert any("Bundled sample CSV was not found" in w.value for w in at.warning)

    csv_bytes = io.BytesIO(
        b"date,location,temp_max_c,temp_min_c,rain_mm,humidity_pct,wind_kmph\n"
        b"2026-06-01,Chennai,36.0,27.0,0.0,65.0,14.0\n"
    )
    uploaded_df, warn = load_and_validate_csv(csv_bytes)
    assert warn is None
    assert uploaded_df is not None
    assert len(uploaded_df) == 1
    assert uploaded_df["location"].iloc[0] == "Chennai"



