"""Streamlit dashboard for the AI Freelancing Assistant."""

from __future__ import annotations

import html
import json
import os
from typing import Any

import streamlit as st
import streamlit.components.v1 as components

from agent import FreelancingAssistant
from storage import get_recent_records, load_records, save_record


RUPEE_SYMBOL = "\u20B9"


st.set_page_config(
    page_title="AI Freelance Agent",
    layout="wide",
)


def load_styles() -> None:
    """Inject small custom styles for a cleaner dashboard."""
    st.markdown(
        """
        <style>
            .card {
                background: #ffffff;
                border: 1px solid #e5e7eb;
                border-radius: 16px;
                padding: 18px;
                box-shadow: 0 6px 20px rgba(15, 23, 42, 0.06);
                margin-bottom: 16px;
            }
            .metric-card {
                background: linear-gradient(180deg, #ffffff 0%, #f8fafc 100%);
                border: 1px solid #e2e8f0;
                border-radius: 16px;
                padding: 18px;
                min-height: 120px;
            }
            .metric-label {
                color: #64748b;
                font-size: 0.85rem;
                margin-bottom: 8px;
            }
            .metric-value {
                font-size: 1.4rem;
                font-weight: 700;
                color: #0f172a;
            }
            .badge {
                display: inline-block;
                padding: 6px 12px;
                border-radius: 999px;
                font-size: 0.85rem;
                font-weight: 700;
            }
            .badge-high {
                background: #dcfce7;
                color: #166534;
            }
            .badge-medium {
                background: #fef3c7;
                color: #92400e;
            }
            .badge-low {
                background: #fee2e2;
                color: #991b1b;
            }
            .saved-table {
                width: 100%;
                border-collapse: collapse;
                margin-top: 10px;
                background: #ffffff;
                border-radius: 12px;
                overflow: hidden;
            }
            .saved-table th {
                text-align: left;
                background: #0f172a;
                color: white;
                padding: 12px;
            }
            .saved-table td {
                padding: 12px;
                border-bottom: 1px solid #e5e7eb;
                vertical-align: top;
            }
            .row-high {
                border-left: 6px solid #16a34a;
            }
            .row-low {
                border-left: 6px solid #dc2626;
            }
            .row-medium {
                border-left: 6px solid #d97706;
            }
            .small-muted {
                color: #64748b;
                font-size: 0.9rem;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


@st.cache_resource
def get_agent() -> FreelancingAssistant:
    """Create a cached agent instance for the current Streamlit session."""
    return FreelancingAssistant()


def get_badge_class(category: str) -> str:
    """Map category text to a CSS class."""
    normalized = (category or "").upper()
    if normalized == "HIGH VALUE":
        return "badge badge-high"
    if normalized == "LOW":
        return "badge badge-low"
    return "badge badge-medium"


def render_metric_card(label: str, value: str) -> None:
    """Render a simple metric card."""
    st.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-label">{html.escape(label)}</div>
            <div class="metric-value">{html.escape(value)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_copy_button(text: str) -> None:
    """Render a browser-side copy button for proposal text."""
    safe_text = json.dumps(text)
    components.html(
        f"""
        <div style="margin-top: 8px; margin-bottom: 8px;">
            <button
                onclick='navigator.clipboard.writeText({safe_text})'
                style="
                    background:#0f172a;
                    color:white;
                    border:none;
                    border-radius:10px;
                    padding:10px 14px;
                    cursor:pointer;
                    font-weight:600;
                "
            >
                Copy Proposal
            </button>
        </div>
        """,
        height=52,
    )


def render_delivery_plan(delivery_plan: dict[str, Any]) -> None:
    """Render delivery plan details in a card."""
    deliverables = delivery_plan.get("deliverables", [])
    timeline = delivery_plan.get("timeline", "Not available")
    key_features = delivery_plan.get("key_features", [])

    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.subheader("Delivery Plan")
    st.markdown("**Deliverables**")
    for item in deliverables:
        st.markdown(f"- {item}")

    st.markdown(f"**Timeline:** {timeline}")
    st.markdown("**Key Features**")
    for item in key_features:
        st.markdown(f"- {item}")
    st.markdown("</div>", unsafe_allow_html=True)


def render_analysis_result(result: dict[str, Any]) -> None:
    """Display analysis results in a clean dashboard layout."""
    pricing = result.get("pricing", {})
    category = result.get("category", "MEDIUM")

    left_col, right_col = st.columns([1.25, 1])

    with left_col:
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.subheader("Job Overview")
        st.markdown(f"**Job Type:** {result.get('job_type', 'Not available')}")
        st.markdown(f"**Client Goal:** {result.get('client_goal', 'Not available')}")
        st.markdown(f"**Urgency:** {result.get('urgency_level', 'Not available')}")
        st.markdown(
            f"**Skills:** {', '.join(result.get('required_skills', [])) or 'Not available'}"
        )
        st.markdown(
            f"**Keywords:** {', '.join(result.get('keywords', [])) or 'Not available'}"
        )
        st.markdown(
            f'<span class="{get_badge_class(category)}">{html.escape(category)}</span>',
            unsafe_allow_html=True,
        )
        st.markdown("</div>", unsafe_allow_html=True)

        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.subheader("Proposal")
        st.write(result.get("proposal", "Not available"))
        render_copy_button(result.get("proposal", ""))
        st.markdown("</div>", unsafe_allow_html=True)

        render_delivery_plan(result.get("delivery_plan", {}))

    with right_col:
        score_col, price_col = st.columns(2)
        with score_col:
            render_metric_card("Score", f"{result.get('quality_score', 'N/A')}/10")
        with price_col:
            ideal_price = pricing.get("ideal_inr", "N/A")
            render_metric_card("Ideal Price", f"{RUPEE_SYMBOL}{ideal_price}")

        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.subheader("Pricing")
        st.markdown(
            f"**Range:** {RUPEE_SYMBOL}{pricing.get('minimum_inr', 'N/A')} - {RUPEE_SYMBOL}{pricing.get('ideal_inr', 'N/A')}"
        )
        st.markdown(f"**Reason:** {pricing.get('reason', 'Not available')}")
        st.markdown("</div>", unsafe_allow_html=True)

        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.subheader("Client Quality")
        st.markdown(f"**Budget:** {result.get('budget_analysis', 'Not available')}")
        st.markdown(f"**Job Clarity:** {result.get('job_clarity', 'Not available')}")
        st.markdown(f"**Profit Potential:** {result.get('profit_potential', 'Not available')}")
        st.markdown(f"**Competition Level:** {result.get('competition_level', 'Not available')}")
        st.markdown(f"**Final Decision:** {result.get('final_decision', 'Not available')}")
        st.markdown("**Red Flags**")
        for item in result.get("red_flags", []):
            st.markdown(f"- {item}")
        st.markdown("</div>", unsafe_allow_html=True)


def filter_saved_jobs(
    records: list[dict[str, Any]], query: str, category: str
) -> list[dict[str, Any]]:
    """Filter saved jobs by search text and category."""
    filtered = records

    if query.strip():
        query_lower = query.lower()
        filtered = [
            item
            for item in filtered
            if query_lower in item.get("job_description", "").lower()
            or query_lower in item.get("client_goal", "").lower()
            or query_lower in item.get("job_type", "").lower()
        ]

    if category != "All":
        filtered = [item for item in filtered if item.get("category", "") == category]

    return list(reversed(filtered))


def render_saved_jobs_table(records: list[dict[str, Any]]) -> None:
    """Render saved jobs in a table with row highlighting."""
    if not records:
        st.info("No saved jobs found.")
        return

    rows = []
    for item in records:
        category = item.get("category", "MEDIUM")
        row_class = "row-medium"
        if category == "HIGH VALUE":
            row_class = "row-high"
        elif category == "LOW":
            row_class = "row-low"

        job_preview = html.escape(item.get("job_description", "Not available")[:140])
        price = item.get("pricing", {}).get("ideal_inr", "N/A")
        rows.append(
            f"""
            <tr class="{row_class}">
                <td>{job_preview}</td>
                <td>{html.escape(str(item.get('quality_score', 'N/A')))} / 10</td>
                <td>{RUPEE_SYMBOL}{html.escape(str(price))}</td>
                <td>{html.escape(item.get('timestamp', 'Not available'))}</td>
            </tr>
            """
        )

    st.markdown(
        """
        <table class="saved-table">
            <thead>
                <tr>
                    <th>Job</th>
                    <th>Score</th>
                    <th>Price</th>
                    <th>Time</th>
                </tr>
            </thead>
            <tbody>
        """
        + "".join(rows)
        + """
            </tbody>
        </table>
        """,
        unsafe_allow_html=True,
    )


def show_analyze_page(agent: FreelancingAssistant) -> None:
    """Render the Analyze Job page."""
    st.title("AI Freelance Agent")
    st.caption(
        "Analyze freelance jobs safely. This assistant never auto-applies or auto-sends proposals."
    )

    job_text = st.text_area(
        "Paste a Fiverr or Upwork job description",
        height=240,
        placeholder="Paste the full job description here...",
    )

    if st.button("Analyze", type="primary", use_container_width=True):
        if not job_text.strip():
            st.warning("Please paste a job description first.")
            return

        with st.spinner("Analyzing job..."):
            try:
                result = agent.analyze_and_prepare(
                    job_description=job_text,
                    memory=get_recent_records(limit=5),
                )
                save_record({"job_description": job_text, **result})
                st.session_state["latest_analysis"] = result
                st.success("Analysis complete. Saved to local storage.")
            except Exception as exc:
                st.error(f"Could not analyze the job: {exc}")
                return

    latest_result = st.session_state.get("latest_analysis")
    if latest_result:
        render_analysis_result(latest_result)


def show_reply_page(agent: FreelancingAssistant) -> None:
    """Render the Client Reply Generator page."""
    st.title("AI Freelance Agent")
    st.caption("Draft a professional reply for human review before sending.")

    job_description = st.text_area(
        "Original job description",
        height=180,
        placeholder="Paste the original job description here...",
        key="reply_job_description",
    )
    client_message = st.text_area(
        "Client message",
        height=160,
        placeholder="Paste the client's message here...",
        key="client_message",
    )

    if st.button("Generate Reply", type="primary", use_container_width=True):
        if not job_description.strip() or not client_message.strip():
            st.warning("Please enter both the job description and client message.")
            return

        with st.spinner("Generating reply..."):
            try:
                result = agent.generate_client_reply(
                    job_description=job_description,
                    client_message=client_message,
                    memory=get_recent_records(limit=5),
                )
                st.session_state["latest_reply"] = result
                st.success("Reply generated.")
            except Exception as exc:
                st.error(f"Could not generate the reply: {exc}")
                return

    latest_reply = st.session_state.get("latest_reply")
    if latest_reply:
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.subheader("Client Reply")
        st.write(latest_reply.get("reply", "Not available"))
        st.markdown(f"**Tone:** {latest_reply.get('tone', 'Not available')}")
        st.markdown(f"**Goal:** {latest_reply.get('goal', 'Not available')}")
        st.markdown("</div>", unsafe_allow_html=True)


def show_saved_jobs_page() -> None:
    """Render the saved jobs page."""
    st.title("AI Freelance Agent")
    st.caption("Search and review saved jobs from local JSON storage.")

    records = load_records()

    filter_col, category_col = st.columns([2, 1])
    with filter_col:
        query = st.text_input("Search jobs", placeholder="Search by job text, goal, or type")
    with category_col:
        category = st.selectbox("Filter category", ["All", "HIGH VALUE", "MEDIUM", "LOW"])

    filtered_records = filter_saved_jobs(records, query, category)

    st.markdown(
        f'<p class="small-muted">Showing {len(filtered_records)} saved job(s).</p>',
        unsafe_allow_html=True,
    )
    render_saved_jobs_table(filtered_records)


def main() -> None:
    """Launch the Streamlit app."""
    load_styles()

    st.sidebar.title("AI Freelance Agent")
    page = st.sidebar.radio(
        "Menu",
        ["Analyze Job", "Client Reply Generator", "View Saved Jobs"],
    )

    if not (os.getenv("GROQ_API_KEY") or os.getenv("HF_API_KEY")):
        st.error(
            "Missing AI credentials. Set GROQ_API_KEY or HF_API_KEY before running the app."
        )
        st.stop()

    try:
        agent = get_agent()
    except Exception as exc:
        st.error(f"Could not initialize the agent: {exc}")
        st.stop()

    if page == "Analyze Job":
        show_analyze_page(agent)
    elif page == "Client Reply Generator":
        show_reply_page(agent)
    else:
        show_saved_jobs_page()


if __name__ == "__main__":
    main()
