#!/bin/bash
# validate-submission.sh – Pre-submission checklist for OpenEnv Email Triage
# Run this script to verify everything works before pushing to HuggingFace.

set -euo pipefail

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

pass() { echo -e "${GREEN}✓ $1${NC}"; }
fail() { echo -e "${RED}✗ $1${NC}"; exit 1; }
warn() { echo -e "${YELLOW}⚠ $1${NC}"; }

echo "============================================"
echo "  OpenEnv Email Triage – Submission Validator"
echo "============================================"
echo

# 1. Required files
echo "── Checking required files ──"
for f in openenv.yaml Dockerfile requirements.txt pyproject.toml README.md \
         baseline_agent.py inference.py \
         openenv_browser/__init__.py openenv_browser/models.py \
         openenv_browser/data.py openenv_browser/env.py \
         openenv_browser/grader.py openenv_browser/server.py \
         tests/test_env.py; do
    [ -f "$f" ] && pass "$f exists" || fail "$f missing!"
done
echo

# 2. openenv.yaml has required tags
echo "── Checking openenv.yaml ──"
grep -q "openenv" openenv.yaml && pass "openenv tag present" || fail "openenv tag missing"
grep -q "easy" openenv.yaml    && pass "easy task defined"   || fail "easy task missing"
grep -q "medium" openenv.yaml  && pass "medium task defined" || fail "medium task missing"
grep -q "hard" openenv.yaml    && pass "hard task defined"   || fail "hard task missing"
echo

# 3. Python imports work
echo "── Checking Python imports ──"
python -c "from openenv_browser import EmailTriageEnv, Action, ActionType, Priority, Category, TriageDecision" \
    && pass "All core imports OK" || fail "Import error!"
python -c "from openenv_browser.server import app" \
    && pass "Server import OK" || fail "Server import error!"
echo

# 4. Tests pass
echo "── Running tests ──"
python -m pytest tests/ -v --tb=short || fail "Tests failed!"
echo

# 5. Quick smoke-test of the environment
echo "── Smoke testing environment ──"
python -c "
from openenv_browser import EmailTriageEnv, Action, ActionType, Priority, Category, TriageDecision
for task in ('easy', 'medium', 'hard'):
    env = EmailTriageEnv(task_id=task)
    obs = env.reset()
    assert obs.task_id == task
    assert len(obs.inbox) > 0
    # Take one step
    e = obs.inbox[0]
    a = Action(
        action_type=ActionType.CLASSIFY,
        email_id=e.email_id,
        decision=TriageDecision(
            priority=Priority.NORMAL,
            category=Category.GENERAL,
            assigned_to='tier1-support',
        ),
    )
    result = env.step(a)
    assert result.reward.step_reward is not None
    st = env.state()
    assert st.step == 1
    print(f'  {task}: inbox={len(obs.inbox)}, step_reward={result.reward.step_reward:+.2f}  OK')
print('All smoke tests passed.')
" && pass "Smoke tests passed" || fail "Smoke test failed!"
echo

# 6. Dockerfile syntax check
echo "── Checking Dockerfile ──"
grep -q "EXPOSE 7860" Dockerfile && pass "Port 7860 exposed" || fail "Port 7860 not exposed"
grep -q "uvicorn" Dockerfile     && pass "uvicorn CMD present" || fail "uvicorn CMD missing"
echo

# 7. README has HF front matter
echo "── Checking README front matter ──"
head -10 README.md | grep -q "sdk: docker" && pass "sdk: docker found" || warn "sdk: docker not in front matter"
echo

echo "============================================"
echo -e "  ${GREEN}All checks passed!${NC}"
echo "============================================"
