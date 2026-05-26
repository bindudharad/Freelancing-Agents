"""Local JSON storage helpers for the AI Freelancing Assistant System."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any


DATA_FILE = Path("saved_jobs.json")


def load_records() -> list[dict[str, Any]]:
    """Load all saved records from disk."""
    if not DATA_FILE.exists():
        return []

    try:
        data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
        if isinstance(data, list):
            return data
    except json.JSONDecodeError:
        pass

    return []


def save_record(record: dict[str, Any]) -> str:
    """Append a new record to the local JSON file."""
    records = load_records()
    record_to_save = {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        **record,
    }
    records.append(record_to_save)
    DATA_FILE.write_text(json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8")
    return str(DATA_FILE.resolve())


def get_recent_records(limit: int = 5) -> list[dict[str, Any]]:
    """Return a small slice of recent records for lightweight memory."""
    return load_records()[-limit:]
