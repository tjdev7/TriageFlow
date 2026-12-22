"""Evaluation harness for TriageFlow.

Usage:
    python3 run_samples.py                     # run the default eval set
    python3 run_samples.py adhoc.json          # run a different eval file
    python3 run_samples.py -v                  # show reasoning for every ticket
    python3 run_samples.py --fail-on-critical  # exit 1 if any critical ticket was missed
"""

import argparse
import json
import sys

from main import run

DEFAULT_PATH = "tests/sample_tickets.json"

# Confidence bands for the calibration table: (low, high, label).
# Ticket confidences are in [low, high). 0.80 falls in ">0.8", not "0.6-0.8".
BANDS = [
    (0.0, 0.6, "<0.6"),
    (0.6, 0.8, "0.6-0.8"),
    (0.8, 1.01, ">0.8"),
]


def flag_for(cat_ok: bool, pri_ok: bool) -> str:
    """OK = both right, CAT = category wrong, PRI = priority wrong, BAD = both wrong."""
    if cat_ok and pri_ok:
        return "OK "
    if not cat_ok and not pri_ok:
        return "BAD"
    if not cat_ok:
        return "CAT"
    return "PRI"


def run_one(sample: dict) -> dict:
    # Only the ticket text goes to the model — expected_* fields stay local.
    outcome = run(sample["ticket"])
    triage = outcome["triage"]
    return {
        "ticket": sample["ticket"],
        "exp_cat": sample["expected_category"],
        "exp_pri": sample["expected_priority"],
        "cat": triage.category,
        "pri": triage.priority,
        "conf": triage.confidence,
        "reasoning": triage.reasoning,
        "action": outcome["action"],
        "reason": outcome.get("reason", ""),
    }


def main():
    parser = argparse.ArgumentParser(description="Run the TriageFlow eval set.")
    parser.add_argument(
        "path",
        nargs="?",
        default=DEFAULT_PATH,
        help=f"eval file (default: {DEFAULT_PATH})",
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="show reasoning for every ticket (default: only mismatches)",
    )
    parser.add_argument(
        "--fail-on-critical",
        action="store_true",
        help="exit non-zero if any critical ticket was missed",
    )
    args = parser.parse_args()

    with open(args.path) as f:
        samples = json.load(f)

    rows = []
    for sample in samples:
        r = run_one(sample)
        rows.append(r)

        cat_ok = r["cat"] == r["exp_cat"]
        pri_ok = r["pri"] == r["exp_pri"]
        flag = flag_for(cat_ok, pri_ok)

        print(
            f"[{flag}] cat={r['cat']:<8} exp={r['exp_cat']:<8} "
            f"pri={r['pri']:<8} exp={r['exp_pri']:<8} "
            f"conf={r['conf']:.2f} action={r['action']}"
        )

        if args.verbose or not (cat_ok and pri_ok):
            print(f"      reasoning: {r['reasoning']}")
        if r["action"] == "escalate":
            print(f"      escalated: {r['reason']}")

    n = len(rows)
    cat_ok = sum(r["cat"] == r["exp_cat"] for r in rows)
    pri_ok = sum(r["pri"] == r["exp_pri"] for r in rows)
    escalated = sum(r["action"] == "escalate" for r in rows)
    critical = [r for r in rows if r["exp_pri"] == "critical"]
    critical_missed = [r for r in critical if r["action"] != "escalate"]
    avg_conf = sum(r["conf"] for r in rows) / n

    print("\n--- Summary ---")
    print(f"Category accuracy : {cat_ok}/{n}  ({cat_ok / n:.0%})")
    print(f"Priority accuracy : {pri_ok}/{n}  ({pri_ok / n:.0%})")
    print(f"Escalation rate   : {escalated}/{n}  ({escalated / n:.0%})")
    print(
        f"Critical misses   : {len(critical_missed)}/{len(critical)}"
        + ("  <-- investigate" if critical_missed else "  (must be 0)")
    )
    print(f"Avg confidence    : {avg_conf:.2f}")

    if critical_missed:
        print("\n--- Critical misses ---")
        for r in critical_missed:
            print(f"  {r['ticket']}")
            print(
                f"    predicted: {r['cat']} / {r['pri']} / "
                f"conf {r['conf']:.2f} -> {r['action']}"
            )

    print("\n--- Confidence calibration ---")
    for lo, hi, label in BANDS:
        band = [r for r in rows if lo <= r["conf"] < hi]
        if not band:
            print(f"  {label:<8} n=0")
            continue
        acc = sum(r["cat"] == r["exp_cat"] for r in band) / len(band)
        print(f"  {label:<8} n={len(band)}  cat_acc={acc:.0%}")

    if critical_missed and args.fail_on_critical:
        sys.exit(1)


if __name__ == "__main__":
    main()