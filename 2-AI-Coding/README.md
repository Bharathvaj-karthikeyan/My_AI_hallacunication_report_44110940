# 2. AI-Assisted Coding & Debugging (`2-AI-Coding`)

**Student:** M. Bharathvaj Karthikeyan  
**Course:** Generative AI Portfolio 44110940 (T.I.M.E. Chennai)  
**Project:** AI-49 — Weather Report & Farm Advisory  

---

## 1. Actual Code Example from the Project

The core AI integration and Responsible AI post-processing layer lives in `4-Mini-Project/AI-49-Weather-Farm-Advisory/ai_service.py`. Below is the real validation pipeline (`validate_and_build_advisory_table`) that enforces **date grounding** and **chemical-name redaction** on every AI-generated advisory before it reaches the Streamlit UI:

```python
def validate_and_build_advisory_table(
    raw_advisories: list[dict[str, Any]],
    flagged_df: pd.DataFrame,
) -> tuple[pd.DataFrame, list[str]]:
    """Verify every advisory date exists in flagged_df and enforce Responsible AI checks."""
    warnings: list[str] = []
    valid_dates = list(flagged_df["date"].dt.strftime("%Y-%m-%d"))
    valid_date_set = set(valid_dates)
    flag_lookup = dict(
        zip(
            flagged_df["date"].dt.strftime("%Y-%m-%d"),
            flagged_df["flag_label"].astype(str),
        )
    )

    accepted_by_date: dict[str, dict[str, str]] = {}
    dropped_dates: list[str] = []
    chemical_hits: list[str] = []

    for item in raw_advisories:
        if not isinstance(item, dict):
            continue
        item_date = str(item.get("date", "")).strip()
        if item_date not in valid_date_set:
            dropped_dates.append(item_date or "<missing date>")
            continue

        spraying_text = str(item.get("spraying_advice", "")).strip()
        lower_spray = spraying_text.lower()
        for term in BANNED_CHEMICAL_TERMS:
            if term in lower_spray:
                chemical_hits.append(f"{item_date} ({term})")
                spraying_text = (
                    "Check local weather suitability (wind, rain, and heat) before spraying; "
                    "consult a certified agronomist for approved treatments."
                )
                break
```

---

## 2. How AI Assisted Development

AI coding tools assisted across four concrete parts of the AI-49 build:
1. **Modular Architecture Separation:** Separating deterministic Pandas calculations (`weather_logic.py`) from LLM prompt formatting and validation (`ai_service.py`) and the Streamlit UI (`app.py`), ensuring the LLM never computes averages, totals, or weather flags.
2. **Prompt Iteration (`v1` -> `v2`):** Refining `prompts/daywise_advisory_v1.txt` into `prompts/daywise_advisory.txt` with strict `YYYY-MM-DD` date matching, missing-sensor (`null`) instructions, chemical bans, and a `{"advisories": [...]}` JSON schema.
3. **Automated Test Scaffolding (`tests/test_weather_app.py`):** Designing unit tests for boundary thresholds (`> 64.5 mm` rain, `> 40.0 °C` max temp), the `300.0 mm` Nashik extreme rainfall case, missing Coimbatore dates (`2026-06-10`, `2026-06-11`), mocked Groq responses, and Streamlit `AppTest` UI checks.
4. **Code Audit & Bug Remediation:** Reviewing `ai_service.py` against real LLM formatting edge cases and live API error responses, which uncovered genuine defects documented below.

---

## 3. Genuine Bugs Identified in the Existing Code

During code review and testing of the original `AI_WEATHER_PROJECT/ai_service.py`, **two genuine code bugs** were identified and reproduced:

### Bug A: `_extract_json_object()` Fails on Trailing LLM Commentary or Leading Text Containing Braces

Even when prompted to return pure JSON, LLMs frequently emit either:
1. A valid JSON object followed by a short trailing note (e.g., `{"advisories": [...]}\n\nNote: Historical only.`), or
2. Leading text containing `{...}` before the real JSON object (e.g., `Here is {your} JSON: {"advisories": [...]}`).

Because the original `_extract_json_object()` checked `elif not cleaned.startswith("{"):`, any response starting with `{` skipped extraction completely and failed `json.loads()` with `Extra data`. And when the response did not start with `{`, the greedy regex `r"(\{.*\})"` captured from the very first `{` in the prose all the way to the final `}`.

#### Reproduction Output on Original Code
```text
trailing_note FAILED: AIServiceError AI returned invalid JSON output: Extra data: line 3 column 1 (char 42)
leading_brace_text FAILED: AIServiceError AI returned invalid JSON output: Expecting property name enclosed in double quotes: line 1 column 2 (char 1)
```

#### Original Buggy Code (`AI_WEATHER_PROJECT/ai_service.py`, lines 120–142)
```python
def _extract_json_object(raw_text: str) -> dict[str, Any]:
    """Parse a JSON object from LLM text, stripping optional think tags or fences."""
    cleaned = _strip_think_tags(raw_text)
    if not cleaned:
        raise AIServiceError("The AI returned an empty response.")

    # Remove optional ```json ... ``` wrapper
    fence_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", cleaned, flags=re.DOTALL)
    if fence_match:
        cleaned = fence_match.group(1)
    elif not cleaned.startswith("{"):
        brace_match = re.search(r"(\{.*\})", cleaned, flags=re.DOTALL)
        if brace_match:
            cleaned = brace_match.group(1)

    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise AIServiceError(f"AI returned invalid JSON output: {exc}") from exc

    if not isinstance(parsed, dict):
        raise AIServiceError("AI output JSON must be an object.")
    return parsed
```

