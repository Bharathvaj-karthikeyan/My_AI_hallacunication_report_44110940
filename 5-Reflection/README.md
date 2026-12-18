# 5. Student Reflection (`5-Reflection`)

**Student:** M. Bharathvaj Karthikeyan  
**Course:** Generative AI Portfolio 44110940 (T.I.M.E. Chennai)  
**Allotted Mini-Project:** AI-49 — Weather Report & Farm Advisory  

---

## 1. What I Learned About Generative AI

Working through the T.I.M.E. Chennai Generative AI assignments and building **AI-49 (Weather Report & Farm Advisory)** taught me that Large Language Models (LLMs) are powerful language and reasoning interfaces, **not** reliable calculators or factual databases on their own.

In my earlier `09-12-2026` hallucination check (`1-Prompt-Templates/Hallucination_Log.pdf`), I saw firsthand how different AI tools respond to the exact same constraint—such as picking an IPL squad using only non-retired players—and how one tool still included a retired player despite the instruction. That experience made the core rule of this portfolio concrete for me: whenever an application requires exact counts, dates, or threshold checks, deterministic code must compute the facts first, and the AI should only explain or format those verified facts.

---

## 2. Prompt Engineering Experience

My prompt engineering workflow evolved in two stages:
1. **Comparing weak vs. structured prompts across tools (`Tool_Comparison.pdf`):** When I moved from a vague prompt (`"Tell me about python"`) to a role-, context-, and format-constrained prompt for semester exam preparation, output formatting improved across ChatGPT, Claude, and Copilot.
2. **Iterating on production application prompts (`daywise_advisory_v1.txt` -> `daywise_advisory.txt`):** In my weather advisory project, my first prompt simply asked for a JSON array of irrigation, spraying, and outdoor work advice. Upgrading to `v2` taught me how important explicit negative constraints are: locking dates to `YYYY-MM-DD`, instructing the model to report `null`/missing sensor readings instead of guessing, forbidding chemical/pesticide names, and enforcing a strict `{"advisories": [...]}` object structure.

---

## 3. AI-Assisted Coding Experience

Using AI as a coding partner helped me structure the mini-project cleanly into three focused Python modules—`weather_logic.py` for Pandas analytics, `ai_service.py` for Groq API calls and validation, and `app.py` for the Streamlit interface—alongside an automated `pytest` suite (`tests/test_weather_app.py`).

At the same time, reviewing the code critically showed me that AI-assisted code still needs careful inspection and testing:
- In `ai_service.py`, `_extract_json_object()` originally broke whenever an LLM returned valid JSON followed by extra commentary (or preceded by text containing curly braces). Replacing the regex heuristic with `json.JSONDecoder().raw_decode()` solved that cleanly.
- During local verification against Groq, I also noticed that `401 invalid_api_key` errors were not caught with a friendly message in `_call_groq()`, and that a real key had accidentally been placed inside the original `.env.example`. Catching and fixing both reinforced why security checks and error-path tests matter just as much as the happy path.

---

## 4. Challenges Faced During the Weather Advisory Project

1. **Preventing Forecast and Date Hallucinations:** Without strict boundaries, an LLM analyzing weather readings tends to invent future dates or predict tomorrow's weather.
2. **Handling Real-World Data Gaps:** The project dataset intentionally includes extreme rainfall (`300.0 mm` in Nashik on `2026-06-25`), extreme heat (`> 40 °C`), skipped calendar dates (`2026-06-10` and `2026-06-11` in Coimbatore), and blank (`NaN`) sensor readings.
3. **Keeping Prompt Payloads Minimal:** Sending the entire 210-row CSV to an LLM wastes tokens and increases confusion.
4. **API Key Security & Environment Setup:** Separating `.env` secrets from template files (`.env.example`) and verifying live API calls when keys rotate or expire.

---

## 5. How I Solved These Problems

- **Pandas-First Architecture:** All totals, averages (`skipna=True`), missing-date checks (`find_missing_calendar_dates`), and threshold flags (`rain_mm > 64.5 mm`, `temp_max_c > 40.0 °C`) are computed in `weather_logic.py` before any prompt is built.
- **Minimal Filtered Payloads:** `prepare_prompt_rows()` sends only the user-selected location and date range to Groq.
- **Python Post-Processing Guardrails:** `validate_and_build_advisory_table()` drops any AI-generated date outside the selected range and redacts specific chemical names via `BANNED_CHEMICAL_TERMS`.
- **Automated Verification:** Writing 14 unit and Streamlit `AppTest` cases gave me confidence in every edge case even when live API keys are absent or mocked.

---

## 6. What I Would Improve in the Future

1. **Live Weather API Integration (with Clear Forecast vs. Historical Separation):** Connect an official meteorological API alongside historical CSV uploads while keeping forecasts clearly labeled.
2. **Downloadable Farmer Reports:** Add one-click CSV or PDF export for both English and regional-language translated advisory tables so extension workers can share them offline.
3. **Crop-Specific & Soil-Aware Profiles:** Allow farmers to select a crop type and growth stage so irrigation and fieldwork advisories become even more tailored while staying within Responsible AI boundaries.
4. **Automated Pre-Commit Secret Scanning:** Add a secret-scanning check (such as `detect-secrets` or pre-commit hooks) to ensure API keys are never accidentally written to example or tracked files.
