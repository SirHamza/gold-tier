# ralph-loop

**Trigger:** `/ralph-loop`
**Category:** Persistence / Autonomous Execution
**Tier:** Silver

## What It Does
Implements the "Ralph Wiggum" persistent loop pattern — keeps Claude working on a task until it's genuinely complete, rather than stopping prematurely. Prevents the "lazy agent" problem.

## When to Use
- For multi-step tasks that require iteration (e.g., processing all inbox items)
- When Claude needs to keep working until a file moves to `/Done`
- For any autonomous task that shouldn't exit until verified complete

## Usage
```
/ralph-loop "<task description>" --completion-promise "<PROMISE_TEXT>" --max-iterations <N>
```

## Steps Executed
1. Parse task description, completion promise string, max iterations from `$ARGUMENTS`
2. Begin working on the task
3. After each step, check completion condition:
   - Promise-based: did output contain `<promise>PROMISE_TEXT</promise>`?
   - File-based: has the task file moved to `/Done/`?
4. If complete → stop and report success
5. If not complete + iterations remain → continue
6. If max iterations reached → write status to `Needs_Action/INCOMPLETE_<task>.md`

## Example
```
/ralph-loop "Process all files in /Needs_Action, move to /Done when complete" \
  --completion-promise "INBOX_PROCESSED" \
  --max-iterations 10
```

## Completion Signal
Reports success or writes incomplete status file.
