"""Google Sheets tracking helpers for the AI Freelancing Assistant System."""

from __future__ import annotations

import json
import logging
import time
from pathlib import Path

import gspread
from oauth2client.service_account import ServiceAccountCredentials


CONFIG_FILE = Path("sheets_config.json")
DEFAULT_WORKSHEET = "Jobs"
MAX_RETRIES = 3
HEADER_ROW = ["Time", "Job", "Type", "Score", "Category", "Price", "Decision", "Proposal"]


logging.basicConfig(
    filename="sheets.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


def load_sheets_config() -> dict[str, str]:
    """Load spreadsheet settings from a local JSON config file."""
    if not CONFIG_FILE.exists():
        raise FileNotFoundError(
            "sheets_config.json not found. Create it from sheets_config.example.json."
        )

    data = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
    return {
        "spreadsheet_id": data["spreadsheet_id"],
        "credentials_file": data["credentials_file"],
        "worksheet_name": data.get("worksheet_name", DEFAULT_WORKSHEET),
    }


def get_worksheet():
    """Authenticate with Google Sheets and return the configured worksheet."""
    config = load_sheets_config()
    scopes = [
        "https://spreadsheets.google.com/feeds",
        "https://www.googleapis.com/auth/drive",
    ]
    credentials = ServiceAccountCredentials.from_json_keyfile_name(
        config["credentials_file"],
        scopes,
    )
    client = gspread.authorize(credentials)
    spreadsheet = client.open_by_key(config["spreadsheet_id"])

    try:
        worksheet = spreadsheet.worksheet(config["worksheet_name"])
    except gspread.WorksheetNotFound:
        worksheet = spreadsheet.add_worksheet(
            title=config["worksheet_name"],
            rows=1000,
            cols=8,
        )

    ensure_headers(worksheet)
    return worksheet


def ensure_headers(worksheet) -> None:
    """Make sure the first row contains the expected column headers."""
    current_headers = worksheet.row_values(1)
    if current_headers != HEADER_ROW:
        worksheet.update("A1:H1", [HEADER_ROW])


def is_duplicate_entry(worksheet, data: dict[str, str]) -> bool:
    """Check the most recent rows to avoid saving the same job twice."""
    recent_rows = worksheet.get_all_values()[-200:]
    target_signature = [
        data["job"],
        data["type"],
        data["score"],
        data["category"],
        data["price"],
        data["decision"],
        data["proposal"],
    ]

    for row in recent_rows:
        if len(row) < 8:
            continue
        if row[1:8] == target_signature:
            return True

    return False


def format_row(worksheet, row_number: int, category: str) -> None:
    """Apply simple row colors based on the job category."""
    normalized = (category or "").upper()
    background_color = {"red": 1.0, "green": 1.0, "blue": 1.0}

    if normalized == "HIGH VALUE":
        background_color = {"red": 0.86, "green": 0.96, "blue": 0.88}
    elif normalized == "LOW":
        background_color = {"red": 0.98, "green": 0.88, "blue": 0.88}

    worksheet.format(
        f"A{row_number}:H{row_number}",
        {"backgroundColor": background_color},
    )


def append_row_with_retry(worksheet, row_data: list[str], category: str) -> bool:
    """Append a row with a small retry loop for reliability."""
    last_error: Exception | None = None

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            worksheet.append_row(row_data, value_input_option="USER_ENTERED")
            row_number = len(worksheet.get_all_values())
            format_row(worksheet, row_number, category)
            return True
        except Exception as exc:
            last_error = exc
            logger.warning("Sheets append attempt %s failed: %s", attempt, exc)
            if attempt < MAX_RETRIES:
                time.sleep(attempt)

    logger.error("Failed to append row after retries: %s", last_error)
    return False


def save_to_sheets(data: dict[str, str]) -> bool:
    """
    Save one analyzed job to Google Sheets.

    Returns True when a new row is saved.
    Returns False if the row is a duplicate or if setup/API errors occur.
    """
    try:
        worksheet = get_worksheet()

        if is_duplicate_entry(worksheet, data):
            logger.info("Duplicate row skipped for job: %s", data.get("job", ""))
            return False

        row_data = [
            data["time"],
            data["job"],
            data["type"],
            data["score"],
            data["category"],
            data["price"],
            data["decision"],
            data["proposal"],
        ]
        success = append_row_with_retry(worksheet, row_data, data["category"])

        if success:
            logger.info("Saved job to Google Sheets: %s", data.get("job", ""))

        return success
    except Exception as exc:
        logger.error("save_to_sheets failed: %s", exc)
        return False
