"""CLI entry point for the AI Freelancing Assistant System."""

from datetime import datetime

from agent import FreelancingAssistant
from agent import build_sheet_tracking_data
from sheets import save_to_sheets
from storage import get_recent_records, load_records, save_record
from utils import (
    format_analysis_result,
    format_reply_result,
    print_saved_jobs,
    read_client_message_input,
    read_job_descriptions,
)


def show_menu() -> str:
    """Display the main CLI menu."""
    print("\n=== AI Freelancing Assistant ===")
    print("1. Analyze new job")
    print("2. Generate client reply")
    print("3. View saved jobs")
    print("4. Exit")
    return input("\nChoose an option: ").strip()


def handle_analyze_job(agent: FreelancingAssistant) -> None:
    """Analyze one or more jobs entered in the terminal."""
    job_descriptions = read_job_descriptions()

    if not job_descriptions:
        print("\nNo job description was entered.")
        return

    recent_memory = get_recent_records(limit=5)

    for index, job_description in enumerate(job_descriptions, start=1):
        print(f"\nAnalyzing job {index}/{len(job_descriptions)}...\n")
        result = agent.analyze_and_prepare(job_description, recent_memory)

        print(format_analysis_result(result))

        record = {
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "job_description": job_description,
            **result,
        }
        saved_path = save_record(record)
        print(f"\nSaved to local storage: {saved_path}")

        sheets_saved = save_to_sheets(build_sheet_tracking_data(record))
        if sheets_saved:
            print("Saved to Google Sheets.")
        else:
            print("Google Sheets save skipped or failed. Check logs/configuration.")

        recent_memory = get_recent_records(limit=5)


def handle_client_reply(agent: FreelancingAssistant) -> None:
    """Generate a client reply from a saved context."""
    job_description, client_message = read_client_message_input()

    if not job_description or not client_message:
        print("\nJob description and client message are required.")
        return

    recent_memory = get_recent_records(limit=5)
    reply_result = agent.generate_client_reply(
        job_description=job_description,
        client_message=client_message,
        memory=recent_memory,
    )

    print(format_reply_result(reply_result))


def handle_view_saved_jobs() -> None:
    """Print a short summary of saved job records."""
    records = load_records()
    print_saved_jobs(records)


def main() -> None:
    """Start the CLI application."""
    try:
        agent = FreelancingAssistant()
    except ValueError as exc:
        print(f"\nSetup error: {exc}")
        print("Set GROQ_API_KEY or HF_API_KEY and run again.")
        return

    while True:
        choice = show_menu()

        if choice == "1":
            handle_analyze_job(agent)
        elif choice == "2":
            handle_client_reply(agent)
        elif choice == "3":
            handle_view_saved_jobs()
        elif choice == "4":
            print("\nExiting.")
            break
        else:
            print("\nInvalid option. Please choose 1, 2, 3, or 4.")


if __name__ == "__main__":
    main()
