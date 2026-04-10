"""
Unit + integration tests for the OpenEnv Email Triage environment.

Run:  pytest tests/ -v
"""

import pytest

from openenv_browser import (
    EmailTriageEnv,
    Action,
    ActionType,
    Category,
    Priority,
    TriageDecision,
)
from openenv_browser.grader import grade_decision, grade_episode
from openenv_browser.data import TASKS


# ── Fixtures ─────────────────────────────────────────────────────────────────

@pytest.fixture
def easy_env():
    env = EmailTriageEnv(task_id="easy")
    env.reset()
    return env


@pytest.fixture
def medium_env():
    env = EmailTriageEnv(task_id="medium")
    env.reset()
    return env


@pytest.fixture
def hard_env():
    env = EmailTriageEnv(task_id="hard")
    env.reset()
    return env


def make_classify(email_id: str, priority: str, category: str, assigned_to: str) -> Action:
    return Action(
        action_type=ActionType.CLASSIFY,
        email_id=email_id,
        decision=TriageDecision(
            priority=Priority(priority),
            category=Category(category),
            assigned_to=assigned_to,
        ),
    )


# ── Model validation ─────────────────────────────────────────────────────────

def test_priority_enum_values():
    assert Priority.URGENT == "urgent"
    assert Priority.SPAM   == "spam"


def test_action_model_round_trip():
    action = make_classify("e001", "urgent", "technical", "dba-oncall")
    d = action.model_dump()
    assert d["email_id"] == "e001"
    assert d["decision"]["priority"] == "urgent"


# ── Reset ─────────────────────────────────────────────────────────────────────

def test_reset_returns_observation(easy_env):
    env = EmailTriageEnv(task_id="easy")
    obs = env.reset()
    assert obs.task_id == "easy"
    assert obs.step == 0
    assert len(obs.inbox) == 5
    assert obs.backlog_size == 5
    assert obs.budget_remaining == 15


def test_reset_clears_state(easy_env):
    # Take one step
    action = make_classify("e001", "urgent", "technical", "dba-oncall")
    easy_env.step(action)
    # Reset should clear everything
    obs = easy_env.reset()
    assert obs.step == 0
    assert len(obs.processed) == 0
    assert len(obs.inbox) == 5


# ── Step ─────────────────────────────────────────────────────────────────────

def test_step_reduces_inbox(easy_env):
    action = make_classify("e001", "urgent", "technical", "dba-oncall")
    result = easy_env.step(action)
    assert len(result.observation.inbox) == 4
    assert result.observation.step == 1


def test_step_reward_correct_urgent(easy_env):
    # e001 is urgent/technical/dba-oncall – should get positive reward
    action = make_classify("e001", "urgent", "technical", "dba-oncall")
    result = easy_env.step(action)
    assert result.reward.step_reward > 0


def test_step_reward_spam_classified_as_spam(easy_env):
    # e003 is spam
    action = make_classify("e003", "spam", "spam", "spam-filter")
    result = easy_env.step(action)
    assert result.reward.step_reward > 0


def test_step_reward_wrong_priority(easy_env):
    # e001 is urgent, marking as low should penalise
    action = make_classify("e001", "low", "general", "tier1-support")
    result = easy_env.step(action)
    assert result.reward.step_reward < 0


def test_step_repeat_action_penalty(easy_env):
    action = make_classify("e001", "urgent", "technical", "dba-oncall")
    easy_env.step(action)
    # Try the same email again
    result = easy_env.step(action)
    assert result.reward.step_reward < 0


def test_step_archive_spam(easy_env):
    action = Action(action_type=ActionType.ARCHIVE, email_id="e003")
    result = easy_env.step(action)
    assert result.reward.step_reward > 0


def test_step_done_when_inbox_empty(easy_env):
    email_ids = [e["email_id"] if isinstance(e, dict) else e.email_id for e in easy_env.state().inbox]
    for eid in email_ids:
        result = easy_env.step(make_classify(eid, "normal", "general", "tier1-support"))
    assert result.done is True


def test_step_done_after_budget_exhausted():
    env = EmailTriageEnv(task_id="easy")
    env.reset()
    # Use up all budget with a nonsense email ID
    for _ in range(15):
        result = env.step(Action(action_type=ActionType.ARCHIVE, email_id="nonexistent"))
    assert result.done is True


# ── State ─────────────────────────────────────────────────────────────────────

def test_state_reflects_steps(easy_env):
    assert easy_env.state().step == 0
    easy_env.step(make_classify("e001", "urgent", "technical", "dba-oncall"))
    assert easy_env.state().step == 1


