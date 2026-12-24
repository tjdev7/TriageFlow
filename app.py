"""TriageFlow — Streamlit UI (local + Render).

Run locally:
    streamlit run app.py

Modes:
  - Live triage: runs the real pipeline. Uses OPENAI_API_KEY from the
    environment when present (server-managed key, prefilled ticket,
    small per-session limit). Otherwise asks the visitor for their own key
    (used per request, never stored).
  - Cached examples: replays demo_examples.json — no API calls.
"""
from __future__ import annotations

import datetime
import html
import json
import os
import threading
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).parent
CSS_PATH = BASE_DIR / "static" / "style.css"
DEMO_PATH = BASE_DIR / "demo_examples.json"
REPO_URL = "https://github.com/your-username/triageflow"  # TODO: update

SERVER_KEY = bool(os.getenv("OPENAI_API_KEY"))

MAX_LIVE_CALLS_PER_SESSION = 3
DAILY_LIVE_CAP = 300
MAX_TICKET_CHARS = 1500

# Must match a ticket string in demo_examples.json for the first-load preview.
PREFERRED_DEFAULT_TICKET = (
    "The company file share system is completely down for the whole floor"
)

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


def pick_default_ticket(examples: list[dict]) -> str:
    for e in examples:
        if e["ticket"] == PREFERRED_DEFAULT_TICKET:
            return e["ticket"]
    return examples[0]["ticket"] if examples else ""


@st.cache_resource
def _usage_state():
    return {
        "lock": threading.Lock(),
        "date": datetime.date.today().isoformat(),
        "count": 0,
    }


def _reserve_live_call() -> bool:
    state = _usage_state()
    today = datetime.date.today().isoformat()
    with state["lock"]:
        if state["date"] != today:
            state["date"] = today
            state["count"] = 0
        if state["count"] >= DAILY_LIVE_CAP:
            return False
        state["count"] += 1
        return True


def _release_live_call() -> None:
    state = _usage_state()
    today = datetime.date.today().isoformat()
    with state["lock"]:
        if state["date"] == today and state["count"] > 0:
            state["count"] -= 1


def _run_live(ticket: str, api_key: str | None):
    from main import run

    try:
        return run(ticket, api_key=api_key)
    except TypeError:
        # Compatibility with an older main.run(ticket) signature.
        return run(ticket)


