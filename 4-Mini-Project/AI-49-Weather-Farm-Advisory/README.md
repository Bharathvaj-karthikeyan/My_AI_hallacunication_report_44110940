# Weather Report & Farm Advisory (AI-49)

A beginner-friendly Streamlit web application that analyzes **historical daily weather CSV data** using **Pandas**, flags extreme weather days, plots interactive charts, and generates **date-grounded farm advisories** and **regional language translations** using the **Groq API**.

> **Live App Link:** [https://aiweathergit-mkesqxnj8sjkruevcpjgbm.streamlit.app/](https://aiweathergit-mkesqxnj8sjkruevcpjgbm.streamlit.app/)  
> **GitHub Repository:** [https://github.com/Bharathvaj-karthikeyan/My_AI_hallacunication_report_44110940](https://github.com/Bharathvaj-karthikeyan/My_AI_hallacunication_report_44110940)

---

## 1. Problem & Dataset Source

### Problem Statement
Farmers and outdoor workers need simple, practical guidance (when to irrigate, whether weather is suitable for spraying, and how to schedule outdoor labor) derived from weather observations. Raw weather spreadsheets are hard to read quickly, and generic AI tools often hallucinate future weather forecasts or invent numbers.

### Dataset Source
- **File:** `data/weather_daily.csv`
- **Source:** Synthetically generated realistic dataset (**210 rows**, exceeding the 180-row minimum) covering 3 agricultural locations (`Coimbatore`, `Nashik`, `Ludhiana`) across May–July 2026.
- **Columns:**
  - `date` — Observation date (`YYYY-MM-DD`)
  - `location` — Town or district name
  - `temp_max_c` — Daily maximum temperature (°C)
  - `temp_min_c` — Daily minimum temperature (°C)
  - `rain_mm` — Daily rainfall (mm)
  - `humidity_pct` — Relative humidity (%)
  - `wind_kmph` — Wind speed (km/h)
- **Built-in Edge Cases for Testing:**
  - Extreme rainfall event: `300.0 mm` in Nashik on `2026-06-25`
  - Extreme heat days (`> 40 °C`): multiple days in Ludhiana, Nashik, and Coimbatore
  - Missing readings: skipped calendar dates (e.g., `2026-06-10` and `2026-06-11` in Coimbatore) and blank sensor values (`NaN`)

---

## 2. AI Workflow & Prompts

All calculations, filtering, weekly aggregations, and weather flags are computed strictly by **Pandas** (`weather_logic.py`), never by the LLM:
- **Heavy Rain Flag:** `rain_mm > 64.5`
- **Extreme Heat Flag:** `temp_max_c > 40.0`

Only the filtered rows/columns needed for the user's selected location and date range are passed to the Groq API (`ai_service.py`):

1. **Weekly Weather Summary (`prompts/weekly_summary.txt`):**
   - Receives only the pandas-computed weekly summary table, location, date range, and missing-date note.
   - Generates a plain-English summary of recorded weather without predicting future weather.
2. **Day-Wise Farm Advisories (`prompts/daywise_advisory.txt`):**
   - Receives only the filtered daily JSON rows (with pre-computed `heavy_rain_flag` and `heat_flag`).
   - Generates structured JSON advisories for **irrigation**, **spraying**, and **outdoor work**.
   - Python post-processing validates that **every returned date exists in the selected range** (dropping any hallucinated date).
3. **Regional Language Translation (`prompts/translate_advisory.txt`):**
   - Translates the English weekly summary and advisory table into the chosen regional language (`Tamil`, `Hindi`, `Telugu`, `Marathi`, `Kannada`, `Bengali`, `Gujarati`, or `Punjabi`) while keeping dates and numeric values unchanged.

---

## 3. Model Name Used

- **Groq Model:** `openai/gpt-oss-120b` (configurable via `GROQ_MODEL` in `.env`, `st.secrets`, or the sidebar dropdown).

---

## 4. Test Results (Pass / Fail)

Automated verification was run with `pytest -v` (`tests/test_weather_app.py`) in Python 3.12.10:
- **Result:** **16 / 16 tests PASSED** (`0` failures, `0` warnings).
- Covered schema validation, empty/wrong CSV errors, `>64.5 mm` and `>40 °C` boundary flags, `300 mm` extreme rain edge case, missing calendar dates & `NaN` sensor cells, prompt isolation, out-of-range date rejection, chemical-name redaction, invalid AI JSON handling, robust JSON extraction with trailing notes/leading braces, clear `401 invalid_api_key` error surfacing, mocked end-to-end summary + advisory + Tamil translation, and Streamlit `AppTest` UI rendering.
- Full test table and details are recorded in [`test-log.md`](test-log.md).

---

## 5. Improvement and Re-Test

- **Prompt Change (`prompts/daywise_advisory_v1.txt` -> `prompts/daywise_advisory.txt`):**
  Added strict `YYYY-MM-DD` date-matching rules, explicit handling for missing/`null` sensor values, a ban on naming chemical products in `spraying_advice`, and a strict `{"advisories": [...]}` JSON output schema.
- **Re-Test Outcome:** All 16 unit/UI tests passed after the prompt update, JSON/error-handling fixes in `ai_service.py`, and working-directory-independent sample CSV resolution in `app.py`. Automated AI tests used mocked responses; when tested locally against the Groq endpoint with the existing `.env` key, Groq returned `401 Invalid API Key` (`invalid_api_key`), so live Groq inference must be verified after updating `.env` or Streamlit Secrets with an active `GROQ_API_KEY`.

---

## 6. Responsible AI Checks

- **Historical Data Label:** UI displays a clear banner stating the app analyzes historical uploaded readings and is **not an official weather forecast**.
- **Date Grounding (Critical AI Rule):** `validate_and_build_advisory_table()` verifies every AI-generated advisory date exists in the selected date range and drops any out-of-range dates with a UI warning.
- **No Chemical Names in Spraying Advice:** Prompt forbids naming specific pesticides/herbicides, and `ai_service.py` applies a keyword guardrail (`BANNED_CHEMICAL_TERMS`) that redacts any chemical brand/ingredient if generated.
- **No Secrets Committed:** `GROQ_API_KEY` is read strictly from `st.secrets` or `.env`; `.env` and `.streamlit/secrets.toml` are excluded via `.gitignore`.
- **No Personal Data:** Dataset contains only synthetic weather measurements (`date`, `location`, temperature, rain, humidity, wind).

---

## 7. How to Run Locally (VS Code)

1. **Create and activate the virtual environment (if not already active):**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
2. **Add your Groq API key:**
   Copy `.env.example` to `.env` and replace `your_groq_api_key_here` with your real key from [console.groq.com](https://console.groq.com):
   ```powershell
   Copy-Item .env.example .env
   ```
3. **Run the Streamlit app:**
   ```powershell
   .\.venv\Scripts\streamlit.exe run app.py
   ```
4. **Run the automated test suite:**
   ```powershell
   .\.venv\Scripts\python.exe -m pytest -v
   ```

---

## 8. Deploying to Streamlit Community Cloud

1. Install Git (if not installed) and push this folder to a public or private GitHub repository (never commit `.env`).
2. Go to [share.streamlit.io](https://share.streamlit.io), select your GitHub repo, branch (`main`), and main file path `app.py`.
3. Open **Advanced settings -> Secrets** and add:
   ```toml
   GROQ_API_KEY = "your_real_groq_api_key"
   GROQ_MODEL = "openai/gpt-oss-120b"
   ```
4. Click **Deploy**, test end-to-end with the bundled sample CSV, and paste your deployed URL at the top of this `README.md`.
