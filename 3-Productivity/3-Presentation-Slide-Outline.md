# AI Productivity Demonstration 3: Presentation Slide Outline

**Label:** AI Productivity Demonstration  
**Topic:** AI-49 — Weather Report & Farm Advisory: Reducing Hallucinations with Pandas-Grounded LLMs  
**Target Duration:** 8–10 minutes (8 Slides)

---

## Slide 1 — Title & Student Profile
- **Title:** Weather Report & Farm Advisory (`AI-49`)
- **Subtitle:** Combining Deterministic Pandas Analytics with Date-Grounded Groq AI Advisories
- **Presenter:** M. Bharathvaj Karthikeyan | Generative AI Portfolio 44110940 — T.I.M.E. Chennai
- **Links:** Live Streamlit App & GitHub Repository

## Slide 2 — Problem Statement & Why Generic LLMs Fail
- Farmers and outdoor workers need clear decisions on **irrigation**, **spraying**, and **outdoor fieldwork**.
- Raw daily weather CSVs are tedious to inspect manually.
- Generic LLMs often **hallucinate numbers**, invent future forecasts from past logs, or suggest specific chemical brands unsafely.

## Slide 3 — Dataset & Built-In Edge Cases
- Bundled synthetic dataset (`data/weather_daily.csv`): **210 rows**, 7 required columns, 3 locations (`Coimbatore`, `Nashik`, `Ludhiana`), May–July 2026.
- Built-in stress cases:
  - Extreme rain spike: `300.0 mm` in Nashik (`2026-06-25`)
  - Extreme heat days (`> 40.0 °C`), e.g., Ludhiana peak `43.4 °C`
  - Missing calendar days (`2026-06-10`, `2026-06-11`) and `NaN` sensor cells (`2026-06-19` humidity) in Coimbatore.

## Slide 4 — System Architecture (Pandas First, LLM Second)
- **Step 1 (`weather_logic.py`):** CSV schema validation, date filtering, missing-date detection, weekly aggregation, and threshold flags (`> 64.5 mm` rain, `> 40.0 °C` heat) computed **100% in Pandas**.
- **Step 2 (`app.py`):** Interactive Streamlit dashboard with 5 KPIs, weekly summary table, and Altair temperature/rainfall threshold charts.
- **Step 3 (`ai_service.py`):** Sends **only filtered rows** (never the full CSV) to Groq (`openai/gpt-oss-120b` default) for summary, JSON advisories, and 8 regional language translations.

## Slide 5 — Prompt Engineering Evolution (`v1` -> `v2`)
- **Before (`daywise_advisory_v1.txt`):** Open-ended JSON array request with no `null` handling, no chemical ban, and no explicit date-grounding rule.
- **After (`daywise_advisory.txt`):** Enforces exact `YYYY-MM-DD` matching, explicit reporting of `null`/missing readings, prohibition on chemical product names, and a strict `{"advisories": [...]}` schema.

## Slide 6 — Responsible AI & Guardrails in Code
- **Historical Data Banner:** Explicitly warns users the app is **not an official weather forecast**.
- **Date Validation:** `validate_and_build_advisory_table()` drops any AI-generated date outside the selected range.
- **Chemical Redaction:** `BANNED_CHEMICAL_TERMS` automatically redacts pesticide/herbicide names if emitted.
- **Secret Hygiene:** `GROQ_API_KEY` loaded via `.env` or `st.secrets`; `.gitignore` excludes secrets and caches.

## Slide 7 — Testing, Debugging & Quality Assurance
- **14/14 automated `pytest` cases passing** (`tests/test_weather_app.py`), covering CSV validation, boundary thresholds, extreme rain/missing-data cases, mocked end-to-end AI + Tamil translation, and Streamlit `AppTest`.
- **Real Bug Fixed:** Improved `_extract_json_object()` with `json.JSONDecoder().raw_decode()` to handle trailing LLM notes and leading non-JSON braces, and added clear `401 invalid_api_key` handling in `_call_groq()`.

## Slide 8 — Live Demo, Limitations & Future Improvements
- **Live URL:** `https://aiweathergit-mkesqxnj8sjkruevcpjgbm.streamlit.app/`
- **Current Limitations:** Uses historical/synthetic CSVs rather than live meteorological feeds; live Groq inference depends on an active `GROQ_API_KEY`.
- **Next Steps:** Add real-time weather API integration, crop-specific advisory profiles, and CSV/PDF export of translated reports.
