"""OpenEnv Email Triage Environment – public API."""

from openenv_browser.env import EmailTriageEnv
from openenv_browser.models import (
    Action,
    ActionType,
    Category,
    Email,
    EnvironmentState,
    Observation,
    Priority,
    Reward,
    StepResult,
    TriageDecision,
)

__all__ = [
    "EmailTriageEnv",
    "Action",
    "ActionType",
    "Category",
    "Email",
    "EnvironmentState",
    "Observation",
    "Priority",
    "Reward",
    "StepResult",
    "TriageDecision",
]

__version__ = "0.1.0"
