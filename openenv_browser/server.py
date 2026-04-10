"""
FastAPI REST server for the OpenEnv Email Triage environment.

Endpoints
---------
POST /reset              – start a new episode
POST /step               – execute one action
GET  /state?session_id=  – inspect current state
GET  /score?session_id=  – final episode score
GET  /tasks              – list available tasks
GET  /health             – liveness probe

Interactive docs available at /docs (Swagger UI).
"""

from __future__ import annotations

import uuid
from typing import Any, Dict, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from openenv_browser.env import EmailTriageEnv
from openenv_browser.models import Action

# ── App setup ─────────────────────────────────────────────────────────────────

app = FastAPI(
    title="OpenEnv Email Triage",
    description=(
        "A real-world AI agent benchmarking environment where agents must "
        "triage a corporate inbox across three difficulty tiers."
    ),
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Session store (in-memory) ─────────────────────────────────────────────────

_sessions: Dict[str, EmailTriageEnv] = {}


def _get_session(session_id: str) -> EmailTriageEnv:
    env = _sessions.get(session_id)
    if env is None:
        raise HTTPException(status_code=404, detail=f"Session {session_id!r} not found.")
    return env


# ── Request / Response models ─────────────────────────────────────────────────

class ResetRequest(BaseModel):
    task_id: str = "easy"


class StepRequest(BaseModel):
    session_id: str
    action: Action


# ── Routes ────────────────────────────────────────────────────────────────────

@app.get("/", tags=["system"])
def root() -> Dict[str, str]:
    """Root endpoint for automated pings to verify the app is live."""
    return {"status": "ok", "message": "OpenEnv Email Triage is live. Visit /docs for the API."}

@app.get("/health", tags=["system"])
def health() -> Dict[str, str]:
    """Liveness probe."""
    return {"status": "ok", "service": "openenv-email-triage"}


@app.get("/tasks", tags=["system"])
def list_tasks() -> Dict[str, Any]:
    """List all available tasks with metadata."""
    return {
        "tasks": [
            {
                "id": "easy",
                "description": "5 emails with clear priority and category signals.",
                "difficulty": "easy",
                "max_steps": 15,
                "expected_score_range": [0.70, 0.95],
            },
            {
                "id": "medium",
                "description": "12 emails with mixed signals and some ambiguity.",
                "difficulty": "medium",
                "max_steps": 30,
                "expected_score_range": [0.50, 0.80],
            },
            {
                "id": "hard",
                "description": "20 high-stakes emails requiring nuanced legal/technical/HR judgment.",
                "difficulty": "hard",
                "max_steps": 50,
                "expected_score_range": [0.35, 0.70],
            },
        ]
    }


@app.post("/reset", tags=["environment"])
def reset(req: ResetRequest) -> Dict[str, Any]:
    """
    Start a new episode for the given task.
    Returns a ``session_id`` and the initial observation.
    """
    valid = ("easy", "medium", "hard")
    if req.task_id not in valid:
        raise HTTPException(
            status_code=400,
            detail=f"task_id must be one of {valid}, got {req.task_id!r}.",
        )

    session_id = str(uuid.uuid4())
    env = EmailTriageEnv(task_id=req.task_id)
    obs = env.reset()
    _sessions[session_id] = env

    return {"session_id": session_id, "observation": obs.model_dump()}


@app.post("/step", tags=["environment"])
def step(req: StepRequest) -> Dict[str, Any]:
    """Execute one action and return the step result."""
    env    = _get_session(req.session_id)
    result = env.step(req.action)
    return result.model_dump()


@app.get("/state", tags=["environment"])
def get_state(session_id: str) -> Dict[str, Any]:
    """Return the full current environment state."""
    env = _get_session(session_id)
    return env.state().model_dump()


@app.get("/score", tags=["environment"])
def get_score(session_id: str) -> Dict[str, Any]:
    """Return the final episode grading report."""
    env = _get_session(session_id)
    return env.final_score()


# ── Entry point ───────────────────────────────────────────────────────────────

def main() -> None:  # pragma: no cover
    import uvicorn
    uvicorn.run("openenv_browser.server:app", host="0.0.0.0", port=7860, reload=False)


if __name__ == "__main__":  # pragma: no cover
    main()
