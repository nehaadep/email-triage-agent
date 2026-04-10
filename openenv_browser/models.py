"""
Typed Pydantic models for the Email Triage OpenEnv environment.

Observation, Action, Reward, StepResult, EnvironmentState — all
use Pydantic v2 for strict validation and clean JSON serialisation.
"""

from __future__ import annotations

from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


# ── Enumerations ──────────────────────────────────────────────────────────────

class Priority(str, Enum):
    URGENT = "urgent"
    HIGH   = "high"
    NORMAL = "normal"
    LOW    = "low"
    SPAM   = "spam"


class Category(str, Enum):
    BILLING   = "billing"
    TECHNICAL = "technical"
    SALES     = "sales"
    HR        = "hr"
    LEGAL     = "legal"
    GENERAL   = "general"
    SPAM      = "spam"


class ActionType(str, Enum):
    CLASSIFY = "classify"   # label priority + category + routing
    ROUTE    = "route"      # assign to queue / team
    RESPOND  = "respond"    # draft a short reply
    ARCHIVE  = "archive"    # mark as handled / no action needed
    ESCALATE = "escalate"   # send to manager / legal / executive


# ── Sub-models ────────────────────────────────────────────────────────────────

class Email(BaseModel):
    email_id:      str
    subject:       str
    sender:        str
    body:          str
    received_at:   str                              # ISO 8601 timestamp
    attachments:   List[str]  = Field(default_factory=list)
    thread_length: int        = 1                  # number of messages in thread


class TriageDecision(BaseModel):
    priority:    Priority
    category:    Category
    assigned_to: str                               # queue / team name
    draft_reply: Optional[str] = None
    notes:       Optional[str] = None


# ── Core OpenEnv models ───────────────────────────────────────────────────────

class Observation(BaseModel):
    """Everything the agent sees at each step."""
    task_id:          str
    step:             int
    inbox:            List[Email]            # emails waiting to be triaged
    processed:        List[Dict[str, Any]]   # completed decisions so far
    backlog_size:     int                    # total unprocessed count
    elapsed_seconds:  float                 # simulated wall-clock time used
    budget_remaining: int                   # agent actions left this episode


class Action(BaseModel):
    """One action the agent can take per step."""
    action_type:       ActionType
    email_id:          str
    decision:          Optional[TriageDecision] = None   # required for CLASSIFY/ROUTE
    escalation_reason: Optional[str]            = None   # required for ESCALATE
    reply_text:        Optional[str]            = None   # required for RESPOND


class Reward(BaseModel):
    """Reward signal returned after each step."""
    step_reward:       float = Field(ge=-1.0, le=1.0)
    cumulative_reward: float
    done:              bool
    breakdown:         Dict[str, float] = Field(default_factory=dict)
    message:           str = ""


class StepResult(BaseModel):
    observation: Observation
    reward:      Reward
    done:        bool
    info:        Dict[str, Any] = Field(default_factory=dict)


class EnvironmentState(BaseModel):
    task_id:           str
    step:              int
    inbox:             List[Any]            # list of email dicts
    processed:         List[Dict[str, Any]]
    elapsed_seconds:   float
    budget_remaining:  int
    cumulative_reward: float
    done:              bool
