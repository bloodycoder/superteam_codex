# superteam_codex file protocol

## Required inputs

- `working/spec.md`: source of truth for requested behavior

## Workflow control files

- `working/run-config.md`: phase configuration and workflow knobs
- `working/state.md`: current phase, current task, and last known status

## Planning outputs

- `working/plan/plan.md`: high-level execution plan and task index
- `working/plan/task-NNN/task.md`: self-contained executable task document
- `working/plan-review-results.md`: plan review issues and resolution status

## Per-task execution outputs

- `working/plan/task-NNN/changes.md`: concise summary of code changes
- `working/plan/task-NNN/test-results.md`: expected vs actual validation record
- `working/plan/task-NNN/implement-review-results.md`: spec review and code review issues

## Global issue logs

- `working/spec-issues.md`: unresolved ambiguity or contradiction in spec
- `working/plan-issues.md`: planning defects or assumptions
- `working/env-issues.md`: environment or toolchain blockers

## Final outputs

- `working/commit-message.md`: suggested commit message
- `working/task-summary.md`: final summary including unresolved issues and assumptions

## Status conventions

Issue statuses:

- `Pending`
- `Resolved`
- `Don't Fix`

Workflow status values in `state.md`:

- `init`
- `plan_intent`
- `plan_materialize`
- `plan_review`
- `execute_task`
- `spec_review`
- `code_review`
- `task_fix_loop`
- `next_task`
- `finalize`
- `completed`
