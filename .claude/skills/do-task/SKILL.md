---
name: do-task
description: Implement one DryDock task end to end (spec → tests → code → check → review → commit). Use when asked to do a task id like T014.
---
Task id: $ARGUMENTS

Status values in task files: `todo`, `in-progress`, `done`, `blocked`. The task file's Status line is the source of truth. PROGRESS.md is edited only on main.

1. Read specs/tasks/<id>*.md and only the spec sections it links. For each "Depends on" task, confirm its task file says `Status: done`. If not, stop and name the blocker. Set this task's status to `in-progress`.
2. If the task touches packages/engine, apps/worker/agents or anything security-related, write a short plan (files, functions, tests) first.
3. Tests first from the acceptance criteria (use the test-writer subagent for bulk cases). Each test docstring cites its REQ ids.
4. Implement only within the task's "Touches" paths. If another file must change, stop and explain why.
5. Run the task's Check command until green, then `make check-fast`.
6. Run the spec-reviewer subagent with the task id. Fix every correctness gap; ignore style. Re-run checks.
7. In the task file: tick the acceptance boxes and set `Status: done`. If you cannot finish, set `Status: blocked` and say why. Do NOT edit PROGRESS.md (only main updates it). Commit "<id>: <title>" with the REQ ids in the body, using the standard commit attribution (Co-Authored-By trailer). Do not push.
8. Report: the last lines of the check output, the reviewer verdict, and anything deferred.