#### Corrected Code (`4-Mini-Project/AI-49-Weather-Farm-Advisory/ai_service.py`)
```python
def _extract_json_object(raw_text: str) -> dict[str, Any]:
    """Parse a JSON object from LLM text, stripping optional think tags, fences, or extra text."""
    cleaned = _strip_think_tags(raw_text)
    if not cleaned:
        raise AIServiceError("The AI returned an empty response.")

    # Remove optional ```json ... ``` wrapper
    fence_match = re.search(r"```(?:json)?\s*(\{.*\})\s*```", cleaned, flags=re.DOTALL)
    if fence_match:
        cleaned = fence_match.group(1)

    decoder = json.JSONDecoder()
    last_exc: json.JSONDecodeError | None = None
    for idx, ch in enumerate(cleaned):
        if ch != "{":
            continue
        try:
            parsed, _ = decoder.raw_decode(cleaned, idx)
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError as exc:
            last_exc = exc

    if last_exc is not None:
        raise AIServiceError(f"AI returned invalid JSON output: {last_exc}") from last_exc
    raise AIServiceError("AI returned invalid JSON output: no JSON object found.")
```

#### Explanation of the Fix
- Replaced naive prefix checking and greedy `\{.*\}` regex with `json.JSONDecoder().raw_decode(cleaned, idx)`, which parses **exactly one complete JSON value** starting at index `idx` and stops cleanly at its matching closing brace `}`—ignoring any trailing commentary.
- Iterating over `{` indices means non-JSON `{your}` text before the real payload simply fails `raw_decode` and continues until the actual JSON object is reached.
- Added `test_13_extract_json_handles_trailing_notes_and_leading_braces` in `tests/test_weather_app.py`.

---

### Bug B: Unhandled `401 invalid_api_key` in `_call_groq()` (Discovered During Live Testing)

When testing live Groq inference with the local `.env` file, Groq returned `Error code: 401 - {'error': {'message': 'Invalid API Key', 'type': 'invalid_request_error', 'code': 'invalid_api_key'}}`. Although `_call_groq()` already caught `model_permission_blocked_org`, `model_not_found`, and `rate_limit_exceeded` (`429`), it lacked a check for `401` / `invalid_api_key` and exposed the raw API error payload.

#### Original Code (`ai_service.py`, lines 181–198)
```python
    except Exception as exc:
        msg = str(exc)
        if "model_permission_blocked_org" in msg:
            ...
        if "model_not_found" in msg:
            ...
        if "rate_limit_exceeded" in msg or "429" in msg:
            ...
        raise AIServiceError(f"Groq API request failed: {exc}") from exc
```

#### Corrected Code (`4-Mini-Project/AI-49-Weather-Farm-Advisory/ai_service.py`)
```python
    except Exception as exc:
        msg = str(exc)
        if "invalid_api_key" in msg or "401" in msg:
            raise AIServiceError(
                "Invalid or expired GROQ_API_KEY (401 Unauthorized). "
                "Please generate a valid key at https://console.groq.com/keys and update .env or Streamlit Secrets."
            ) from exc
```
- Added `test_14_invalid_api_key_raises_clear_error` in `tests/test_weather_app.py` to verify the clean error message.

*(Security note: Code review also identified that the original `AI_WEATHER_PROJECT/.env.example` contained a real `GROQ_API_KEY` instead of a placeholder. The copied `4-Mini-Project/AI-49-Weather-Farm-Advisory/.env.example` was sanitized to `GROQ_API_KEY=your_groq_api_key_here`.)*

---

## 4. Testing Evidence

After applying both fixes in `4-Mini-Project/AI-49-Weather-Farm-Advisory/`, the full automated test suite was executed in Python 3.12.10:

```text
$ python -m pytest -v
============================= test session starts =============================
platform win32 -- Python 3.12.10, pytest-9.2.0, pluggy-1.7.0
rootdir: ...\4-Mini-Project\AI-49-Weather-Farm-Advisory
collecting ... collected 14 items

tests/test_weather_app.py::test_01_sample_csv_minimum_rows_and_schema PASSED [  7%]
tests/test_weather_app.py::test_02_empty_csv_shows_clear_error PASSED    [ 14%]
tests/test_weather_app.py::test_03_wrong_columns_csv_shows_clear_error PASSED [ 21%]
tests/test_weather_app.py::test_04_heavy_rain_and_heat_flags_thresholds PASSED [ 28%]
tests/test_weather_app.py::test_05_extreme_rain_300mm_edge_case PASSED   [ 35%]
tests/test_weather_app.py::test_06_missing_readings_and_missing_dates_edge_case PASSED [ 42%]
tests/test_weather_app.py::test_07_empty_date_range_returns_empty_dataframe PASSED [ 50%]
tests/test_weather_app.py::test_08_prompt_rows_exclude_unrelated_data PASSED [ 57%]
tests/test_weather_app.py::test_09_critical_ai_rule_rejects_out_of_range_dates_and_chemicals PASSED [ 64%]
tests/test_weather_app.py::test_10_invalid_ai_json_raises_clear_error PASSED [ 71%]
tests/test_weather_app.py::test_11_end_to_end_mocked_summary_advisory_and_translation PASSED [ 78%]
tests/test_weather_app.py::test_12_streamlit_ui_renders_and_handles_missing_api_key PASSED [ 85%]
tests/test_weather_app.py::test_13_extract_json_handles_trailing_notes_and_leading_braces PASSED [ 92%]
tests/test_weather_app.py::test_14_invalid_api_key_raises_clear_error PASSED [100%]

============================= 14 passed in 2.70s ==============================
```
