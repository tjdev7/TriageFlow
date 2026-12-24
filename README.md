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
├── app.py                    # Streamlit UI (live + cached modes)
├── main.py                   # CLI entrypoint
├── run_samples.py            # Evaluation harness
├── make_demo_cache.py        # Generates demo_examples.json
├── demo_examples.json        # Cached demo outcomes (committed)
├── schemas.py                # Pydantic models
├── triage_agent.py           # Structured triage call + prompt
├── router.py                 # Escalation + dispatch logic
├── specialists.py            # Per-category handlers
├── retrieval.py              # Keyword search over the fix KB
├── data/
│   └── fixes.json            # Network fix knowledge base
├── tests/
│   └── sample_tickets.json   # Hand-labeled eval set
├── static/
│   └── style.css             # Responsive card grid, badge, footer
├── .streamlit/
│   └── config.toml           # Minimal toolbar, usage stats disabled
├── requirements.txt
├── render.yaml               # Render web service config
├── .env.example
└── .gitignore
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

### Evaluation

Tested against 7 hand-labeled tickets in tests/sample_tickets.json:

```
python3 run_samples.py            # summary + calibration table
python3 run_samples.py -v         # show reasoning for every ticket
python3 run_samples.py --fail-on-critical
```

### Metrics

```
| Metric            |        Result |
|                ---|            ---|
| Category accuracy |     6/7 (86%) |
| Priority accuracy |    7/7 (100%) |
| Escalation rate   |     3/7 (43%) |
| Critical misses   |           0/2 |
```

### Confidence calibration

```
| Confidence band | n | Category accuracy |
|              ---|---|                ---|
|             <0.6| 1 |                0% |
|         0.6–0.8 | 1 |               100%|
|            >0.8 | 5 |              100% |
```

## Deployment (Render)

The app runs as a Python web service on Render's free tier.

- Build command: pip install -r requirements.txt
- Start command:

streamlit run app.py --server.port $PORT --server.address 0.0.0.0 --server.headless true

- Environment variable: OPENAI_API_KEY — set in the Render dashboard, never committed. Use a project-scoped key with a low monthly spend limit (e.g. $5), because the live demo uses it for visitor requests.
- Python version: pinned to 3.11.9 via render.yaml / PYTHON_VERSION.

Do not run the long Render start command locally — $PORT is unset and the flags shift.
Locally, just use streamlit run app.py.

Render's free tier sleeps after inactivity; the first load can take ~30 seconds to wake up.

# TriageFlow — Design Notes

---

## Design decisions

- **Structured outputs, not string parsing.** The triage call uses Pydantic structured
  outputs (`client.beta.chat.completions.parse`) so the model returns a validated object.
- **Deterministic router, not a second LLM call.** Routing is plain Python: cheap, testable,
  and auditable.
- **Explicit priority rubric.** The prompt includes a severity rubric with concrete examples
  (e.g. "a single-user password reset or VPN drop is medium, not high") and says to choose
  the lower level when torn.
- **Confidence gate at 0.6.** Below the threshold, tickets escalate to a human instead of
  being auto-handled.
- **Keyword guardrail over the model.** High-stakes terms (`ransomware`, `data loss`,
  `breach`, `outage`, `encrypted files`) force escalation before the router trusts the
  model's classification.
- **Grounded specialist answers.** Specialists answer from retrieved fix steps and cite the
  fix id; when nothing matches, they escalate instead of guessing.
- **Cost and safety in the public demo.** Cached previews, per-session and daily live-call
  caps, server-managed key, and per-visitor keys that never touch shared process state.

## Known limitations

- **Small eval set (7 tickets).** Enough to catch gross errors; not enough to tune the 0.6
  threshold or claim generalization. The priority rubric was tuned on this set.
- **Confidence is self-reported and uncalibrated.** It's the model's estimate, not a
  probability. Calibration is directionally positive on 7 tickets, but that's a small sample.
- **Keyword retrieval misses paraphrases.** No embeddings yet — "VPN keeps disconnecting"
  matches, "tunnel won't stay up" doesn't.
- **Single-category assumption.** Multi-issue tickets get one label.
- **`other` is a weak label.** Ransomware tickets map to `other`; a dedicated `security`
  category is a likely next step.
- **No multi-turn clarification.** The agent doesn't ask follow-up questions; it classifies
  what it's given and escalates on ambiguity.

## Roadmap

- [x] Triage agent with structured output + deterministic router
- [x] Evaluation harness with accuracy, escalation, critical-miss, and calibration metrics
- [x] Priority rubric + confidence guidance in the prompt
- [x] Streamlit UI with live and cached modes
- [x] Server-managed live demo with per-session and daily caps
- [x] Responsive HTML cards and static stylesheet
- [x] Render deployment configuration
- [ ] Hardware specialist tool (e.g. mock warranty check)
- [ ] Access specialist tool (password-reset workflow)
- [ ] Escalation review queue viewer
- [ ] Expand eval set to 50+ tickets and tune the confidence threshold
- [ ] Add a `security` category
- [ ] Embedding-based retrieval for paraphrase matching
- [ ] Multi-label triage

## Tech stack

Python 3.11 · OpenAI (`gpt-4o-mini`, structured outputs) · Pydantic · Streamlit ·
Render