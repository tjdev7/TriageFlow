from schemas import TriageResult

def handle_network(ticket: str, triage: TriageResult) -> str:
    return f"[NETWORK] Diagnostic path for: {ticket!r}"

def handle_hardware(ticket: str, triage: TriageResult) -> str:
    return f"[HARDWARE] Warranty/hardware check for: {ticket!r}"

def handle_software(ticket: str, triage: TriageResult) -> str:
    return f"[SOFTWARE] Software remediation for: {ticket!r}"

def handle_access(ticket: str, triage: TriageResult) -> str:
    return f"[ACCESS] Identity/access workflow for: {ticket!r}"

def handle_other(ticket: str, triage: TriageResult) -> str:
    return f"[OTHER] General assistant path for: {ticket!r}"

HANDLERS = {
    "network": handle_network,
    "hardware": handle_hardware,
    "software": handle_software,
    "access": handle_access,
    "other": handle_other,
}