def _cached_match(examples: list[dict], ticket: str) -> dict | None:
    return next((e for e in examples if e["ticket"] == ticket), None)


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
    st.set_page_config(
        page_title="TriageFlow",
        page_icon="🛠️",   # swap to 🚦 if you adopt the routing emoji
        layout="centered",
        initial_sidebar_state="expanded",
    )
    inject_css()

    st.session_state.setdefault("live_calls", 0)

    examples = load_demo_examples()

    st.title("🛠️ TriageFlow")
    st.caption("IT helpdesk triage agent — classify, route, escalate.")

    visitor_key = ""

    with st.sidebar:
        st.header("Settings")

        if SERVER_KEY:
            modes = ["Live triage (try it)", "Cached examples (instant)"]
            mode = st.radio(
                "Mode",
                modes,
                index=0,
                help="Live runs the real pipeline; Cached replays saved results.",
            )
            st.caption(
                "Live triage is enabled for this demo with a small per-session limit."
            )
        else:
            modes = ["Cached examples (instant)", "Live (use your own API key)"]
            mode = st.radio(
                "Mode",
                modes,
                index=0,
                help="Cached replays saved results; Live runs the real pipeline.",
            )

        live = mode.startswith("Live")

        if live and not SERVER_KEY:
            visitor_key = st.text_input(
                "OpenAI API key",
                type="password",
                help="Used for this request only; never stored or shared.",
            )

        st.divider()
        st.caption(
            "TriageFlow classifies a ticket, routes it to a specialist, and "
            "escalates low-confidence or critical tickets to a human."
        )

    visitor_key = visitor_key.strip() or None

    # Reset any rendered result when switching modes so nothing stale lingers.
    if st.session_state.get("_mode") != mode:
        st.session_state["_mode"] = mode
        st.session_state.pop("last_result", None)

    if live and not SERVER_KEY and not visitor_key:
        st.warning("Add an OpenAI API key in the sidebar to use Live mode.")
        st.stop()

    if live:
        if "ticket_input" not in st.session_state:
            st.session_state["ticket_input"] = pick_default_ticket(examples)

        st.markdown(
            '<div class="demo-badge">Live demo · shared key · limited runs</div>'
            if SERVER_KEY
            else '<div class="demo-badge">Live mode · your key</div>',
            unsafe_allow_html=True,
        )
        ticket = st.text_area(
            "Ticket text",
            height=120,
            max_chars=MAX_TICKET_CHARS,
            key="ticket_input",
            placeholder="e.g. My VPN keeps dropping every 5 minutes",
        )

        # First-load preview: show a cached result for the prefilled ticket so
        # the page is never empty. No API call is made for this preview.
        if "last_result" not in st.session_state and examples:
            match = _cached_match(examples, ticket)
            if match:
                st.session_state["last_result"] = {
                    "ticket": ticket,
                    "outcome": match["outcome"],
                    "preview": True,
                }
    else:
        if not examples:
            st.info(
                "No demo cache found. Generate it once with "
                "`python3 make_demo_cache.py` and commit `demo_examples.json`."
            )
            st.stop()

        st.markdown(
            '<div class="demo-badge">Cached demo · no API calls</div>',
            unsafe_allow_html=True,
        )
        choice = st.selectbox("Pick an example ticket", [e["ticket"] for e in examples])
        ticket = choice
        demo_outcome = next(e["outcome"] for e in examples if e["ticket"] == choice)
        st.session_state["last_result"] = {
            "ticket": ticket,
            "outcome": demo_outcome,
            "preview": False,
        }

    session_limit_reached = (
        live and st.session_state["live_calls"] >= MAX_LIVE_CALLS_PER_SESSION
    )

    if live:
        if session_limit_reached:
            st.warning(
                "Live demo limit reached for this session. "
                "Switch to **Cached examples** to keep exploring."
            )

        if st.button(
            "Triage ticket",
            type="primary",
            disabled=not ticket.strip() or session_limit_reached,
        ):
            if not _reserve_live_call():
                st.error(
                    "Live demo is temporarily at its daily limit. Try Cached examples."
                )
            else:
                try:
                    with st.spinner("Running triage..."):
                        api_key = visitor_key if not SERVER_KEY else None
                        outcome = normalize(_run_live(ticket, api_key))
                    st.session_state["live_calls"] += 1
                    st.session_state["last_result"] = {
                        "ticket": ticket,
                        "outcome": outcome,
                        "preview": False,
                    }
                except Exception:
                    _release_live_call()
                    match = _cached_match(examples, ticket)
                    if match:
                        st.session_state["last_result"] = {
                            "ticket": ticket,
                            "outcome": match["outcome"],
                            "preview": True,
                        }
                        st.error(
                            "Live triage failed — showing a cached result for this "
                            "ticket. Try again or switch to Cached examples."
                        )
                    else:
                        st.session_state.pop("last_result", None)
                        st.error(
                            "Live triage failed. Try again or switch to Cached examples."
                        )

    last = st.session_state.get("last_result")
    if last and last["ticket"] == ticket:
        if last.get("preview"):
            st.caption(
                "Example result (cached) — click **Triage ticket** to run this text live."
            )
        st.divider()
        render_outcome(last["outcome"])

    with st.expander("How it works"):
        st.markdown(
            "1. **Triage Agent** — one structured LLM call returns category, priority, "
            "confidence, and reasoning.\n"
            "2. **Router** — deterministic Python: escalates on low confidence (< 0.6), "
            "critical priority, or high-stakes keywords; otherwise dispatches to a specialist.\n"
            "3. **Specialist** — answers from the fix knowledge base with citations.\n"
            "4. **Human-in-the-loop** — escalated tickets are logged for review."
        )

    st.divider()
    st.markdown(
        f'<div class="app-footer">'
        f'Built with Python · OpenAI · Streamlit · <a href="{REPO_URL}">source</a><br>'
        f'Free Render tier — first load after idle can take ~30s to wake up.'
        f'</div>',
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()