# TriageFlow

An IT helpdesk triage agent that classifies support tickets with an LLM, routes them
to specialist handlers, and escalates low-confidence or high-stakes tickets to a human.

---

## What it does

TriageFlow takes a raw IT support ticket — free text, no structure — and:

1. **Classifies** it into a category (`network`, `hardware`, `software`, `access`, `other`)
   and priority (`low`, `medium`, `high`, `critical`), with an explicit confidence score
   and reasoning.
2. **Routes** it deterministically to a category specialist, or **escalates** it to a
   human when confidence is low or the ticket is critical.
3. **Answers** using a knowledge-base tool with citations, and falls back to escalation
   when nothing matches instead of guessing.

The point of the project is not "another LLM wrapper" — it's the *control layer* around
the model: structured outputs, a deterministic router, safety guardrails, a human-in-the-loop
queue, and an evaluation harness that measures whether it actually works.

## Architecture

Ticket → Triage Agent (LLM, structured output) → Router → Specialist
└────→ Escalate to human


- **Triage Agent** (`triage_agent.py`) — one structured LLM call returning a validated
  `TriageResult` (category, priority, confidence, reasoning).
- **Router** (`router.py`) — deterministic Python. Escalates on low confidence,
  critical priority, or high-stakes keywords; otherwise dispatches to a specialist.
- **Specialists** (`specialists.py`) — per-category handlers. The network specialist
  searches a fix knowledge base and cites its sources.
- **Human-in-the-loop** — escalated tickets are logged to `escalations.jsonl` for review.

## Quickstart

```bash
git clone https://github.com/your-username/triageflow.git
cd triageflow
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # add your OPENAI_API_KEY
python main.py
```

## Run the evaluation set:

```
bash
python run_samples.py
Run the UI locally:

bash
streamlit run app.py
```

Project structure

```
triageflow/
├── app.py                 # Streamlit UI
├── main.py                # CLI entrypoint
├── run_samples.py         # Evaluation harness
├── schemas.py             # Pydantic models
├── triage_agent.py        # LLM classification + generation
├── router.py              # Escalation + dispatch logic
├── specialists.py         # Per-category handlers
├── retrieval.py           # Keyword search over the fix KB
├── data/fixes.json        # Network fix knowledge base
├── tests/sample_tickets.json
├── requirements.txt
└── render.yaml
```

### Run the evaluation set:

```
bash
python run_samples.py
```

### Run the UI locally:

```
bash
streamlit run app.py
```

```
| Metric | Result |
|---|---|
| Category accuracy | 6/7 (86%) |
| Priority accuracy | 7/7 (100%) |
| Escalation rate | 3/7 (43%) |
| Critical misses | 0/2 |
```
