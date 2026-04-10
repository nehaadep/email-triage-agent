"""
EmailTriageEnv – full OpenEnv-compliant environment for email triage.

Public API
----------
    env = EmailTriageEnv(task_id="easy")
    obs  = env.reset()           # → Observation
    res  = env.step(action)      # → StepResult
    st   = env.state()           # → EnvironmentState
    rep  = env.final_score()     # → Dict  (call after done)
"""

from __future__ import annotations

import copy
from typing import Any, Dict, List, Optional, Tuple

from openenv_browser.data import TASKS
from openenv_browser.grader import grade_decision, grade_episode
from openenv_browser.models import (
    Action,
    ActionType,
    Email,
    EnvironmentState,
    Observation,
    Reward,
    StepResult,
)

# ── Per-task action budget ────────────────────────────────────────────────────

TASK_BUDGETS: Dict[str, int] = {"easy": 15, "medium": 30, "hard": 50}

# ── Simulated time cost (seconds) per action type ────────────────────────────

ACTION_TIME_COST: Dict[ActionType, int] = {
    ActionType.CLASSIFY:  30,
    ActionType.ROUTE:     20,
    ActionType.RESPOND:  120,
    ActionType.ARCHIVE:   10,
    ActionType.ESCALATE:  60,
}

# ── Reward shaping constants ──────────────────────────────────────────────────

R_CORRECT_PRIORITY  =  0.15
R_CORRECT_CATEGORY  =  0.10
R_CORRECT_ROUTING   =  0.10
R_COMPLETE_BONUS    =  0.05   # all three correct in one step
R_ARCHIVE_CORRECT   =  0.15   # archiving spam / low-priority
R_ESCALATE_CORRECT  =  0.20   # escalating genuinely urgent legal/technical
P_WRONG_PRIORITY    = -0.05
P_ARCHIVE_WRONG     = -0.10   # archiving an important email
P_ESCALATE_WRONG    = -0.20   # escalating spam / low-priority
P_REPEAT_ACTION     = -0.10   # acting on already-processed email
P_INVALID_EMAIL     = -0.05   # email_id not in inbox


