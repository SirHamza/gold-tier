"""stop_hook.py — Ralph Wiggum Stop Hook (Gold Tier)

This script is registered as a Claude Code "stop" hook. It intercepts Claude's
exit and determines whether the current task is genuinely complete.

How it works:
  1. Claude writes a task state file when starting a ralph-loop task:
       VAULT/Plans/RALPH_STATE_<task_id>.json
  2. On exit, this hook reads that file
  3. If task is NOT complete (file not moved to /Done, promise not output):
       - Exits with code 1 (blocks Claude from stopping)
       - Re-injects the task prompt so Claude continues
  4. If task IS complete → exits 0 (allows Claude to stop)

Claude Code hook registration (in .claude/settings.json):
  {
    "hooks": {
      "Stop": [
        {
          "matcher": "",
          "hooks": [
            { "type": "command", "command": "python hooks/stop_hook.py" }
          ]
        }
      ]
    }
  }

Environment:
  VAULT_PATH          — path to Obsidian vault
  RALPH_MAX_ITERATIONS — max re-inject cycles (default: 10)

Exit codes:
  0  — task complete, allow Claude to stop
  1  — task incomplete, Claude Code will re-inject and continue
"""
import json
import os
import sys
from pathlib import Path
from datetime import datetime

VAULT_PATH = Path(os.getenv("VAULT_PATH", "./AI_Employee_Vault"))
PLANS = VAULT_PATH / "Plans"
DONE = VAULT_PATH / "Done"
LOGS = VAULT_PATH / "Logs"
MAX_ITERATIONS = int(os.getenv("RALPH_MAX_ITERATIONS", "10"))

STATE_GLOB = "RALPH_STATE_*.json"


def log(msg: str):
    """Write a timestamped line to stderr (visible in Claude Code logs)."""
    print(f"[RalphHook {datetime.now().strftime('%H:%M:%S')}] {msg}", file=sys.stderr)


def load_state(state_file: Path) -> dict:
    try:
        return json.loads(state_file.read_text())
    except Exception:
        return {}


def save_state(state_file: Path, state: dict):
    state_file.write_text(json.dumps(state, indent=2))


def task_is_complete(state: dict) -> bool:
    """Check whether the task signalled completion."""
    task_id = state.get("task_id", "")

    # Strategy 1: File-based — task file must be in /Done
    task_file = state.get("task_file")
    if task_file:
        done_path = DONE / Path(task_file).name
        if done_path.exists():
            log(f"Task {task_id}: file found in /Done — complete")
            return True

    # Strategy 2: Promise-based — completion_promise written to state
    if state.get("promise_seen"):
        log(f"Task {task_id}: promise already seen — complete")
        return True

    return False


def read_hook_input() -> dict:
    """
    Claude Code passes hook context via stdin as JSON.
    Contains: transcript_path, session_id, etc.
    We also read any RALPH_STATE files.
    """
    try:
        raw = sys.stdin.read()
        return json.loads(raw) if raw.strip() else {}
    except Exception:
        return {}


def check_promise_in_output(hook_input: dict, promise: str) -> bool:
    """
    Check Claude's most recent output for the completion promise tag.
    Claude Code may pass the transcript path or last output in hook_input.
    """
    # Try to find promise in transcript
    transcript_path = hook_input.get("transcript_path")
    if transcript_path and Path(transcript_path).exists():
        try:
            content = Path(transcript_path).read_text(encoding="utf-8", errors="ignore")
            if f"<promise>{promise}</promise>" in content:
                return True
        except Exception:
            pass

    # Also check if passed directly
    last_output = hook_input.get("last_output", "")
    if promise and f"<promise>{promise}</promise>" in last_output:
        return True

    return False


def main():
    hook_input = read_hook_input()

    # Find active Ralph state files
    PLANS.mkdir(parents=True, exist_ok=True)
    state_files = list(PLANS.glob(STATE_GLOB))

    if not state_files:
        # No active Ralph task — allow Claude to stop normally
        log("No active Ralph task found — allowing stop")
        sys.exit(0)

    # Process each active state file (usually only one)
    for state_file in state_files:
        state = load_state(state_file)
        task_id = state.get("task_id", "unknown")
        iteration = state.get("iteration", 0)
        max_iter = state.get("max_iterations", MAX_ITERATIONS)
        promise = state.get("completion_promise", "")

        log(f"Task '{task_id}': iteration {iteration}/{max_iter}")

        # Check promise in Claude's output
        if promise and check_promise_in_output(hook_input, promise):
            state["promise_seen"] = True
            save_state(state_file, state)

        if task_is_complete(state):
            # Clean up state file
            done_state = DONE / state_file.name
            state_file.rename(done_state)
            log(f"Task '{task_id}' complete — allowing stop")
            # Log completion
            _log_completion(task_id, iteration, "complete")
            sys.exit(0)

        if iteration >= max_iter:
            log(f"Task '{task_id}' hit max iterations ({max_iter}) — giving up")
            _create_incomplete_file(task_id, state)
            state_file.unlink(missing_ok=True)
            _log_completion(task_id, iteration, "max_iterations_exceeded")
            sys.exit(0)  # Allow stop after max iterations

        # Task not complete — increment iteration and re-inject
        state["iteration"] = iteration + 1
        save_state(state_file, state)

        prompt = state.get("prompt", "Continue working on the task until complete.")
        log(f"Task '{task_id}' not complete — re-injecting (iteration {iteration + 1})")

        # Output the re-inject prompt to stdout (Claude Code reads this)
        print(json.dumps({
            "decision": "block",
            "reason": f"Task '{task_id}' not yet complete (iteration {iteration + 1}/{max_iter})",
            "suppressOutput": False,
        }))
        sys.exit(1)

    sys.exit(0)


def _log_completion(task_id: str, iterations: int, result: str):
    today = datetime.now().strftime("%Y-%m-%d")
    log_file = LOGS / f"{today}.json"
    LOGS.mkdir(parents=True, exist_ok=True)

    existing = []
    if log_file.exists():
        try:
            existing = json.loads(log_file.read_text())
        except Exception:
            existing = []

    existing.append({
        "timestamp": datetime.now().isoformat(),
        "action_type": "ralph_loop",
        "task_id": task_id,
        "iterations": iterations,
        "result": result,
    })
    log_file.write_text(json.dumps(existing, indent=2))


def _create_incomplete_file(task_id: str, state: dict):
    """Create an escalation file when max iterations are exceeded."""
    VAULT_PATH / "Needs_Action"
    esc = VAULT_PATH / "Needs_Action" / f"INCOMPLETE_{task_id}.md"
    esc.write_text(f"""---
type: incomplete_task
task_id: "{task_id}"
iterations_used: {state.get('iteration', 0)}
max_iterations: {state.get('max_iterations', MAX_ITERATIONS)}
created: {datetime.now().isoformat()}
status: needs_review
---

## Incomplete Ralph Loop Task

The autonomous task `{task_id}` reached its maximum iteration limit without completing.

**Prompt was:**
{state.get('prompt', 'N/A')}

### Action Required
Review the task manually and either:
1. Re-run with a clearer prompt
2. Complete the steps manually
3. Move to /Done if actually complete
""", encoding="utf-8")


if __name__ == "__main__":
    main()
