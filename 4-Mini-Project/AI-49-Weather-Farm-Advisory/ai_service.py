"""Groq API client, prompt loading, date-grounding checks, and translation.

All LLM calls go strictly through the Groq API. Keys are loaded from
st.secrets or .env / environment variables and are never hardcoded.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

import pandas as pd
from dotenv import load_dotenv
from groq import Groq

from weather_logic import prepare_prompt_rows

PROMPTS_DIR = Path(__file__).resolve().parent / "prompts"
DEFAULT_MODEL = "openai/gpt-oss-120b"
FALLBACK_CHAT_MODELS: list[str] = [
    "openai/gpt-oss-120b",
    "openai/gpt-oss-20b",
    "qwen/qwen3.8-27b",
    "allam-2-7b",
]
_NON_CHAT_KEYWORDS = ("whisper", "orpheus", "prompt-guard", "tts", "guard")

# Responsible AI guardrail: avoid naming specific chemical products/ingredients
BANNED_CHEMICAL_TERMS: tuple[str, ...] = (
    "glyphosate",
    "roundup",
    "chlorpyrifos",
    "imidacloprid",
    "paraquat",
    "malathion",
    "mancozeb",
    "carbendazim",
    "cypermethrin",
    "2,4-d",
    "atrazine",
    "ddt",
)


class AIServiceError(Exception):
    """Raised when Groq API configuration, call, or output validation fails."""


def get_groq_config() -> tuple[str | None, str]:
    """Read GROQ_API_KEY and GROQ_MODEL from st.secrets or .env/environment."""
    load_dotenv(override=False)

    api_key: str | None = None
    model: str = os.getenv("GROQ_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL

    # Try Streamlit secrets safely (raises FileNotFoundError if secrets.toml is absent)
    try:
        import streamlit as st

        if "GROQ_API_KEY" in st.secrets:
            api_key = str(st.secrets["GROQ_API_KEY"]).strip()
        if "GROQ_MODEL" in st.secrets:
            model = str(st.secrets["GROQ_MODEL"]).strip() or model
    except Exception:
        pass

    if not api_key:
        env_key = os.getenv("GROQ_API_KEY", "").strip()
        if env_key and env_key != "your_groq_api_key_here":
            api_key = env_key

    if api_key == "your_groq_api_key_here":
        api_key = None

    return api_key, model


def list_available_chat_models(api_key: str | None) -> list[str]:
    """Fetch active chat models from Groq API, falling back to known defaults."""
    if not api_key:
        return list(FALLBACK_CHAT_MODELS)
    try:
        client = Groq(api_key=api_key)
        models = client.models.list().data
        chat_ids = sorted(
            m.id
            for m in models
            if getattr(m, "active", True)
            and not any(k in m.id.lower() for k in _NON_CHAT_KEYWORDS)
        )
        return chat_ids if chat_ids else list(FALLBACK_CHAT_MODELS)
    except Exception:
        return list(FALLBACK_CHAT_MODELS)


def load_prompt_template(filename: str) -> str:
    """Read a prompt template text file from the prompts/ directory."""
    path = PROMPTS_DIR / filename
    if not path.exists():
        raise AIServiceError(f"Prompt file not found: {path}")
    return path.read_text(encoding="utf-8")


def _render_template(template: str, replacements: dict[str, str]) -> str:
    """Substitute {key} placeholders safely without breaking JSON braces."""
    rendered = template
    for key, value in replacements.items():
        rendered = rendered.replace(f"{{{key}}}", value)
    return rendered


def _strip_think_tags(text: str) -> str:
    """Remove optional <think>...</think> reasoning blocks emitted by some models."""
    return re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()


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


def _call_groq(
    prompt: str,
    api_key: str,
    model: str,
    temperature: float = 0.2,
    max_tokens: int = 4096,
) -> str:
    """Send a single prompt to the Groq chat completions API."""
    if not api_key:
        raise AIServiceError(
            "GROQ_API_KEY is not configured. Add it to .env or Streamlit Secrets."
        )
    try:
        client = Groq(api_key=api_key)
        request_kwargs: dict[str, Any] = {
            "model": model,
            "messages": [
                {
                    "role": "system",
                    "content": "You are a careful agricultural weather assistant. Follow grounding and output format rules strictly.",
                },
                {"role": "user", "content": prompt},
            ],
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if "gpt-oss" in model.lower():
            request_kwargs["reasoning_effort"] = "low"

        response = client.chat.completions.create(**request_kwargs)
        content = response.choices[0].message.content
        if not content or not content.strip():
            raise AIServiceError("Groq API returned an empty message.")
        return _strip_think_tags(content)
    except AIServiceError:
        raise
    except Exception as exc:
        msg = str(exc)
        if "invalid_api_key" in msg or "401" in msg:
            raise AIServiceError(
                "Invalid or expired GROQ_API_KEY (401 Unauthorized). "
                "Please generate a valid key at https://console.groq.com/keys and update .env or Streamlit Secrets."
            ) from exc
        if "model_permission_blocked_org" in msg:
            raise AIServiceError(
                f"Model '{model}' is blocked by your Groq organization settings. "
                "Enable it at https://console.groq.com/settings/limits or pick another model in the sidebar."
            ) from exc
        if "model_not_found" in msg:
            raise AIServiceError(
                f"Model '{model}' is not available on your Groq account. "
                "Please select an active model in the sidebar."
            ) from exc
        if "rate_limit_exceeded" in msg or "429" in msg:
            raise AIServiceError(
                "Groq free-tier rate limit reached (tokens per minute). "
                "Please wait ~15-20 seconds or select a shorter date range (e.g., 7 days) and try again."
            ) from exc
        raise AIServiceError(f"Groq API request failed: {exc}") from exc


def generate_weekly_summary(
    location: str,
    start_date: str,
    end_date: str,
    weekly_df: pd.DataFrame,
    total_days: int,
    missing_dates: list[str],
    api_key: str,
    model: str,
) -> str:
    """Generate a grounded weekly weather summary from pandas weekly aggregates."""
    if weekly_df.empty:
        raise AIServiceError("Cannot generate a summary because there are no weekly rows.")

    template = load_prompt_template("weekly_summary.txt")
    missing_note = (
        ", ".join(missing_dates) if missing_dates else "None (all calendar days recorded)"
    )
    prompt = _render_template(
        template,
        {
            "location": location,
            "start_date": start_date,
            "end_date": end_date,
            "total_days": str(total_days),
            "missing_days_note": missing_note,
            "weekly_summary_text": weekly_df.to_string(index=False),
        },
    )
    return _call_groq(prompt, api_key=api_key, model=model, temperature=0.2)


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

        accepted_by_date[item_date] = {
            "date": item_date,
            "flag": flag_lookup.get(item_date, "Normal"),
            "irrigation_advice": str(item.get("irrigation_advice", "Not provided")).strip(),
            "spraying_advice": spraying_text or "Not provided",
            "outdoor_work_advice": str(item.get("outdoor_work_advice", "Not provided")).strip(),
        }

    if dropped_dates:
        warnings.append(
            f"Removed {len(dropped_dates)} AI row(s) with dates outside the selected range: {', '.join(dropped_dates)}."
        )
    if chemical_hits:
        warnings.append(
            f"Responsible AI filter redacted specific chemical mention(s) on: {', '.join(chemical_hits)}."
        )

    missing_from_ai = [d for d in valid_dates if d not in accepted_by_date]
    if missing_from_ai:
        warnings.append(
            f"AI output omitted {len(missing_from_ai)} date(s) from the selected range: {', '.join(missing_from_ai)}."
        )

    ordered_rows = [accepted_by_date[d] for d in valid_dates if d in accepted_by_date]
    advisory_df = pd.DataFrame(ordered_rows)
    return advisory_df, warnings


def generate_daywise_advisories(
    location: str,
    flagged_df: pd.DataFrame,
    api_key: str,
    model: str,
) -> tuple[pd.DataFrame, list[str]]:
    """Generate and date-validate day-wise farm advisories using Groq API."""
    prompt_rows = prepare_prompt_rows(flagged_df)
    if not prompt_rows:
        raise AIServiceError("No weather rows available to generate advisories.")

    template = load_prompt_template("daywise_advisory.txt")
    prompt = _render_template(
        template,
        {
            "location": location,
            "daily_rows_json": json.dumps(prompt_rows, separators=(",", ":")),
        },
    )

    raw_response = _call_groq(prompt, api_key=api_key, model=model, temperature=0.1)
    parsed = _extract_json_object(raw_response)

    advisories = parsed.get("advisories")
    if not isinstance(advisories, list) or not advisories:
        raise AIServiceError("AI output did not contain a valid non-empty 'advisories' list.")

    advisory_df, warnings = validate_and_build_advisory_table(advisories, flagged_df)
    if advisory_df.empty:
        raise AIServiceError(
            "None of the AI advisory dates matched the selected date range."
        )
    return advisory_df, warnings


def translate_report(
    weekly_summary: str,
    advisory_df: pd.DataFrame,
    target_language: str,
    api_key: str,
    model: str,
) -> tuple[str, pd.DataFrame, list[str]]:
    """Translate the weekly summary and day-wise advisories into a regional language."""
    if advisory_df.empty:
        raise AIServiceError("Generate English advisories before translating.")

    template = load_prompt_template("translate_advisory.txt")
    advisories_payload = advisory_df[
        ["date", "irrigation_advice", "spraying_advice", "outdoor_work_advice"]
    ].to_dict(orient="records")

    prompt = _render_template(
        template,
        {
            "target_language": target_language,
            "weekly_summary": weekly_summary,
            "advisories_json": json.dumps(advisories_payload, separators=(",", ":")),
        },
    )

    raw_response = _call_groq(prompt, api_key=api_key, model=model, temperature=0.2)
    parsed = _extract_json_object(raw_response)

    translated_summary = str(parsed.get("translated_summary", "")).strip()
    translated_items = parsed.get("translated_advisories")
    if not translated_summary or not isinstance(translated_items, list):
        raise AIServiceError("Translation JSON was missing 'translated_summary' or 'translated_advisories'.")

    valid_dates = list(advisory_df["date"].astype(str))
    valid_set = set(valid_dates)
    flag_lookup = dict(zip(advisory_df["date"].astype(str), advisory_df["flag"].astype(str)))

    translated_by_date: dict[str, dict[str, str]] = {}
    warnings: list[str] = []
    for item in translated_items:
        if not isinstance(item, dict):
            continue
        item_date = str(item.get("date", "")).strip()
        if item_date not in valid_set:
            warnings.append(f"Ignored out-of-range translated date: {item_date}")
            continue
        translated_by_date[item_date] = {
            "date": item_date,
            "flag": flag_lookup.get(item_date, "Normal"),
            "irrigation_advice": str(item.get("irrigation_advice", "")).strip(),
            "spraying_advice": str(item.get("spraying_advice", "")).strip(),
            "outdoor_work_advice": str(item.get("outdoor_work_advice", "")).strip(),
        }

    ordered = [translated_by_date[d] for d in valid_dates if d in translated_by_date]
    translated_df = pd.DataFrame(ordered)
    if translated_df.empty:
        raise AIServiceError("Translation returned no valid dates matching the advisory table.")

    return translated_summary, translated_df, warnings
