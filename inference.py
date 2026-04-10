#!/usr/bin/env python3
import os
import json
import sys
import httpx
import argparse
from typing import List, Dict, Any

from openai import OpenAI

# ── Env Config ────────────────────────────────────────────────────────────────

API_BASE_URL = os.environ.get("API_BASE_URL", "https://api.groq.com/openai/v1")
MODEL_NAME = os.environ.get("MODEL_NAME", "llama3-70b-8192")
HF_TOKEN = os.environ.get("HF_TOKEN", "")

# ── Helper config ─────────────────────────────────────────────────────────────

DEFAULT_BASE_URL = "http://localhost:7860"
VALID_PRIORITIES = {"urgent", "high", "normal", "low", "spam"}
VALID_CATEGORIES = {"billing", "technical", "sales", "hr", "legal", "general", "spam"}

SYSTEM_PROMPT = """\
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
"""

def build_user_prompt(inbox: List[Dict]) -> str:
    lines = ["Here is the inbox to triage:\n"]
    for email in inbox:
        lines.append(
            f"[{email['email_id']}] FROM: {email['sender']}\n"
            f"SUBJECT: {email['subject']}\n"
            f"BODY: {email['body'][:500]}\n"
            f"RECEIVED: {email['received_at']}\n"
        )
    return "\n---\n".join(lines)


def call_llm(client: OpenAI, inbox: List[Dict]) -> List[Dict]:
    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user",   "content": build_user_prompt(inbox)},
        ],
        temperature=0.0,
    )
    raw = response.choices[0].message.content.strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    if raw.endswith("```"):
        raw = raw[:-3]
    return json.loads(raw)


def run_task(client: OpenAI, http: httpx.Client, base_url: str, task_id: str) -> None:
    # --- [START] block ---
    print("[START]")
    print(f"task_id: {task_id}")
    
    # Reset Environment
    r = http.post(f"{base_url}/reset", json={"task_id": task_id})
    r.raise_for_status()
    reset_data = r.json()
    session_id = reset_data["session_id"]
    inbox = reset_data["observation"]["inbox"]
    
    print(f"session_id: {session_id}")
    print(f"inbox_size: {len(inbox)}")
    
    try:
        decisions = call_llm(client, inbox)
    except Exception as exc:
        print(f"error: {exc}")
        print("[END]")
        return
        
    done = False
    step_num = 1
    for dec in decisions:
        if done:
            break

        priority = dec.get("priority", "normal")
        if priority not in VALID_PRIORITIES:
            priority = "normal"
            
        category = dec.get("category", "general")
        if category not in VALID_CATEGORIES:
            category = "general"
            
        assigned = dec.get("assigned_to", "tier1-support")

        action = {
            "action_type": "classify",
            "email_id": dec.get("email_id", ""),
            "decision": {
                "priority": priority,
                "category": category,
                "assigned_to": assigned,
                "notes": dec.get("notes", ""),
            },
        }

        # Step Environment
        sr = http.post(
            f"{base_url}/step",
            json={"session_id": session_id, "action": action},
        )
        sr.raise_for_status()
        result_data = sr.json()
        done = result_data.get("done", False)

        step_reward = result_data.get("reward", {}).get("step_reward", 0)

        # --- [STEP] block ---
        print("[STEP]")
        print(f"step: {step_num}")
        print(f"action: {json.dumps(action)}")
        print(f"reward: {step_reward}")
        
        step_num += 1

    # End Environment & Score
    score_r = http.get(f"{base_url}/score", params={"session_id": session_id})
    score_r.raise_for_status()
    report = score_r.json()
    
    # --- [END] block ---
    print("[END]")
    print(f"task_score: {report.get('task_score', 0):.4f}")
    print(f"accuracy: {report.get('accuracy', 0):.4f}")
    print(f"coverage: {report.get('coverage', 0):.4f}")


def main() -> None:
    parser = argparse.ArgumentParser(description="OpenEnv Inference Script")
    parser.add_argument("--task", choices=["easy", "medium", "hard", "all"], default="easy")
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL)
    args = parser.parse_args()

    if not HF_TOKEN:
        print("Warning: HF_TOKEN environment variable not set. OpenAI Client might fail if authentication is strictly enforced.")

    client = OpenAI(
        api_key=HF_TOKEN or "dummy-token", 
        base_url=API_BASE_URL
    )
    http_client = httpx.Client(timeout=30.0)

    tasks_to_run = ["easy", "medium", "hard"] if args.task == "all" else [args.task]
    
    for t in tasks_to_run:
        run_task(client, http_client, args.base_url, t)

if __name__ == "__main__":
    main()