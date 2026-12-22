"""TriageFlow — Streamlit UI.

Run locally:
    streamlit run app.py

Modes:
  - Demo: replays cached results from demo_examples.json (no API calls)
  - Live: sends the ticket through the real pipeline (uses OPENAI_API_KEY)
"""

import html
import json
import os
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).parent
CSS_PATH = BASE_DIR / "static" / "style.css"
DEMO_PATH = BASE_DIR / "demo_examples.json"

PRIORITY_ICON = {"low": "🟢", "medium": "🟡", "high": "🟠", "critical": "🔴"}
CATEGORY_ICON = {
    "network": "🌐",
    "hardware": "🖥️",
    "software": "💾",
    "access": "🔑",
    "other": "📦",
}


def inject_css() -> None:
    if CSS_PATH.exists():
        css = CSS_PATH.read_text(encoding="utf-8")
        st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def normalize(outcome: dict) -> dict:
    outcome = dict(outcome)
    triage = outcome["triage"]
    if hasattr(triage, "model_dump"):
        outcome["triage"] = triage.model_dump()
    elif hasattr(triage, "dict"):
        outcome["triage"] = triage.dict()
    return outcome


def load_demo_examples() -> list[dict]:
    if not DEMO_PATH.exists():
        return []
    return json.loads(DEMO_PATH.read_text(encoding="utf-8"))


def _card(label: str, value: str) -> str:
    return (
        '<div class="triage-card">'
        f'<div class="label">{html.escape(label)}</div>'
        f'<div class="value">{html.escape(value)}</div>'
        "</div>"
    )


def render_outcome(outcome: dict) -> None:
    t = outcome["triage"]
    action = outcome["action"]

    cards = [
        _card("Category", f"{CATEGORY_ICON.get(t['category'], '')} {t['category']}"),
        _card("Priority", f"{PRIORITY_ICON.get(t['priority'], '')} {t['priority']}"),
        _card("Confidence", f"{t['confidence']:.2f}"),
        _card("Action", "🚨 Escalate" if action == "escalate" else "➡️ Auto-route"),
    ]
    st.markdown(
        '<div class="triage-cards">' + "".join(cards) + "</div>",
        unsafe_allow_html=True,
    )

    with st.expander("Reasoning", expanded=True):
        st.write(t["reasoning"])

    if action == "escalate":
        st.error(f"Escalated to human review — {outcome.get('reason', 'unknown reason')}")
    else:
        st.success(f"Routed to the **{t['category']}** specialist.")
        if outcome.get("result"):
            st.markdown("**Specialist response**")
            st.info(outcome["result"])


def main() -> None:
    # Must be the first Streamlit command
    st.set_page_config(
        page_title="TriageFlow",
        page_icon="🛠️",
        layout="centered",
        initial_sidebar_state="expanded",
    )

    inject_css()

    st.title("🛠️ TriageFlow")
    st.caption("IT helpdesk triage agent — classify, route, escalate.")

    with st.sidebar:
        st.header("Settings")
        mode = st.radio(
            "Mode",
            ["Demo (cached, no API calls)", "Live (uses your API key)"],
            index=0,
            help="Demo replays saved results; Live runs the real pipeline.",
        )
        api_key_input = ""
        if mode.startswith("Live"):
            if os.getenv("OPENAI_API_KEY"):
                st.caption("Using `OPENAI_API_KEY` from the environment.")
            else:
                api_key_input = st.text_input(
                    "OpenAI API key",
                    type="password",
                    help="Used for this session only; never stored.",
                )
        st.divider()
        st.caption(
            "TriageFlow classifies a ticket, routes it to a specialist, and "
            "escalates low-confidence or critical tickets to a human."
        )

    live = mode.startswith("Live")
    if live and not os.getenv("OPENAI_API_KEY"):
        if api_key_input:
            os.environ["OPENAI_API_KEY"] = api_key_input
        else:
            st.warning("Add an OpenAI API key in the sidebar to use Live mode.")
            st.stop()

    demo_outcome = None
    if live:
        ticket = st.text_area(
            "Ticket text",
            placeholder="e.g. My VPN keeps dropping every 5 minutes",
            height=120,
        )
    else:
        examples = load_demo_examples()
        if not examples:
            st.info(
                "No demo cache found. Generate it once with "
                "`python3 make_demo_cache.py` and commit `demo_examples.json`."
            )
            st.stop()
        choice = st.selectbox("Pick an example ticket", [e["ticket"] for e in examples])
        ticket = choice
        demo_outcome = next(e["outcome"] for e in examples if e["ticket"] == choice)

    if st.button("Triage ticket", type="primary", disabled=not ticket.strip()):
        if live:
            from main import run

            try:
                with st.spinner("Running triage..."):
                    st.session_state["last_outcome"] = normalize(run(ticket))
            except Exception as exc:
                st.error(f"Pipeline error: {exc}")
                return
        else:
            st.session_state["last_outcome"] = demo_outcome

    outcome = st.session_state.get("last_outcome")
    if outcome:
        st.divider()
        render_outcome(outcome)

    with st.expander("How it works"):
        st.markdown(
            "1. **Triage Agent** — one structured LLM call returns category, priority, "
            "confidence, and reasoning.\n"
            "2. **Router** — deterministic Python: escalates on low confidence (< 0.6), "
            "critical priority, or high-stakes keywords; otherwise dispatches to a specialist.\n"
            "3. **Specialist** — answers from the fix knowledge base with citations.\n"
            "4. **Human-in-the-loop** — escalated tickets are logged for review."
        )


if __name__ == "__main__":
    main()