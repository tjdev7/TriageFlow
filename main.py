from triage_agent import triage_ticket
from router import route

def run(ticket: str) -> dict:
    triage = triage_ticket(ticket)
    return route(ticket, triage)

def main() -> None:
    inject_css()
    st.title("🛠️ TriageFlow")
    ticket = input("Ticket> ").strip()
    if not ticket:
        return
    outcome = run(ticket)
    t = outcome["triage"]
    print(f"\ncategory={t.category}  priority={t.priority}  confidence={t.confidence:.2f}")
    print(f"reasoning: {t.reasoning}")
    print(f"action={outcome['action']}  ({outcome['reason']})")
    if outcome["action"] == "auto_route":
        print(outcome["result"])

if __name__ == "__main__":
    main()