def test_state_has_correct_fields(easy_env):
    s = easy_env.state()
    assert hasattr(s, "task_id")
    assert hasattr(s, "step")
    assert hasattr(s, "inbox")
    assert hasattr(s, "processed")
    assert hasattr(s, "elapsed_seconds")
    assert hasattr(s, "budget_remaining")
    assert hasattr(s, "cumulative_reward")
    assert hasattr(s, "done")


# ── Grader ───────────────────────────────────────────────────────────────────

def test_grade_decision_perfect():
    gt = {"e001": {"priority": "urgent", "category": "technical", "assigned_to": "dba-oncall"}}
    score, bd = grade_decision("e001", {"priority": "urgent", "category": "technical", "assigned_to": "dba-oncall"}, gt)
    assert score == 1.0


def test_grade_decision_wrong_priority():
    gt = {"e001": {"priority": "urgent", "category": "technical", "assigned_to": "dba-oncall"}}
    score, bd = grade_decision("e001", {"priority": "low", "category": "technical", "assigned_to": "dba-oncall"}, gt)
    assert score < 1.0
    assert bd["priority"] == 0.0


def test_grade_decision_partial_priority():
    gt = {"e001": {"priority": "urgent", "category": "technical", "assigned_to": "dba-oncall"}}
    score, bd = grade_decision("e001", {"priority": "high", "category": "technical", "assigned_to": "dba-oncall"}, gt)
    assert bd["priority"] == 0.5


def test_grade_decision_unknown_email():
    gt = {}
    score, _ = grade_decision("nonexistent", {}, gt)
    assert score == 0.0


def test_grade_episode_full_coverage():
    gt = TASKS["easy"]["ground_truth"]
    processed = [
        {
            "email_id": eid,
            "decision": {
                "priority": info["priority"],
                "category": info["category"],
                "assigned_to": info["assigned_to"],
            }
        }
        for eid, info in gt.items()
    ]
    report = grade_episode(processed, gt, total_emails=5, budget_used=5, max_budget=15, elapsed_seconds=150)
    assert report["task_score"] == pytest.approx(1.0, abs=0.01)
    assert report["coverage"] == 1.0
    assert report["accuracy"] == 1.0


def test_grade_episode_zero_coverage():
    gt = TASKS["easy"]["ground_truth"]
    report = grade_episode([], gt, total_emails=5, budget_used=0, max_budget=15, elapsed_seconds=0)
    assert report["task_score"] == 0.0


# ── Task data completeness ───────────────────────────────────────────────────

def test_all_tasks_have_emails_and_ground_truth():
    for task_id in ("easy", "medium", "hard"):
        data = TASKS[task_id]
        assert len(data["emails"]) > 0
        assert len(data["ground_truth"]) > 0
        email_ids = {e["email_id"] for e in data["emails"]}
        gt_ids    = set(data["ground_truth"].keys())
        assert email_ids == gt_ids, f"Mismatch in {task_id}: {email_ids ^ gt_ids}"


def test_task_counts():
    assert len(TASKS["easy"]["emails"]) == 5
    assert len(TASKS["medium"]["emails"]) == 12
    assert len(TASKS["hard"]["emails"]) == 20


# ── Medium + Hard smoke tests ─────────────────────────────────────────────────

def test_medium_env_full_episode_no_crash(medium_env):
    gt = TASKS["medium"]["ground_truth"]
    for eid, info in gt.items():
        action = make_classify(eid, info["priority"], info["category"], info["assigned_to"])
        result = medium_env.step(action)
    assert result.done is True
    score = medium_env.final_score()
    assert score["task_score"] > 0.9


def test_hard_env_full_episode_no_crash(hard_env):
    gt = TASKS["hard"]["ground_truth"]
    for eid, info in gt.items():
        action = make_classify(eid, info["priority"], info["category"], info["assigned_to"])
        hard_env.step(action)
    score = hard_env.final_score()
    assert score["task_score"] > 0.9


# ── Escalation action ─────────────────────────────────────────────────────────

def test_escalate_urgent_legal(hard_env):
    action = Action(
        action_type=ActionType.ESCALATE,
        email_id="h005",
        escalation_reason="Legal hold notice requires immediate legal review.",
    )
    result = hard_env.step(action)
    assert result.reward.step_reward > 0


# ── Respond action ───────────────────────────────────────────────────────────

def test_respond_with_good_reply(easy_env):
    action = Action(
        action_type=ActionType.RESPOND,
        email_id="e002",
        reply_text=(
            "Hi Alice, thank you for reaching out. "
            "The extra $140 covers the premium support add-on added in May. "
            "I'll send a detailed breakdown shortly."
        ),
    )
    result = easy_env.step(action)
    assert result.reward.step_reward > 0


def test_respond_with_empty_reply(easy_env):
    action = Action(action_type=ActionType.RESPOND, email_id="e002", reply_text="ok")
    result = easy_env.step(action)
    assert result.reward.step_reward < 0
