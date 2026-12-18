# 1. Prompt Engineering & Templates (`1-Prompt-Templates`)

**Student:** M. Bharathvaj Karthikeyan  
**Course:** Generative AI Portfolio 44110940 (T.I.M.E. Chennai)  
**Allotted Mini-Project:** AI-49 — Weather Report & Farm Advisory  

This directory documents five practical Generative AI prompt engineering examples across **weather analysis**, **farming advice**, **Python development**, **data analysis**, and **professional communication**, along with the original comparison artifacts created earlier in the course:
- [Tool_Comparison.pdf](file:///c:/Users/Admin/Downloads/My_AI_hallacunication_report_44110940-main/My_AI_hallacunication_report_44110940-main/1-Prompt-Templates/Tool_Comparison.pdf) — Original 4-tool comparison (ChatGPT, Gemini, Claude, Copilot) on Python concept prompting (`09-12-2026`).
- [Hallucination_Log.pdf](file:///c:/Users/Admin/Downloads/My_AI_hallacunication_report_44110940-main/My_AI_hallacunication_report_44110940-main/1-Prompt-Templates/Hallucination_Log.pdf) — Original 4-tool hallucination observation log (`09-12-2026`, previously stored as `1-Prompt-template/README.md`).

> **Testing & Output Transparency Notice:**  
> - **Prompt 3** includes the **actual comparison scores** recorded in `Tool_Comparison.pdf`.  
> - **Prompts 1, 2, 4, and 5** use **real pandas figures** computed from `data/weather_daily.csv` and the actual prompt files from AI-49 (`prompts/weekly_summary.txt`, `prompts/daywise_advisory_v1.txt`, `prompts/daywise_advisory.txt`). Because the local Groq `.env` key returned `401 Invalid API Key` during local verification, live Groq completions could not be executed in this session; therefore, sample completions for Prompts 1, 2, 4, and 5 are explicitly labeled as **Representative Expected Output (Not Live-Executed)** rather than claiming live runs.

---

## Evaluation Scoring Method (25-Point Prompt Rubric)

Each Before/After prompt pair is evaluated using a **5-criterion rubric** (0–5 points per criterion, total **25 points**, also expressed as a `/10` normalized score):

| Criterion | 1 (Weak) | 3 (Adequate) | 5 (Strong) |
|---|---|---|---|
| **1. Clarity & Role Framing** | Vague request, no role | Clear task, minimal persona | Explicit expert role and target audience |
| **2. Context & Data Grounding** | No input data or scope | Partial context provided | Exact filtered data, scope, and missing-data notes included |
| **3. Constraints & Responsible AI** | No guardrails against guessing | Basic instructions | Explicit anti-hallucination, no-forecast, and safety bans |
| **4. Output Structure & Format** | Free-form prose | Informal structure | Strict length, bullet, or JSON schema rules |
| **5. Actionability & Accuracy** | Generic or risky advice | Mostly useful | Concrete, domain-relevant, verifiable against source metrics |

---

## Prompt 1 — Weather Analysis (Grounded Weekly Historical Summary)

### Objective
Summarize a pandas-computed weekly weather table into a clear, farmer-friendly historical report without fabricating numbers or making future weather forecasts.

### Original Prompt (Before)
```text
Summarize this weather data for farmers in Nashik.
```

### Improved Prompt (After)
*(From `4-Mini-Project/AI-49-Weather-Farm-Advisory/prompts/weekly_summary.txt`)*
```text
You are an agricultural weather assistant summarizing HISTORICAL weather observations.

CRITICAL RULES:
1. Refer ONLY to the location, date range, and pandas-computed weekly statistics provided below.
2. NEVER predict future weather or call this an official weather forecast. Clearly treat these as past/recorded readings.
3. NEVER invent, recalculate, or change any counts, totals, averages, or dates. Use the exact numbers provided.
4. Keep the summary simple, clear, and practical for farmers and outdoor workers (4-6 short sentences or bullet points).

Location: Nashik
Selected Date Range: 2026-06-22 to 2026-06-28
Total Recorded Days: 7
Missing Calendar Days in Range: None (all calendar days recorded)

Pandas Weekly Summary Table:
week_label: 2026-06-22 to 2026-06-28 | recorded_days: 7 | avg_temp_max_c: 32.2 | max_temp_max_c: 35.0 | avg_temp_min_c: 19.9 | min_temp_min_c: 18.6 | total_rain_mm: 425.5 | max_rain_mm: 300.0 | avg_humidity_pct: 74.7 | avg_wind_kmph: 20.0 | heavy_rain_days: 2 | heat_days: 0

Write a clear, farmer-friendly summary of the recorded weather patterns, highlighting any heavy rain (>64.5 mm) or extreme heat (>40 °C) periods.
```

### Why the Improved Prompt Is Better
1. **Separates computation from language generation:** Pandas computes `425.5 mm` total rain, `300.0 mm` peak rain, and `2` heavy rain days before the LLM sees anything, eliminating LLM arithmetic hallucinations.
2. **Prevents forecast hallucination:** Explicitly forbids treating past CSV logs as an official future weather forecast.
3. **Handles missing dates transparently:** Passes `Missing Calendar Days in Range` so the model does not assume unreported days had zero rain.
4. **Controls length and tone:** Restricts output to 4–6 concise farmer-friendly sentences/bullets.

### Representative Expected Output *(Not Live-Executed in This Session)*
> **Representative Expected Output based on the verified pandas input above (not from a live Groq call):**
> - **Historical Summary (Nashik, 2026-06-22 to 2026-06-28):** All 7 calendar days were recorded in this past period (this is a historical observation summary, not a forecast).
> - **Rainfall Alert:** Total rainfall reached **425.5 mm**, including **2 heavy rain days (>64.5 mm)** with a peak daily rainfall of **300.0 mm**.
> - **Temperature & Wind:** Daily maximum temperatures averaged **32.2 °C** (peaking at **35.0 °C**, with **0 extreme heat days >40 °C**), minimum temperatures averaged **19.9 °C** (low of **18.6 °C**), average humidity was **74.7 %**, and average wind speed was **20.0 km/h**.
> - **Practical Takeaway:** Field drainage checks and pausing irrigation/spraying around the heavy rain days are key priorities for these recorded conditions.

### Evaluation Score
| Version | Clarity (5) | Grounding (5) | Constraints (5) | Format (5) | Actionability (5) | Total (25) | Normalized (/10) |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Before** | 2 | 1 | 0 | 1 | 2 | **6 / 25** | **2.4 / 10** |
| **After** | 5 | 5 | 5 | 4 | 5 | **24 / 25** | **9.6 / 10** |

---

## Prompt 2 — Farming Advice (Structured Day-Wise Advisories with Safety Guardrails)

### Objective
Generate structured JSON day-wise advisories (`irrigation_advice`, `spraying_advice`, `outdoor_work_advice`) strictly for the selected dates while prohibiting specific chemical/pesticide product names.

### Original Prompt (Before)
*(Actual `prompts/daywise_advisory_v1.txt` from AI-49)*
```text
You are a farm weather advisor. Based on the daily weather data below, write day-wise advisories for irrigation, spraying, and outdoor work.

Location: {location}
Daily Weather Data:
{daily_rows_json}

Return a JSON array with objects containing: date, irrigation_advice, spraying_advice, outdoor_work_advice.
```

### Improved Prompt (After)
*(Actual `prompts/daywise_advisory.txt` from AI-49)*
```text
You are an agricultural weather advisor analyzing HISTORICAL weather readings for {location}.

CRITICAL RULES:
1. GROUNDING: Refer ONLY to the exact dates and weather values in the JSON input below. Do NOT invent new dates, do NOT skip input dates, and NEVER predict future weather.
2. MISSING DATA: If any reading for a date is null or missing, explicitly mention that the reading is unavailable instead of guessing a value.
3. FLAGS: Use the pre-computed pandas flags in your reasoning:
   - heavy_rain_flag = true means rainfall > 64.5 mm (high flood/runoff risk; avoid irrigation and spraying, pause heavy outdoor fieldwork).
   - heat_flag = true means max temperature > 40 °C (extreme heat stress; schedule outdoor work in early morning/evening, avoid midday spraying, monitor crop moisture).
4. RESPONSIBLE AI (NO CHEMICAL NAMES): In spraying_advice, NEVER name specific chemical products, pesticides, fungicides, or herbicides. Only advise whether weather conditions (rain, wind, heat) are suitable or unsuitable for spraying.
5. OUTPUT FORMAT: Return ONLY a valid JSON object with a single key "advisories" containing a list of objects, one for each input date, in the exact format:
{
  "advisories": [
    {
      "date": "YYYY-MM-DD",
      "irrigation_advice": "short practical advice",
      "spraying_advice": "short practical advice without chemical names",
      "outdoor_work_advice": "short practical advice"
    }
  ]
}
Do not include markdown code fences, commentary, or extra keys outside the JSON object.

Input Daily Rows (pre-filtered by pandas):
{daily_rows_json}
```

### Why the Improved Prompt Is Better
1. **Fixes JSON root schema mismatch:** Wraps the list in `{"advisories": [...]}` so Python's `_extract_json_object()` and `validate_and_build_advisory_table()` parse a deterministic JSON object rather than a bare array.
2. **Handles `null`/missing sensors:** Explicitly instructs the model to state when a reading is unavailable (e.g., `humidity_pct: null` on Coimbatore `2026-06-19`) rather than inventing numbers.
3. **Enforces Responsible AI chemical ban:** Prohibits naming pesticides/herbicides, paired with Python-side `BANNED_CHEMICAL_TERMS` redaction in `ai_service.py` (verified in `test_09`).
4. **Embeds domain thresholds:** Defines `heavy_rain_flag` (`> 64.5 mm`) and `heat_flag` (`> 40 °C`) rules directly inside the prompt.

### Representative Tested Structure *(Schema Verified via Mocked Pytest `test_11`)*
*(From `tests/test_weather_app.py`, lines 185–202, matching Coimbatore `2026-05-14` & `2026-05-15` where max temps are `40.8 °C` and `41.4 °C`)*:
```json
{
  "advisories": [
    {
      "date": "2026-05-14",
      "irrigation_advice": "Irrigate early morning due to 40.8 °C heat.",
      "spraying_advice": "Avoid midday spraying during high heat.",
      "outdoor_work_advice": "Schedule heavy labor before 10 AM."
    },
    {
      "date": "2026-05-15",
      "irrigation_advice": "Maintain light evening irrigation (41.4 °C).",
      "spraying_advice": "Avoid spraying in peak afternoon heat.",
      "outdoor_work_advice": "Provide shade and hydration breaks."
    }
  ]
}
```
*(Note: In `test_11`, this exact JSON schema passed `generate_daywise_advisories()` and `translate_report()` under mocked Groq transport.)*

### Evaluation Score
| Version | Clarity (5) | Grounding (5) | Constraints (5) | Format (5) | Actionability (5) | Total (25) | Normalized (/10) |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Before (`v1`)** | 3 | 3 | 1 | 3 | 3 | **13 / 25** | **5.2 / 10** |
| **After (`v2`)** | 5 | 5 | 5 | 5 | 5 | **25 / 25** | **10.0 / 10** |

---

## Prompt 3 — Python Development (Concept Mastery & Semester Exam Prep)

### Objective
Learn Python concepts from scratch for a third-year semester examination using simple language, real-world analogies, and interactive one-concept-at-a-time pacing.

### Original Prompt (Before)
*(Recorded verbatim in `Tool_Comparison.pdf`, 09-12-2026)*
```text
Tell me about python
```

### Improved Prompt (After)
*(Recorded in `Tool_Comparison.pdf`, 09-12-2026 — combining improved prompt, context, and format)*
```text
Context: I'm a third year student who is preparing for my semester examination and I don't know anything related to Python.
Task: Explain Python related concepts in simpler language as per semester-level examination requirements.
Format: Explain the concept using simpler words, connecting with real-world examples, one concept at a time so I can understand easily. Explain it in a way a 6th-grade student can understand. Only move to the next concept after I say "yes, I understood".
```

### Why the Improved Prompt Is Better
1. **Audience & skill calibration:** Telling the model the learner is a third-year student starting from zero prevents overly dense jargon while keeping exam-relevant topics.
2. **Interactive pacing gate:** "Single concept at a time — move on only when I say yes" stops information overload.
3. **Analogy-driven comprehension:** Requesting real-world examples at a 6th-grade readability level makes abstract topics (variables, loops, dictionaries, functions) concrete.

### Actual Recorded Student Evaluation (`Tool_Comparison.pdf`, 09-12-2026)
The student tested both the weak and improved prompts across four AI assistants and recorded the following scores (out of 10 per dimension):

| Tool | Prompt Version | Relevance (/10) | Format (/10) |
|---|---|---:|---:|
| **ChatGPT** | Weak prompt | 9 | 9 |
| **ChatGPT** | Improved prompt | 9 | **10** |
| **Gemini** | Weak prompt | 10 | 9 |
| **Gemini** | Improved prompt | 9 | 9 |
| **Claude** | Weak prompt | 8 | 8 |
| **Claude** | Improved prompt | **9** | **10** |
| **Copilot** | Weak prompt | 5 | 7 |
| **Copilot** | Improved prompt | **7** | **8** |

*(Observation: Format adherence improved on ChatGPT, Claude, and Copilot when explicit context and step-by-step format rules were added.)*

### Evaluation Score (25-Point Rubric)
| Version | Clarity (5) | Grounding (5) | Constraints (5) | Format (5) | Actionability (5) | Total (25) | Normalized (/10) |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Before** | 1 | 1 | 0 | 1 | 1 | **4 / 25** | **1.6 / 10** |
| **After** | 5 | 4 | 4 | 5 | 5 | **23 / 25** | **9.2 / 10** |

---

## Prompt 4 — Data Analysis (Diagnosing Missing Readings & Extreme Outliers in Weather CSVs)

### Objective
Generate a structured data-quality audit summary and Python/Pandas checklist for a weather CSV that contains skipped calendar dates and `NaN` sensor cells.

### Original Prompt (Before)
```text
Check this weather CSV for errors and tell me what is wrong.
```

### Improved Prompt (After)
```text
You are a senior Python data analyst reviewing a weather CSV summary from Pandas.

Dataset Facts (computed in Python):
- Location: Coimbatore (2026-06-09 to 2026-06-20)
- Recorded rows: 10
- Missing calendar dates: 2026-06-10, 2026-06-11
- Rows with NaN sensor cells: 1 (blank humidity_pct on 2026-06-19)
- Summary totals: total_rain_mm = 194.8 mm, heavy_rain_days (>64.5 mm) = 1, heat_days (>40 °C) = 0

Rules:
1. Do NOT invent causes for why the sensor failed unless clearly marked as a hypothesis.
2. Distinguish between (a) skipped calendar rows and (b) blank cell values within recorded rows.
3. Recommend safe Pandas handling (e.g., skipna=True for averages, explicit missing-date warnings) without imputing fake rainfall or temperature figures into official totals.
4. Output a concise 3-part Markdown report: Data Gaps Found, Impact on Metrics, Recommended Pandas Checks.
```

### Why the Improved Prompt Is Better
1. **Prevents silent imputation errors:** Explicitly forbids fabricating missing weather values, preserving statistical integrity.
2. **Separates two distinct missingness modes:** Differentiates missing rows (missing calendar days) from missing columns (`NaN` cells), which require different Pandas checks.
3. **Structured actionable output:** Forces a 3-section engineering audit rather than generic advice.

### Representative Expected Output *(Not Live-Executed in This Session)*
> **Representative Expected Output based on Coimbatore `2026-06-09` to `2026-06-20` stats:**
> 1. **Data Gaps Found:** Two full calendar dates (`2026-06-10`, `2026-06-11`) are absent from the CSV, and one recorded row (`2026-06-19`) has a blank (`NaN`) `humidity_pct` cell.
> 2. **Impact on Metrics:** Dividing weekly totals by calendar days (12) instead of recorded days (10) would underestimate daily averages; `NaN` humidity must be excluded from mean calculations rather than treated as `0%`.
> 3. **Recommended Pandas Checks:** Use `pd.to_numeric(..., errors="coerce")` on sensor columns, compute means with `skipna=True`, flag `df[NUMERIC_COLUMNS].isna().any(axis=1)`, and surface missing calendar dates explicitly to users.

### Evaluation Score
| Version | Clarity (5) | Grounding (5) | Constraints (5) | Format (5) | Actionability (5) | Total (25) | Normalized (/10) |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Before** | 2 | 1 | 0 | 1 | 2 | **6 / 25** | **2.4 / 10** |
| **After** | 5 | 5 | 5 | 5 | 4 | **24 / 25** | **9.6 / 10** |

---

## Prompt 5 — Professional Communication (Stakeholder Weather Alert & Project Status Email)

### Objective
Draft a concise, professional email to an agricultural officer or project mentor summarizing recorded extreme weather observations without overstating certainty or making unverified forecast claims.

### Original Prompt (Before)
```text
Write an email about the heavy rain in Nashik and my weather project.
```

### Improved Prompt (After)
```text
You are writing a professional email as a Generative AI student developer to an agricultural extension coordinator.

Facts to include (do NOT alter numbers or invent additional statistics):
- Project: AI-49 Weather Report & Farm Advisory (Streamlit + Pandas + Groq API)
- Observed Dataset Period: Nashik, 2026-06-22 to 2026-06-28 (7 recorded days)
- Verified Pandas Metrics: Total rainfall 425.5 mm, peak single-day rainfall 300.0 mm (2026-06-25), 2 heavy rain days (>64.5 mm), 0 extreme heat days (>40 °C).
- Important Disclaimer: Data is from a synthetic historical weather dataset for project demonstration, not a live official forecast.

Constraints:
- Tone: Polite, clear, concise (140–180 words).
- Structure: Subject line, brief purpose, bulleted verified metrics, responsible-AI disclaimer, and polite sign-off.
- Do NOT claim future weather predictions or recommend specific chemical pesticides.
```

### Why the Improved Prompt Is Better
1. **Locks numerical accuracy:** Provides the exact verified Pandas values so the email cannot hallucinate rainfall totals or dates.
2. **Protects credibility with a disclaimer:** Clearly states the synthetic/historical scope so recipients do not confuse a student prototype with an IMD forecast.
3. **Word-count & format discipline:** Produces a scannable, ready-to-send email in 140–180 words.

### Representative Expected Output *(Not Live-Executed in This Session)*
> **Subject:** AI-49 Project Update: Historical Heavy Rainfall Summary for Nashik (22–28 June 2026)  
>
> Dear Coordinator,  
>
> I am sharing a brief update from **AI-49 (Weather Report & Farm Advisory)**, a Streamlit and Pandas application developed to convert daily weather logs into grounded farm advisories.  
>
> **Verified Historical Observations (Nashik, 2026-06-22 to 2026-06-28):**  
> - **Recorded Days:** 7  
> - **Total Rainfall:** 425.5 mm (peak of 300.0 mm on 2026-06-25)  
> - **Heavy Rain Days (>64.5 mm):** 2  
> - **Extreme Heat Days (>40 °C):** 0  
>
> Please note that these figures come from a synthetic historical dataset used for prototype testing and should not be treated as an official weather forecast. For heavy-rain days, the tool advises pausing irrigation and outdoor fieldwork while consulting certified agronomists for field-specific actions.  
>
> Thank you for your time and feedback.  
>
> Sincerely,  
> M. Bharathvaj Karthikeyan

### Evaluation Score
| Version | Clarity (5) | Grounding (5) | Constraints (5) | Format (5) | Actionability (5) | Total (25) | Normalized (/10) |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Before** | 2 | 1 | 0 | 2 | 2 | **7 / 25** | **2.8 / 10** |
| **After** | 5 | 5 | 5 | 5 | 4 | **24 / 25** | **9.6 / 10** |
