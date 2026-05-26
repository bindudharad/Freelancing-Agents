"""Shared free AI backend using Groq first and Hugging Face as fallback."""

from __future__ import annotations

import os
import time
from typing import Optional

from groq import Groq
from huggingface_hub import InferenceClient


GROQ_MODEL = "llama3-70b-8192"
HF_MODEL = "mistralai/Mistral-7B-Instruct-v0.1"
MAX_PROVIDER_RETRIES = 2


def has_backend_credentials() -> bool:
    """Return True when at least one supported free provider key is available."""
    return bool(os.getenv("GROQ_API_KEY") or os.getenv("HF_API_KEY"))


def get_groq_client() -> Groq:
    """Create the Groq client from the GROQ_API_KEY environment variable."""
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise ValueError("GROQ_API_KEY is missing.")
    return Groq(api_key=api_key)


def get_hf_client() -> InferenceClient:
    """Create the Hugging Face client from the HF_API_KEY environment variable."""
    api_key = os.getenv("HF_API_KEY")
    if not api_key:
        raise ValueError("HF_API_KEY is missing.")
    return InferenceClient(token=api_key)


def generate_groq_response(prompt: str) -> str:
    """
    Generate a response using Groq.

    This is the primary AI provider because it is fast and inexpensive for this use case.
    """
    client = get_groq_client()
    last_error: Optional[Exception] = None

    for attempt in range(1, MAX_PROVIDER_RETRIES + 1):
        try:
            response = client.chat.completions.create(
                model=GROQ_MODEL,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,
            )
            return response.choices[0].message.content or ""
        except Exception as exc:
            last_error = exc
            if attempt < MAX_PROVIDER_RETRIES:
                time.sleep(1)

    raise RuntimeError(f"Groq failed after retry: {last_error}")


def generate_hf_response(prompt: str) -> str:
    """
    Generate a response using Hugging Face.

    This is the backup provider used only when Groq is unavailable or fails.
    """
    client = get_hf_client()
    last_error: Optional[Exception] = None

    for attempt in range(1, MAX_PROVIDER_RETRIES + 1):
        try:
            return client.text_generation(
                prompt=prompt,
                model=HF_MODEL,
                max_new_tokens=900,
                temperature=0.3,
                return_full_text=False,
            )
        except Exception as exc:
            last_error = exc
            if attempt < MAX_PROVIDER_RETRIES:
                time.sleep(1)

    raise RuntimeError(f"Hugging Face failed after retry: {last_error}")


def get_ai_response(prompt: str) -> str:
    """
    Get a response with automatic failover.

    Flow:
    1. Try Groq first
    2. If Groq fails, try Hugging Face
    3. Raise a clear error if both fail
    """
    groq_error: Optional[Exception] = None

    try:
        return generate_groq_response(prompt)
    except Exception as exc:
        groq_error = exc

    try:
        return generate_hf_response(prompt)
    except Exception as hf_error:
        raise RuntimeError(
            f"Groq failed ({groq_error}) and Hugging Face fallback failed ({hf_error})."
        ) from hf_error
