# Ralph Wiggum Loop Skill

Run a persistent task loop that keeps working until a task is fully complete.

## Usage
```
/ralph-loop "<task description>" --completion-promise "<PROMISE_TEXT>" --max-iterations <N>
```

## Instructions

Given the task description from $ARGUMENTS:
1. Parse the task, completion promise string, and max iterations
2. Begin working on the task
3. After each step, check: has the completion condition been met?
   - For promise-based: did Claude output `<promise>PROMISE_TEXT</promise>`?
   - For file-based: has the task file moved to `/Done`?
4. If complete → stop and report success
5. If not complete and iterations remain → continue with next step
6. If max iterations reached → write a status report to `Needs_Action/INCOMPLETE_<task>.md`

## Example
```
/ralph-loop "Process all files in /Needs_Action, move to /Done when complete" \
  --completion-promise "INBOX_PROCESSED" \
  --max-iterations 10
```

## Notes
- This skill implements the Ralph Wiggum Stop Hook pattern
- It prevents the agent from exiting until the task is genuinely complete
- Always set a reasonable max-iterations to prevent infinite loops
