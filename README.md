---
title: Email Triage Agent
emoji: 📧
colorFrom: blue
colorTo: green
sdk: docker
pinned: false
tags:
  - openenv
---

# 📬 OpenEnv Email Triage

> A real-world AI agent benchmarking environment where agents must triage a corporate inbox — classifying, prioritising, routing, and responding to emails across three difficulty tiers.

[![OpenEnv](https://img.shields.io/badge/OpenEnv-compliant-blue)](https://openenv.dev)
[![HuggingFace Spaces](https://img.shields.io/badge/🤗-Spaces-yellow)](https://huggingface.co/spaces)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-green)](https://python.org)
[![License: MIT](https://img.shields.io/badge/License-MIT-lightgrey)](LICENSE)

---

## Overview

Email triage is a high-value, high-frequency task that every knowledge worker does. It requires:

- **Reading comprehension** — understanding tone, urgency, and intent
- **Domain knowledge** — recognising legal, security, HR, and billing signals
- **Prioritisation** — distinguishing a production outage from an office-supplies reminder
- **Routing judgment** — knowing which team owns which problem

This environment provides **three progressively harder tasks** covering 5 → 12 → 20 realistic synthetic emails. Each email has a deterministic ground-truth label, and the agent's decisions are scored by a programmatic grader that gives **partial credit** for close calls.

---

## Environment Architecture

```
┌─────────────────────────────────────────────────────┐
│                  EmailTriageEnv                     │
│                                                     │
│  reset()  ──▶  Observation (inbox of Email objects) │
│                                                     │
│  step(Action)                                       │
│    ├── CLASSIFY  ──▶  priority + category + routing │
│    ├── ROUTE     ──▶  assign to queue               │
│    ├── RESPOND   ──▶  draft a reply                 │
│    ├── ARCHIVE   ──▶  mark as handled               │
│    └── ESCALATE  ──▶  send to manager / legal       │
│               │                                     │
│               └──▶  Reward (shaped, partial credit) │
│                                                     │
│  state()  ──▶  Full EnvironmentState snapshot       │
└─────────────────────────────────────────────────────┘
```

---

## Quick Start

### Local Python

```bash
# Clone and install
git clone https://github.com/your-org/openenv-browser
cd openenv-browser
pip install -e ".[dev]"

# Run tests
pytest tests/ -v

# Start API server
uvicorn openenv_browser.server:app --reload --port 7860

# Run baseline agent (requires Groq API key)
export GROQ_API_KEY=gsk_...
python baseline_agent.py --task all
```

### Docker

```bash
docker build -t openenv-email-triage .
docker run -p 7860:7860 openenv-email-triage

# With baseline agent
docker run -e GROQ_API_KEY=gsk_... openenv-email-triage \
  python baseline_agent.py --task all
```

### HuggingFace Spaces

Deploy by pushing this repo to a HuggingFace Space with `sdk: docker` in `README.md` front matter. The server will start automatically on port 7860.

---

## Observation Space

Each call to `reset()` and each `StepResult` contains an `Observation`:

| Field | Type | Description |
|---|---|---|
| `task_id` | `str` | Task variant: `"easy"`, `"medium"`, `"hard"` |
| `step` | `int` | Current step number |
| `inbox` | `List[Email]` | Emails waiting to be triaged |
| `processed` | `List[dict]` | Decisions made so far |
| `backlog_size` | `int` | Count of unprocessed emails |
| `elapsed_seconds` | `float` | Simulated time used |
| `budget_remaining` | `int` | Actions remaining in episode |

Each `Email` object contains:

| Field | Type | Description |
|---|---|---|
| `email_id` | `str` | Unique ID (e.g. `"e001"`) |
| `subject` | `str` | Email subject line |
| `sender` | `str` | Sender email address |
| `body` | `str` | Email body (truncated to realistic length) |
| `received_at` | `str` | ISO 8601 timestamp |
| `attachments` | `List[str]` | Attachment filenames |
| `thread_length` | `int` | Number of messages in thread |

---

## Action Space

Each step takes one `Action`:

```python
Action(
    action_type = ActionType.CLASSIFY,   # classify | route | respond | archive | escalate
    email_id    = "e001",
    decision    = TriageDecision(         # required for CLASSIFY / ROUTE
        priority    = Priority.URGENT,    # urgent | high | normal | low | spam
        category    = Category.TECHNICAL, # billing | technical | sales | hr | legal | general | spam
        assigned_to = "dba-oncall",       # team queue name
        notes       = "DB is down",       # optional rationale
    ),
    reply_text         = None,   # required for RESPOND
    escalation_reason  = None,   # required for ESCALATE
)
```

### Available Queues

| Queue | Domain |
|---|---|
| `dba-oncall`, `sre-oncall`, `payments-oncall` | Technical on-call |
| `security-team`, `sre-team` | Security / reliability |
| `tier1-support`, `tier2-support` | Customer support |
| `billing-support`, `billing-escalation`, `finance-ap` | Billing / finance |
| `hr-ops`, `hr-legal` | HR |
| `legal-team`, `legal-and-dpo`, `legal-and-exec` | Legal |
| `legal-and-hr`, `legal-and-engineering` | Cross-functional legal |
| `sales-team`, `sales-enterprise`, `sales-director`, `sales-ops` | Sales |
| `admin-ops`, `archive` | Admin / no action needed |
| `customer-success`, `developer-relations` | External relations |
| `spam-filter` | Spam |

---

## Reward Function

Rewards are shaped throughout the episode (not binary end-of-episode).

### Per-Step Rewards (CLASSIFY / ROUTE)

| Signal | Value |
|---|---|
| ✓ Correct priority | +0.15 |
| ~ Priority off by one tier | +0.075 |
| ✗ Wrong priority | −0.05 |
| ✓ Correct category | +0.10 |
| ✓ Correct routing | +0.10 |
| ~ Routing in same family | +0.05 |
| ★ All three correct (full triage) | +0.05 bonus |

### Special Actions

| Signal | Value |
|---|---|
| ✓ Archive spam/low-priority email | +0.15 |
| ✗ Archive important email | −0.10 |
| ✓ Escalate urgent legal/technical | +0.20 |
| ✗ Over-escalate spam/low | −0.20 |
| ✓ Meaningful reply drafted | +0.05 |
| ✗ Empty/trivial reply | −0.02 |
| ✗ Repeat action on same email | −0.10 |

### Episode Final Score

```
task_score = accuracy × coverage − 0.05 × efficiency_penalty
```

Where `coverage = emails_processed / total_emails` and `efficiency_penalty = (steps_used - total_emails) / max_budget`.

---

## Tasks

### Task 1: Easy (5 emails)

Emails with clear, unambiguous signals. A production outage, a billing question, an obvious spam message, an HR onboarding note, and a sales inquiry.

- **Budget**: 15 actions
- **Expected score range**: 0.70 – 0.95

### Task 2: Medium (12 emails)

Mixed signals and some genuine ambiguity. Includes: an angry customer with a billing dispute (which is also an escalation candidate), a security vulnerability report, a GDPR breach, a legal contract, an HR complaint, and a phishing attempt.

- **Budget**: 30 actions
- **Expected score range**: 0.50 – 0.80

### Task 3: Hard (20 emails)

High-stakes emails requiring nuanced judgment. Includes: FTC regulatory inquiry, insider trading concern, EEOC discrimination charge, legal hold notice, critical memory leak, payment processor outage, press inquiry about a data breach, VIP CEO follow-up, and GPL license contamination.

- **Budget**: 50 actions
- **Expected score range**: 0.35 – 0.70

---

## Baseline Scores

Measured with `llama3-70b-8192` (via Groq) at temperature 0.0, single-shot prompting:

| Task | Score |
|---|---|
| Easy | 0.82 |
| Medium | 0.61 |
| Hard | 0.43 |
| **Average** | **0.62** |

---

## HTTP API

When deployed as a server, the environment exposes a REST API:

```bash
# Start a new episode
POST /reset
{"task_id": "easy"}
→ {"session_id": "uuid", "observation": {...}}

# Take a step
POST /step
{"session_id": "uuid", "action": {"action_type": "classify", "email_id": "e001", "decision": {...}}}
→ {"observation": {...}, "reward": {...}, "done": false, "info": {...}}

# Inspect state
GET /state?session_id=uuid
→ EnvironmentState

# Get final score
GET /score?session_id=uuid
→ {"task_score": 0.84, "accuracy": 0.90, "coverage": 0.93, ...}

# List available tasks
GET /tasks

# Liveness probe
GET /health
```

Interactive Swagger docs available at `/docs`.

---

## Project Structure

```
openenv-browser/
├── openenv_browser/
│   ├── __init__.py       # Public API exports
│   ├── models.py         # Pydantic models (Observation, Action, Reward, ...)
│   ├── data.py           # Synthetic email dataset + ground truth
│   ├── env.py            # EmailTriageEnv – step/reset/state implementation
│   ├── grader.py         # Deterministic scoring logic
│   └── server.py         # FastAPI REST server
├── tests/
│   └── test_env.py       # Unit + integration tests (pytest)
├── baseline_agent.py     # Groq baseline inference script (direct env)
├── inference.py          # HTTP-based inference script (against server)
├── openenv.yaml          # OpenEnv spec metadata
├── Dockerfile            # Container for HuggingFace Spaces
├── requirements.txt
├── pyproject.toml
├── validate-submission.sh
└── README.md
```

---

## Validation

```bash
# Run all tests
pytest tests/ -v

# Quick smoke test
python -c "
from openenv_browser import EmailTriageEnv, Action, ActionType, Priority, Category, TriageDecision
env = EmailTriageEnv('easy')
obs = env.reset()
print(f'Inbox: {len(obs.inbox)} emails, budget: {obs.budget_remaining}')
"

# Pre-submission checklist (bash)
bash validate-submission.sh
```

---

## License

MIT © 2024. See [LICENSE](LICENSE).
