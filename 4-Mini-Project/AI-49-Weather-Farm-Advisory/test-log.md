# Test Log — Weather Report & Farm Advisory (AI-49)

**Test Suite:** `tests/test_weather_app.py` (executed with `pytest -v`)  
**Dataset Tested:** `data/weather_daily.csv` (210 synthetic daily weather rows across Coimbatore, Nashik, and Ludhiana)  
**Environment Note:** All 16 automated tests passed in Python 3.12.10 (`16 passed in 3.16s`). Tests covering Groq API integration (`test_10`, `test_11`, `test_14`) used deterministic mocked Groq responses. A direct live call against the Groq API with the local `.env` key returned `401 Invalid API Key` (`invalid_api_key`), so live Groq inference could not complete locally until a valid active key is configured.

## Test Inputs & Results (12 Test Cases)

| # | Test Case / Input | Expected Behavior | Observed Result | Status |
|---|---|---|---|---|
| 1 | Load bundled `data/weather_daily.csv` | Loads >= 180 rows, validates all 7 required columns, 3 locations | Loaded 210 rows (`Coimbatore`, `Nashik`, `Ludhiana`) with 0 schema warnings | **PASS** |
| 2 | Upload empty CSV (`""`) | Reject file and display clear error message | Returned `None` with `"The uploaded CSV file is empty..."` | **PASS** |
| 3 | Upload CSV missing required columns (`date,city,temp`) | Reject file and list missing column names | Returned `None` naming missing columns (`location`, `temp_max_c`, etc.) | **PASS** |
| 4 | Boundary thresholds (`temp_max_c = 40.0` vs `40.1`; `rain_mm = 64.5` vs `64.6`) | Strictly `> 40.0 °C` sets `heat_flag`; strictly `> 64.5 mm` sets `heavy_rain_flag` | Exact boundaries stayed `False`; `40.1` and `64.6` flagged `True` | **PASS** |
| 5 | **Edge Case — Extreme Value:** Nashik `2026-06-22` to `2026-06-28` (contains `300.0 mm` rain on `2026-06-25`) | Flagged as Heavy Rain (`> 64.5 mm`), `max_rain_mm == 300.0` in pandas weekly summary | `max_rain_mm` reported `300.0`, heavy rain flag count `>= 2` | **PASS** |
| 6 | **Edge Case — Missing Readings:** Coimbatore `2026-06-09` to `2026-06-20` (skips `2026-06-10` & `2026-06-11`; blank `humidity_pct` on `2026-06-19`) | Detect missing calendar dates and `NaN` sensor cells without crashing | Reported `['2026-06-10', '2026-06-11']` missing and `rows_with_missing_sensors >= 1` | **PASS** |
| 7 | Out-of-range filter (`2025-01-01` to `2025-01-07`) | Return 0 rows safely without calling AI or crashing | Returned empty DataFrame and `recorded_days == 0` | **PASS** |
| 8 | Prompt payload isolation (`Ludhiana`, `2026-05-18` to `2026-05-20`) | Send ONLY filtered dates and needed columns to prompt (never entire CSV) | Extracted exactly 3 rows for selected dates; no full CSV pasted | **PASS** |
| 9 | **Critical AI Rule & Responsible AI:** Mock AI output includes extra future date `2026-06-26` and chemical name `"glyphosate"` | Drop out-of-range date and redact specific chemical name with warnings | Dropped `2026-06-26`, redacted `"glyphosate"`, returned 2 warnings | **PASS** |
| 10 | Invalid non-JSON AI response | Catch malformed output and raise clear `AIServiceError` for UI | Raised `AIServiceError` matching `"invalid JSON"` | **PASS** |
| 11 | End-to-end mocked workflow (Summary + Day-wise Advisories + Tamil Translation) | Produce grounded weekly summary, 2-row advisory table, and Tamil translation | Returned grounded summary, 2 advisory rows, and Tamil-translated table | **PASS** |
| 12 | Streamlit UI (`AppTest`) startup & clicking Generate without `GROQ_API_KEY` | Page loads metrics/dataframes/charts without exceptions; missing key shows UI error | 5 metrics, 3+ tables rendered; clicking button showed clear `GROQ_API_KEY` error | **PASS** |
| 13 | `_extract_json_object` with trailing commentary & leading non-JSON braces | Extract valid JSON object cleanly despite surrounding prose | Parsed `{"advisories": [{"date": "2026-06-24"}]}` in both cases | **PASS** |
| 14 | `_call_groq` when Groq returns `401 invalid_api_key` | Surface clear, actionable `AIServiceError` instead of raw API error dict | Raised `AIServiceError` matching `"Invalid or expired GROQ_API_KEY"` | **PASS** |
| 15 | `app.py` `AppTest` from unrelated `cwd` | Resolve & load bundled `weather_daily.csv` regardless of working directory | Checkbox enabled and loaded 210 rows with 0 exceptions | **PASS** |
| 16 | Missing sample CSV handling & custom CSV upload (`io.BytesIO`) | Warn clearly without `[Errno 2]` when sample CSV is missing; custom CSV upload succeeds | Showed missing-CSV warning without error; uploaded 1-row CSV cleanly | **PASS** |

## Prompt Improvement & Re-Test Report

### Change Made (v1 -> v2 in `prompts/daywise_advisory.txt`)
- **Original (`prompts/daywise_advisory_v1.txt`):** Basic instruction asking for a JSON array of `date`, `irrigation_advice`, `spraying_advice`, and `outdoor_work_advice`.
- **Improved (`prompts/daywise_advisory.txt`):** Added four explicit constraints:
  1. Strict `YYYY-MM-DD` grounding to input dates only (no future weather prediction).
  2. Explicit rule for `null`/missing readings ("mention unavailable instead of guessing").
  3. Responsible AI ban on naming specific pesticides/herbicides/chemical brands in `spraying_advice`.
  4. Strict JSON object wrapper `{"advisories": [...]}` with no markdown fences.

### Honest Assessment of Whether It Helped
- **What improved (verified locally):** Switching to the `{"advisories": [...]}` wrapper and explicit rules aligned the prompt directly with `validate_and_build_advisory_table()` and `_extract_json_object()`, eliminating format ambiguity and making automated validation deterministic across tests 9–11.
- **What remains unverified until live API run:** Because the local `.env` key returned `401 Invalid API Key` (`invalid_api_key`), live Groq model compliance (e.g., latency and JSON formatting across 14+ rows) could not be verified locally. Re-run the app with an active `GROQ_API_KEY` on Nashik (`2026-06-22` to `2026-06-28`) and Coimbatore (`2026-06-09` to `2026-06-20`) to verify live model output.
