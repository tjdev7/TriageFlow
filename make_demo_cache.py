"""Generate demo_examples.json from tests/sample_tickets.json.

Run once, then commit demo_examples.json so the deployed demo needs no API calls.
"""

import json
from pathlib import Path

from main import run

SAMPLES = Path("tests/sample_tickets.json")
OUT = Path("demo_examples.json")


def serializable(outcome: dict) -> dict:
    outcome = dict(outcome)
    triage = outcome["triage"]
    if hasattr(triage, "model_dump"):
        outcome["triage"] = triage.model_dump()
    return outcome


def main() -> None:
    samples = json.loads(SAMPLES.read_text())
    examples = []
    for s in samples:
        outcome = run(s["ticket"])
        examples.append({"ticket": s["ticket"], "outcome": serializable(outcome)})
    OUT.write_text(json.dumps(examples, indent=2))
    print(f"Wrote {len(examples)} examples to {OUT}")


if __name__ == "__main__":
    main()