class EmailTriageEnv:
    """
    Email triage environment implementing the OpenEnv step / reset / state API.

    Parameters
    ----------
    task_id : str
        One of ``"easy"``, ``"medium"``, or ``"hard"``.
    """

    VALID_TASKS = ("easy", "medium", "hard")

    def __init__(self, task_id: str = "easy") -> None:
        if task_id not in self.VALID_TASKS:
            raise ValueError(
                f"task_id must be one of {self.VALID_TASKS}, got {task_id!r}"
            )
        self.task_id      = task_id
        self._task_data   = TASKS[task_id]
        self._ground_truth: Dict[str, Dict] = self._task_data["ground_truth"]
        self._max_budget  = TASK_BUDGETS[task_id]

        # Episode state – initialised properly by reset()
        self._inbox:            List[Email]        = []
        self._processed:        List[Dict[str, Any]] = []
        self._processed_ids:    set                = set()
        self._step_count:       int                = 0
        self._elapsed:          float              = 0.0
        self._cumulative_reward: float             = 0.0
        self._done:             bool               = False

    # ── OpenEnv Core API ─────────────────────────────────────────────────────

    def reset(self) -> Observation:
        """Reset the episode and return the initial observation."""
        self._inbox            = [Email(**e) for e in self._task_data["emails"]]
        self._processed        = []
        self._processed_ids    = set()
        self._step_count       = 0
        self._elapsed          = 0.0
        self._cumulative_reward = 0.0
        self._done             = False
        return self._make_observation()

    def step(self, action: Action) -> StepResult:
        """
        Execute one action and return (observation, reward, done, info).

        The episode ends when the inbox is empty or the budget is exhausted.
        Calling ``step()`` after ``done=True`` is safe and returns a zero reward.
        """
        if self._done:
            return StepResult(
                observation=self._make_observation(),
                reward=Reward(
                    step_reward=0.0,
                    cumulative_reward=self._cumulative_reward,
                    done=True,
                    message="Episode already finished – no-op.",
                ),
                done=True,
                info={"warning": "step() called after done=True"},
            )

        self._step_count += 1
        step_reward, breakdown, message = self._compute_reward(action)
        self._cumulative_reward = round(self._cumulative_reward + step_reward, 4)
        self._apply_action(action)

        budget_remaining = self._max_budget - self._step_count
        done = budget_remaining <= 0 or len(self._inbox) == 0
        self._done = done

        if done:
            message += " | Episode complete."

        return StepResult(
            observation=self._make_observation(),
            reward=Reward(
                step_reward=round(step_reward, 4),
                cumulative_reward=self._cumulative_reward,
                done=done,
                breakdown=breakdown,
                message=message,
            ),
            done=done,
            info={
                "step":             self._step_count,
                "budget_remaining": budget_remaining,
                "emails_remaining": len(self._inbox),
            },
        )

    def state(self) -> EnvironmentState:
        """Return a full snapshot of the current environment state."""
        return EnvironmentState(
            task_id=self.task_id,
            step=self._step_count,
            inbox=[e.model_dump() for e in self._inbox],
            processed=copy.deepcopy(self._processed),
            elapsed_seconds=self._elapsed,
            budget_remaining=self._max_budget - self._step_count,
            cumulative_reward=self._cumulative_reward,
            done=self._done,
        )

    def final_score(self) -> Dict[str, Any]:
        """
        Compute and return the episode grading report.
        Should be called after the episode is done.
        """
        return grade_episode(
            processed=self._processed,
            ground_truth=self._ground_truth,
            total_emails=len(self._task_data["emails"]),
            budget_used=self._step_count,
            max_budget=self._max_budget,
            elapsed_seconds=self._elapsed,
        )

    # ── Internal helpers ──────────────────────────────────────────────────────

    def _make_observation(self) -> Observation:
        return Observation(
            task_id=self.task_id,
            step=self._step_count,
            inbox=list(self._inbox),
            processed=copy.deepcopy(self._processed),
            backlog_size=len(self._inbox),
            elapsed_seconds=self._elapsed,
            budget_remaining=self._max_budget - self._step_count,
        )

    def _find_email(self, email_id: str) -> Optional[Email]:
        for e in self._inbox:
            if e.email_id == email_id:
                return e
        return None

    def _apply_action(self, action: Action) -> None:
        """Update inbox and processed list; advance simulated clock."""
        self._elapsed += ACTION_TIME_COST.get(action.action_type, 30)

        email = self._find_email(action.email_id)
        if email is None:
            return  # invalid or already-processed email – no state mutation

        record: Dict[str, Any] = {
            "email_id":    action.email_id,
            "action_type": action.action_type.value,
            "step":        self._step_count,
        }

        if action.decision:
            record["decision"] = {
                "priority":    action.decision.priority.value,
                "category":    action.decision.category.value,
                "assigned_to": action.decision.assigned_to,
                "draft_reply": action.decision.draft_reply,
            }

        if action.reply_text:
            record["reply_text"] = action.reply_text

        if action.escalation_reason:
            record["escalation_reason"] = action.escalation_reason

        self._inbox = [e for e in self._inbox if e.email_id != action.email_id]
        self._processed.append(record)
        self._processed_ids.add(action.email_id)

    def _compute_reward(
        self, action: Action
    ) -> Tuple[float, Dict[str, float], str]:
        """
        Compute a shaped step reward.

        Returns
        -------
        (total_reward, breakdown_dict, human_readable_message)
        """
        breakdown: Dict[str, float] = {}
        messages:  List[str]        = []
        total = 0.0

        # ── Guard: repeat action on already-processed email ───────────────────
        if action.email_id in self._processed_ids:
            breakdown["repeat_penalty"] = P_REPEAT_ACTION
            return P_REPEAT_ACTION, breakdown, "Repeat action on already-processed email."

        email = self._find_email(action.email_id)

        # ── Guard: email_id not found in inbox ────────────────────────────────
        if email is None:
            breakdown["invalid_email"] = P_INVALID_EMAIL
            return P_INVALID_EMAIL, breakdown, f"Email {action.email_id!r} not in inbox."

        truth = self._ground_truth.get(action.email_id)

        # ── CLASSIFY / ROUTE ──────────────────────────────────────────────────
        if action.action_type in (ActionType.CLASSIFY, ActionType.ROUTE):
            if action.decision is None:
                breakdown["missing_decision"] = -0.05
                return -0.05, breakdown, "CLASSIFY/ROUTE requires a decision object."

            dec          = action.decision
            pred_priority = dec.priority.value
            pred_category = dec.category.value
            pred_routing  = dec.assigned_to

            if truth:
                # Priority
                p_rank = {"urgent": 4, "high": 3, "normal": 2, "low": 1, "spam": 0}
                p_match = pred_priority == truth["priority"]
                p_close = abs(
                    p_rank.get(pred_priority, -1) - p_rank.get(truth["priority"], -1)
                ) == 1

                if p_match:
                    pr = R_CORRECT_PRIORITY
                    messages.append("✓ Priority")
                elif p_close:
                    pr = R_CORRECT_PRIORITY * 0.5
                    messages.append("~ Priority (close)")
                else:
                    pr = P_WRONG_PRIORITY
                    messages.append("✗ Priority")
                breakdown["priority"] = pr
                total += pr

                # Category
                c_match = pred_category == truth["category"]
                if c_match:
                    cr = R_CORRECT_CATEGORY
                    messages.append("✓ Category")
                else:
                    cr = 0.0
                    messages.append("✗ Category")
                breakdown["category"] = cr
                total += cr

                # Routing
                rr = 0.0
                if pred_routing == truth["assigned_to"]:
                    rr = R_CORRECT_ROUTING
                    messages.append("✓ Routing")
                elif truth["assigned_to"].split("-")[0] in pred_routing:
                    rr = R_CORRECT_ROUTING * 0.5
                    messages.append("~ Routing (partial)")
                else:
                    messages.append("✗ Routing")
                breakdown["routing"] = rr
                total += rr

                # Bonus: all three correct in one step
                if p_match and c_match and rr == R_CORRECT_ROUTING:
                    breakdown["complete_triage_bonus"] = R_COMPLETE_BONUS
                    total += R_COMPLETE_BONUS
                    messages.append("★ Complete triage")

        # ── ARCHIVE ───────────────────────────────────────────────────────────
        elif action.action_type == ActionType.ARCHIVE:
            if truth:
                if truth["priority"] in ("spam", "low"):
                    breakdown["archive_correct"] = R_ARCHIVE_CORRECT
                    total += R_ARCHIVE_CORRECT
                    messages.append("✓ Archived correctly")
                else:
                    breakdown["archive_wrong"] = P_ARCHIVE_WRONG
                    total += P_ARCHIVE_WRONG
                    messages.append("✗ Archived important email")

        # ── ESCALATE ──────────────────────────────────────────────────────────
        elif action.action_type == ActionType.ESCALATE:
            if truth:
                if truth["priority"] == "urgent" and truth["category"] in ("legal", "technical"):
                    breakdown["escalate_correct"] = R_ESCALATE_CORRECT
                    total += R_ESCALATE_CORRECT
                    messages.append("✓ Correct escalation")
                elif truth["priority"] in ("low", "spam"):
                    breakdown["escalate_wrong"] = P_ESCALATE_WRONG
                    total += P_ESCALATE_WRONG
                    messages.append("✗ Over-escalated low/spam email")

        # ── RESPOND ───────────────────────────────────────────────────────────
        elif action.action_type == ActionType.RESPOND:
            reply = (action.reply_text or "").strip()
            if len(reply) >= 20:
                breakdown["respond_signal"] = 0.05
                total += 0.05
                messages.append("✓ Reply drafted")
            else:
                breakdown["respond_empty"] = -0.02
                total += -0.02
                messages.append("✗ Empty or trivial reply")

        return round(total, 4), breakdown, " | ".join(messages)
