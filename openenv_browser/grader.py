"""
Deterministic agent graders for each task.

grade_decision() – scores a single triage decision (0.0 – 1.0).
grade_episode()  – aggregates per-decision scores into a final episode report.

Scoring weights: priority 40 %, category 30 %, routing 30 %.
Partial credit is given for close-but-not-exact answers.
"""

from __future__ import annotations
from typing import Any, Dict, Tuple

# ── Priority adjacency (for partial credit) ───────────────────────────────────

PRIORITY_RANK: Dict[str, int] = {
    "urgent": 4,
    "high":   3,
    "normal": 2,
    "low":    1,
    "spam":   0,
}

# ── Category compatibility groups ─────────────────────────────────────────────

CATEGORY_GROUPS: Dict[str, set] = {
    "billing":   {"billing"},
    "technical": {"technical"},
    "sales":     {"sales"},
    "hr":        {"hr"},
    "legal":     {"legal"},
    "general":   {"general", "hr", "sales"},  # internal/misc – wider tolerance
    "spam":      {"spam"},
}

# ── Queue family aliases (partial credit for same-family routing) ─────────────

QUEUE_FAMILIES: Dict[str, str] = {
    "dba-oncall":            "technical-oncall",
    "sre-oncall":            "technical-oncall",
    "payments-oncall":       "technical-oncall",
    "security-team":         "technical-security",
    "sre-team":              "technical-security",
    "tier1-support":         "support",
    "tier2-support":         "support",
    "billing-support":       "billing",
    "billing-escalation":    "billing",
    "finance-ap":            "billing",
    "hr-ops":                "hr",
    "hr-legal":              "hr",
    "hr-oncall":             "hr",
    "legal-team":            "legal",
    "legal-and-dpo":         "legal",
    "legal-and-exec":        "legal",
    "legal-and-hr":          "legal",
    "legal-and-engineering": "legal",
    "sales-team":            "sales",
    "sales-enterprise":      "sales",
    "sales-director":        "sales",
    "sales-ops":             "sales",
    "admin-ops":             "general",
    "archive":               "general",
    "customer-success":      "general",
    "developer-relations":   "technical",
    "spam-filter":           "spam",
}


# ── Scoring helpers ───────────────────────────────────────────────────────────

def _priority_score(predicted: str, truth: str) -> float:
    """Full credit if exact; half credit if one rank off; zero otherwise."""
    if predicted == truth:
        return 1.0
    diff = abs(
        PRIORITY_RANK.get(predicted, -99)
        - PRIORITY_RANK.get(truth, -99)
    )
    return 0.5 if diff == 1 else 0.0


def _category_score(predicted: str, truth: str) -> float:
    """Full credit if exact; half credit if in the same broad group."""
    if predicted == truth:
        return 1.0
    truth_group = CATEGORY_GROUPS.get(truth, {truth})
    return 0.5 if predicted in truth_group else 0.0


def _routing_score(predicted: str, truth: str) -> float:
    """Full credit if exact; half credit if in the same queue family."""
    if predicted == truth:
        return 1.0
    p_fam = QUEUE_FAMILIES.get(predicted)
    t_fam = QUEUE_FAMILIES.get(truth)
    return 0.5 if (p_fam and t_fam and p_fam == t_fam) else 0.0


# ── Public grader API ─────────────────────────────────────────────────────────

def grade_decision(
    email_id: str,
    decision: Dict[str, Any],
    ground_truth: Dict[str, Dict],
) -> Tuple[float, Dict[str, float]]:
    """
    Grade a single triage decision against ground truth.

    Returns
    -------
    (overall_score, breakdown_dict)
        overall_score  – weighted average in [0.0, 1.0]
        breakdown_dict – per-dimension scores {"priority", "category", "routing", "overall"}
    """
    truth = ground_truth.get(email_id)
    if truth is None:
        return 0.0, {"error": 0.0}

    p_score = _priority_score(decision.get("priority", ""),    truth["priority"])
    c_score = _category_score(decision.get("category", ""),    truth["category"])
    r_score = _routing_score( decision.get("assigned_to", ""), truth["assigned_to"])

    overall = 0.40 * p_score + 0.30 * c_score + 0.30 * r_score
    breakdown = {
        "priority": p_score,
        "category": c_score,
        "routing":  r_score,
        "overall":  round(overall, 4),
    }
    return round(overall, 4), breakdown


def grade_episode(
    processed: list,
    ground_truth: Dict[str, Dict],
    total_emails: int,
    budget_used: int,
    max_budget: int,
    elapsed_seconds: float,
) -> Dict[str, Any]:
    """
    Grade the full episode at completion.

    Formula
    -------
    task_score = accuracy × coverage − 0.05 × efficiency_penalty

    Where
        accuracy          = mean per-email score (weighted 40/30/30)
        coverage          = emails_processed / total_emails
        efficiency_penalty = max(0, (budget_used − total_emails) / max_budget)
    """
    if total_emails == 0:
        return {"task_score": 0.0, "message": "No emails in task."}

    email_scores = []
    per_email: Dict[str, Any] = {}

    for entry in processed:
        eid   = entry.get("email_id", "")
        score, breakdown = grade_decision(eid, entry.get("decision", {}), ground_truth)
        email_scores.append(score)
        per_email[eid] = {"score": score, "breakdown": breakdown}

    coverage          = len(email_scores) / total_emails
    avg_accuracy      = sum(email_scores) / len(email_scores) if email_scores else 0.0
    efficiency_penalty = max(0.0, (budget_used - total_emails) / max_budget)

    task_score = avg_accuracy * coverage - 0.05 * efficiency_penalty
    task_score = round(max(0.0, min(1.0, task_score)), 4)

    return {
        "task_score":         task_score,
        "accuracy":           round(avg_accuracy, 4),
        "coverage":           round(coverage,     4),
        "emails_processed":   len(email_scores),
        "total_emails":       total_emails,
        "efficiency_penalty": round(efficiency_penalty, 4),
        "per_email":          per_email,
    }
