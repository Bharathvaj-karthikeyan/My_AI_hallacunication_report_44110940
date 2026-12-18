# Generative AI Portfolio — T.I.M.E. Chennai

- **Student Name:** M. Bharathvaj Karthikeyan
- **Course:** Generative AI Portfolio 44110940 (T.I.M.E. Chennai)
- **Allotted Mini-Project:** **AI-49: Weather Report & Farm Advisory**
- **Live Streamlit Application:** [https://aiweathergit-mkesqxnj8sjkruevcpjgbm.streamlit.app/](https://aiweathergit-mkesqxnj8sjkruevcpjgbm.streamlit.app/)
- **GitHub Repository:** [https://github.com/Bharathvaj-karthikeyan/My_AI_hallacunication_report_44110940](https://github.com/Bharathvaj-karthikeyan/My_AI_hallacunication_report_44110940)

---

## Portfolio Structure

```text
My_AI_hallacunication_report_44110940/
├── README.md
├── .gitignore
├── 1-Prompt-Templates/
│   ├── README.md
│   ├── Tool_Comparison.pdf
│   └── Hallucination_Log.pdf
├── 2-AI-Coding/
│   └── README.md
├── 3-Productivity/
│   ├── README.md
│   ├── 1-Weather-Report-Summary.md
│   ├── 2-Professional-Email.md
│   └── 3-Presentation-Slide-Outline.md
├── 4-Mini-Project/
│   └── AI-49-Weather-Farm-Advisory/
│       ├── app.py
│       ├── ai_service.py
│       ├── weather_logic.py
│       ├── data/weather_daily.csv
│       ├── prompts/
│       ├── tests/test_weather_app.py
│       ├── requirements.txt
│       ├── .env.example
│       ├── .gitignore
│       ├── test-log.md
│       └── README.md
└── 5-Reflection/
    └── README.md
```

---

## Technical Skills

- **Programming & Data Analysis:** Python 3, Pandas, CSV validation, edge-case & missing-data handling
- **Generative AI & Prompt Engineering:** Groq API (`openai/gpt-oss-120b`), structured JSON prompting, prompt iteration (`v1` -> `v2`), anti-hallucination grounding, multi-tool prompt evaluation
- **Web App & Visualization:** Streamlit, Altair interactive charts
- **Testing & Quality Assurance:** `pytest`, `unittest.mock`, Streamlit `AppTest`, code debugging
- **Responsible AI & Security:** Date-grounding verification, chemical-name redaction guardrails, environment variable / secrets management (`.env`, `st.secrets`, `.gitignore`)

---

## Project Overview (`AI-49: Weather Report & Farm Advisory`)

Farmers and outdoor workers need clear, actionable guidance on **irrigation**, **spraying suitability**, and **outdoor fieldwork** without having to interpret raw weather spreadsheets or risk AI-hallucinated forecasts.

**AI-49** combines **deterministic Pandas analytics** with **date-grounded Groq LLM generation**:
1. **Pandas computes all numbers and flags first** (`weather_logic.py`) — averages, totals, missing calendar dates, `NaN` sensor counts, heavy rain days (`> 64.5 mm`), and extreme heat days (`> 40.0 °C`).
2. **Groq AI receives only filtered rows** (`ai_service.py`) — never the entire CSV — to generate plain-English weekly summaries, structured day-wise advisories, and regional-language translations.
3. **Python post-processing enforces Responsible AI** — rejecting any out-of-range AI dates and redacting specific chemical/pesticide names.

---

## Project Features

- **CSV Upload & Bundled Sample Dataset:** Accepts custom weather CSVs or loads `data/weather_daily.csv` (210 synthetic rows across `Coimbatore`, `Nashik`, and `Ludhiana`).
- **Location & Date-Range Filtering:** Interactive selectors with automatic detection of skipped calendar dates and `NaN` sensor readings.
- **Pandas KPIs & Weekly Summary Table:** Displays Recorded Days, Peak Max Temp, Total Rainfall, Heavy Rain Days (`> 64.5 mm`), and Extreme Heat Days (`> 40 °C`).
- **Interactive Altair Charts:** Temperature line chart with `40 °C` threshold rule & heat-day markers, plus rainfall bar chart highlighting `> 64.5 mm` heavy rain days.
- **AI Weekly Summary & Day-Wise Advisories:** Generates farmer-friendly summaries and structured advisories for irrigation, spraying, and outdoor work via Groq API.
- **Regional Language Translation:** Translates the English summary and advisory table into `Tamil`, `Hindi`, `Telugu`, `Marathi`, `Kannada`, `Bengali`, `Gujarati`, or `Punjabi`.
- **Responsible AI Guardrails:** Historical-data (non-forecast) banner, strict date validation, and chemical-term redaction.

---

## Technologies Used

- **Python** (`>= 3.10` recommended; verified on Python `3.12.10`)
- **Streamlit** (`>= 1.36.0`)
- **Pandas** (`>= 2.2.0`)
- **Altair** (`>= 5.3.0`)
- **Groq Python SDK** (`>= 0.11.0`)
- **python-dotenv** (`>= 1.0.1`)
- **pytest** (`>= 8.0.0`)

---

## Installation Instructions

1. **Clone the repository and navigate into the mini-project folder:**
   ```bash
   git clone https://github.com/Bharathvaj-karthikeyan/My_AI_hallacunication_report_44110940.git
   cd My_AI_hallacunication_report_44110940/4-Mini-Project/AI-49-Weather-Farm-Advisory
   ```

2. **Create and activate a virtual environment:**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
   *(On macOS/Linux: `source .venv/bin/activate`)*

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

---

## Environment Variable Setup

1. Copy `.env.example` to `.env` inside `4-Mini-Project/AI-49-Weather-Farm-Advisory/`:
   ```powershell
   Copy-Item .env.example .env
   ```
2. Open `.env` and add your valid Groq API key from [console.groq.com](https://console.groq.com/keys):
   ```env
   GROQ_API_KEY=your_groq_api_key_here
   GROQ_MODEL=openai/gpt-oss-120b
   ```
3. For Streamlit Community Cloud deployment, add `GROQ_API_KEY` and `GROQ_MODEL` in **App Settings -> Secrets** instead of committing `.env`.

---

## How to Run the Application & Tests

From inside `4-Mini-Project/AI-49-Weather-Farm-Advisory/`:

- **Run the Streamlit app:**
  ```bash
  streamlit run app.py
  ```
- **Run the automated test suite:**
  ```bash
  python -m pytest -v
  ```
  *(Verified locally: **14 / 14 tests PASSED** in Python 3.12.10 using mocked Groq responses for AI tests; live Groq calls require a valid active `GROQ_API_KEY`.)*

---

## Portfolio Sections

| Section | Folder | Contents |
|---|---|---|
| **1. Prompt Engineering** | [`1-Prompt-Templates/`](1-Prompt-Templates/README.md) | 5 Before/After prompt templates with scoring rubric, plus `Tool_Comparison.pdf` and `Hallucination_Log.pdf` |
| **2. AI Coding** | [`2-AI-Coding/`](2-AI-Coding/README.md) | Project code sample, AI-assisted workflow, 2 real bugs identified & fixed in `ai_service.py`, and `pytest` evidence |
| **3. AI Productivity** | [`3-Productivity/`](3-Productivity/README.md) | Weather report summary, AI-generated stakeholder email, and 8-slide presentation outline |
| **4. Mini-Project (AI-49)** | [`4-Mini-Project/AI-49-Weather-Farm-Advisory/`](4-Mini-Project/AI-49-Weather-Farm-Advisory/README.md) | Complete Streamlit + Pandas + Groq application, prompts, sample CSV, and 14 automated tests |
| **5. Reflection** | [`5-Reflection/`](5-Reflection/README.md) | First-person student reflection on learnings, prompt engineering, debugging, challenges, and next steps |

---

## Live Application & Screenshots

- **Live Streamlit App:** [https://aiweathergit-mkesqxnj8sjkruevcpjgbm.streamlit.app/](https://aiweathergit-mkesqxnj8sjkruevcpjgbm.streamlit.app/)
- **Screenshots:** No UI screenshot image files are currently stored in this repository; please use the live Streamlit URL above to inspect the rendered dashboard, or capture screenshots into a `screenshots/` folder before final submission if required.
