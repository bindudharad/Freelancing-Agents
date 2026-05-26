"""Helper functions for CLI input and output formatting."""

from __future__ import annotations

from typing import Any


RUPEE_SYMBOL = "\u20B9"


def read_multiline_block(title: str) -> str:
    """Read multiline text until the user enters an empty line."""
    print(f"\n{title}")
    print("(Press Enter on an empty line when finished)\n")

    lines: list[str] = []
    while True:
        line = input()
        if not line.strip():
            break
        lines.append(line)

    return "\n".join(lines).strip()


def read_job_descriptions() -> list[str]:
    """Read one or more job descriptions from the terminal."""
    print("\nPaste one or more job descriptions.")
    print("Use a line containing only ### to separate multiple jobs.")
    print("Press Enter on an empty line after the last job.\n")

    jobs: list[str] = []
    current_lines: list[str] = []

    while True:
        line = input()

        if not line.strip():
            if current_lines:
                jobs.append("\n".join(current_lines).strip())
            break

        if line.strip() == "###":
            if current_lines:
                jobs.append("\n".join(current_lines).strip())
                current_lines = []
            continue

        current_lines.append(line)

    return [job for job in jobs if job]


def read_client_message_input() -> tuple[str, str]:
    """Read the original job description and a client message."""
    job_description = read_multiline_block("Paste the original job description:")
    client_message = read_multiline_block("Paste the client message:")
    return job_description, client_message


def format_analysis_result(result: dict[str, Any]) -> str:
    """Format an analyzed job result for CLI output."""
    pricing = result.get("pricing", {})
    delivery_plan = result.get("delivery_plan", {})
    red_flags = result.get("red_flags", [])
    deliverables = delivery_plan.get("deliverables", [])
    key_features = delivery_plan.get("key_features", [])

    red_flags_text = "\n".join(f"- {item}" for item in red_flags) or "- None"
    delivery_lines = []

    for item in deliverables:
        delivery_lines.append(f"- Deliverable: {item}")

    timeline = delivery_plan.get("timeline")
    if timeline:
        delivery_lines.append(f"- Timeline: {timeline}")

    for item in key_features:
        delivery_lines.append(f"- Key feature: {item}")

    delivery_plan_text = "\n".join(delivery_lines) or "- Not available"

    return f"""
-----------------------------------
JOB TYPE:
{result.get("job_type", "Not available")}

CLIENT GOAL:
{result.get("client_goal", "Not available")}

QUALITY SCORE: {result.get("quality_score", "N/A")}/10
CATEGORY: {result.get("category", "Not available")}

BUDGET ANALYSIS:
Budget: {result.get("budget_analysis", "Not available")}
Job clarity: {result.get("job_clarity", "Not available")}
Profit potential: {result.get("profit_potential", "Not available")}
Competition level: {result.get("competition_level", "Not available")}

RED FLAGS:
{red_flags_text}

SUGGESTED PRICE:
{RUPEE_SYMBOL}{pricing.get("minimum_inr", "N/A")} - {RUPEE_SYMBOL}{pricing.get("ideal_inr", "N/A")}

PRICING REASON:
{pricing.get("reason", "Not available")}

PROPOSAL:
{result.get("proposal", "Not available")}

DELIVERY PLAN:
{delivery_plan_text}

FINAL DECISION:
{result.get("final_decision", "Not available")}
-----------------------------------
""".strip()


def format_reply_result(result: dict[str, Any]) -> str:
    """Format a generated client reply."""
    return f"""
========== Client Reply ==========
Reply:
{result.get("reply", "Not available")}

Tone:
{result.get("tone", "Not available")}

Goal:
{result.get("goal", "Not available")}
""".strip()


def print_saved_jobs(records: list[dict[str, Any]]) -> None:
    """Print a compact list of saved jobs."""
    if not records:
        print("\nNo saved jobs found.")
        return

    print(f"\nSaved jobs: {len(records)}")
    for index, record in enumerate(records, start=1):
        print(f"\n[{index}] {record.get('timestamp', 'No timestamp')}")
        print(f"Job type: {record.get('job_type', 'Unknown')}")
        print(f"Client goal: {record.get('client_goal', 'Unknown')}")
        print(f"Quality score: {record.get('quality_score', 'N/A')}/10")
        print(f"Decision: {record.get('final_decision', 'Unknown')}")
