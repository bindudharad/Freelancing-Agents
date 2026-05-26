"""AI logic for the freelancing assistant using Groq with Hugging Face fallback."""

from __future__ import annotations

import json
from typing import Any

from ai_backend import get_ai_response
from prompts import (
    CLIENT_REPLY_PROMPT,
    DELIVERY_PLAN_PROMPT,
    MAIN_ANALYSIS_PROMPT,
    PROPOSAL_GENERATION_PROMPT,
)


class FreelancingAssistant:
    """Small wrapper around the shared Groq/Hugging Face backend."""

    def __init__(self) -> None:
        """Validate that at least one backend provider is configured."""
        self._validate_backend_setup()

    def _validate_backend_setup(self) -> None:
        """Check that at least one free AI provider key is available."""
        from ai_backend import has_backend_credentials

        if not has_backend_credentials():
            raise ValueError("Missing AI credentials. Set GROQ_API_KEY or HF_API_KEY.")

    def _call_ai_json(self, instructions: str, payload: dict[str, Any]) -> dict[str, Any]:
        """
        Send one structured prompt to the shared backend and parse JSON output.

        The same helper is used for Groq and Hugging Face so the rest of the app
        does not care which provider answered.
        """
        prompt = build_prompt(instructions, payload)
        raw_text = get_ai_response(prompt)
        return parse_json_response(raw_text)

    def analyze_and_prepare(
        self, job_description: str, memory: list[dict[str, Any]] | None = None
    ) -> dict[str, Any]:
        """
        Analyze the job, then generate a proposal and delivery plan.

        The final returned object keeps the same top-level shape expected by the
        CLI, Streamlit dashboard, JSON storage, and Google Sheets tracker.
        """
        shared_memory = memory or []
        analysis_payload = {
            "job_description": job_description,
            "memory": shared_memory,
        }
        analysis = self._call_ai_json(MAIN_ANALYSIS_PROMPT, analysis_payload)

        proposal_payload = {
            "job_description": job_description,
            "analysis": analysis,
            "memory": shared_memory,
        }
        proposal_result = self._call_ai_json(PROPOSAL_GENERATION_PROMPT, proposal_payload)

        delivery_payload = {
            "job_description": job_description,
            "analysis": analysis,
        }
        delivery_result = self._call_ai_json(DELIVERY_PLAN_PROMPT, delivery_payload)

        return {
            **analysis,
            "proposal": proposal_result.get("proposal", ""),
            "delivery_plan": delivery_result.get("delivery_plan", {}),
        }

    def generate_client_reply(
        self,
        job_description: str,
        client_message: str,
        memory: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """Generate a short client reply designed to move the deal forward."""
        payload = {
            "job_description": job_description,
            "client_message": client_message,
            "memory": memory or [],
        }
        return self._call_ai_json(CLIENT_REPLY_PROMPT, payload)


def build_prompt(instructions: str, payload: dict[str, Any]) -> str:
    """Build one text prompt that works well across Groq and Hugging Face."""
    return f"""
{instructions}

Input JSON:
{json.dumps(payload, indent=2)}

Return only valid JSON.
""".strip()


def parse_json_response(raw_text: str) -> dict[str, Any]:
    """
    Parse JSON from model output.

    Free models sometimes wrap JSON in markdown fences or add extra text.
    This helper extracts the main JSON object to keep the rest of the app stable.
    """
    cleaned = raw_text.strip()
    cleaned = cleaned.replace("```json", "").replace("```", "").strip()

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass

    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start != -1 and end != -1 and end > start:
        candidate = cleaned[start : end + 1]
        return json.loads(candidate)

    raise ValueError("The AI model returned invalid JSON.")


def build_sheet_tracking_data(record: dict[str, Any]) -> dict[str, str]:
    """
    Convert a saved job record into a simple Google Sheets row payload.

    This keeps spreadsheet formatting logic outside the CLI flow.
    """
    pricing = record.get("pricing", {})
    minimum_price = pricing.get("minimum_inr", "N/A")
    ideal_price = pricing.get("ideal_inr", "N/A")
    job_description = record.get("job_description", "").replace("\n", " ").strip()
    client_goal = str(record.get("client_goal", "")).strip()
    combined_job_text = job_description
    if client_goal:
        combined_job_text = f"{job_description} | Goal: {client_goal}"

    short_job = combined_job_text[:120]
    if len(combined_job_text) > 120:
        short_job += "..."

    return {
        "time": record.get("timestamp", ""),
        "job": short_job,
        "type": str(record.get("job_type", "")),
        "score": str(record.get("quality_score", "")),
        "category": str(record.get("category", "")),
        "price": f"INR {minimum_price} - INR {ideal_price}",
        "decision": str(record.get("final_decision", "")),
        "proposal": str(record.get("proposal", "")),
    }
