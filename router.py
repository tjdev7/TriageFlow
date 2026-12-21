from schemas import TriageResult
from specialists import HANDLERS

CONFIDENCE_THRESHOLD = 0.6

def route(ticket: str, triage: TriageResult) -> dict:
    # Escalation rules take precedence over auto-routing.
    if triage.confidence < CONFIDENCE_THRESHOLD:
        return {
            "action": "escalate",
            "reason": f"low confidence ({triage.confidence:.2f} < {CONFIDENCE_THRESHOLD})",
            "triage": triage,
        }
    if triage.priority == "critical":
        return {
            "action": "escalate",
            "reason": "critical priority ticket",
            "triage": triage,
        }

    handler = HANDLERS[triage.category]
    return {
        "action": "auto_route",
        "reason": f"routed to {triage.category} specialist",
        "triage": triage,
        "result": handler(ticket, triage),
    }