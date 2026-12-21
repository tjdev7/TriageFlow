import json
from main import run

with open("tests/sample_tickets.json") as f:
    samples = json.load(f)

correct_cat = correct_pri = 0
for s in samples:
    ticket = s["ticket"]          # only the ticket text goes to the LLM
    outcome = run(ticket)
    t = outcome["triage"]

    cat_ok = t.category == s["expected_category"]
    pri_ok = t.priority == s["expected_priority"]
    correct_cat += cat_ok
    correct_pri += pri_ok

    print(f"{'OK ' if cat_ok else 'BAD'} cat={t.category:<8} exp={s['expected_category']:<8} "
          f"pri={t.priority:<8} exp={s['expected_priority']:<8} "
          f"conf={t.confidence:.2f} action={outcome['action']}")
    print(f"     reasoning: {t.reasoning}")

n = len(samples)
print(f"\nCategory accuracy: {correct_cat}/{n} ({correct_cat/n:.0%})")
print(f"Priority accuracy: {correct_pri}/{n} ({correct_pri/n:.0%})")