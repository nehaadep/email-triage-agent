#!/usr/bin/env python3
"""
Baseline inference script for OpenEnv Email Triage.

Runs an LLM agent against all three tasks (easy / medium / hard)
using the Groq API client and reports reproducible scores.

Usage
-----
    export GROQ_API_KEY=gsk_...
    export OPENENV_MODEL=llama3-70b-8192   # optional
    python baseline_agent.py [--task easy|medium|hard|all]

Environment variables
---------------------
    GROQ_API_KEY     Required. Your Groq API key.
    OPENENV_MODEL    Optional. Model to use (default: llama3-70b-8192).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import textwrap
from typing import Any, Dict, List

try:
    from groq import Groq
except ImportError:
    print("ERROR: groq package not installed. Run: pip install groq")
    sys.exit(1)

from openenv_browser.env import EmailTriageEnv
from openenv_browser.models import (
    Action,
    ActionType,
    Category,
    Priority,
    TriageDecision,
)

# ── Configuration ─────────────────────────────────────────────────────────────

MODEL = os.getenv("OPENENV_MODEL", "llama3-70b-8192")
ALL_TASKS = ["easy", "medium", "hard"]

SYSTEM_PROMPT = textwrap.dedent("""\
    You are an expert email triage agent for a mid-sized SaaS company.
    For each email in the inbox, decide:
      1. Priority: urgent | high | normal | low | spam
      2. Category: billing | technical | sales | hr | legal | general | spam
      3. Assigned-to queue (choose the most appropriate):
         - dba-oncall, sre-oncall, payments-oncall   (technical on-call)
         - security-team, sre-team                    (security / reliability)
         - tier1-support, tier2-support               (customer support)
         - billing-support, billing-escalation        (billing)
         - finance-ap                                  (accounts payable)
         - hr-ops, hr-legal                            (HR matters)
         - legal-team, legal-and-dpo, legal-and-exec  (legal / compliance)
         - legal-and-hr, legal-and-engineering         (cross-functional legal)
         - sales-team, sales-enterprise, sales-director, sales-ops  (sales)
         - admin-ops, archive                          (admin / no action needed)
         - customer-success                            (customer relations)
         - developer-relations                         (developer community)
         - spam-filter                                 (spam)

    Respond ONLY with a JSON array.  Each element must have exactly:
    {
      "email_id": "<id>",
      "priority": "<priority>",
      "category": "<category>",
      "assigned_to": "<queue>",
      "notes": "<one sentence rationale>"
    }

    Do not include any text outside the JSON array.
""")


# ── Helpers ───────────────────────────────────────────────────────────────────

def build_user_prompt(inbox: List[Dict]) -> str:
    """Build the user message listing every email in the inbox."""
    lines = ["Here is the inbox to triage:\n"]
    for email in inbox:
        lines.append(
            f"[{email['email_id']}] FROM: {email['sender']}\n"
            f"SUBJECT: {email['subject']}\n"
            f"BODY: {email['body'][:500]}\n"
            f"THREAD LENGTH: {email['thread_length']}  |  "
            f"RECEIVED: {email['received_at']}\n"
        )
    return "\n---\n".join(lines)


def call_llm(client: Groq, inbox: List[Dict]) -> List[Dict]:
    """Call the LLM once (single-shot) and parse its JSON output."""
    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user",   "content": build_user_prompt(inbox)},
        ],
        temperature=0.0,
    )
    raw = response.choices[0].message.content.strip()

    # Strip markdown code fences if the model wraps its answer
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    if raw.endswith("```"):
        raw = raw[:-3]

    return json.loads(raw)


def run_task(client: Groq, task_id: str) -> Dict[str, Any]:
    """Run one full episode on *task_id* and return the grading report."""
    sep = "=" * 60
    print(f"\n{sep}")
    print(f"  Task: {task_id.upper()}")
    print(sep)

    env = EmailTriageEnv(task_id=task_id)
    obs = env.reset()

    inbox_raw = [e.model_dump() for e in obs.inbox]
    print(f"  Inbox size: {len(inbox_raw)} emails")

    # Single-shot: ask the LLM to triage everything at once
    try:
        decisions = call_llm(client, inbox_raw)
    except Exception as exc:
        print(f"  LLM call failed: {exc}")
        return {"task_id": task_id, "task_score": 0.0, "error": str(exc)}

    print(f"  Received {len(decisions)} decisions from LLM")

    # Step through env with each decision
    done = False
    for dec in decisions:
        if done:
            break
        email_id = dec.get("email_id", "")

        # Safely coerce enum values
        try:
            priority = Priority(dec.get("priority", "normal"))
        except ValueError:
            priority = Priority.NORMAL
        try:
            category = Category(dec.get("category", "general"))
        except ValueError:
            category = Category.GENERAL

        assigned = dec.get("assigned_to", "tier1-support")

        action = Action(
            action_type=ActionType.CLASSIFY,
            email_id=email_id,
            decision=TriageDecision(
                priority=priority,
                category=category,
                assigned_to=assigned,
                notes=dec.get("notes"),
            ),
        )
        result = env.step(action)
        done = result.done

        print(
            f"  [{email_id}] priority={priority.value:<8} "
            f"category={category.value:<12} → {assigned}  "
            f"(step_r={result.reward.step_reward:+.2f})"
        )

    report = env.final_score()
    report["task_id"] = task_id
    print(
        f"\n  TASK SCORE: {report['task_score']:.4f}  "
        f"(accuracy={report['accuracy']:.3f}, coverage={report['coverage']:.3f})"
    )
    return report


# ── Main ──────────────────────────────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser(
        description="OpenEnv Email Triage – Baseline Agent"
    )
    parser.add_argument(
        "--task",
        choices=["easy", "medium", "hard", "all"],
        default="all",
        help="Which task(s) to run (default: all)",
    )
    args = parser.parse_args()

    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        print("ERROR: GROQ_API_KEY environment variable not set.")
        print("  export GROQ_API_KEY=gsk_...")
        sys.exit(1)

    client = Groq(api_key=api_key)

    print("OpenEnv Email Triage – Baseline Inference")
    print(f"Model: {MODEL}")

    task_list = ALL_TASKS if args.task == "all" else [args.task]
    reports = [run_task(client, t) for t in task_list]

    sep = "=" * 60
    print(f"\n{sep}")
    print("  FINAL RESULTS")
    print(sep)
    for r in reports:
        tid   = r.get("task_id", "?")
        score = r.get("task_score", 0.0)
        print(f"  {tid:<8}  score={score:.4f}")

    if len(reports) == len(ALL_TASKS):
        avg = sum(r.get("task_score", 0.0) for r in reports) / len(reports)
        print(f"\n  AVERAGE SCORE: {avg:.4f}")


if __name__ == "__main__":
    main()