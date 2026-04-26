# superteam_codex

Use this skill when you want a Codex-native, file-driven, mostly hands-off development workflow inspired by Superteam but simplified for Codex.

## Purpose

`superteam_codex` provides a single entrypoint for a long-running workflow that reads a spec from `working/spec.md`, creates a plan, materializes executable tasks, executes them serially, reviews each task for spec compliance and code quality, and writes persistent artifacts back to `working/` so the run can be resumed.

This skill is intentionally:

- Codex-native
- file-driven
- low-context
- serial and convergent
- independent from `superpowers` skills

## When to use

Use this skill when:

- the user wants a man-out-of-the-loop workflow
- the repo has or should have a `working/spec.md`
- long-lived progress should be persisted in files rather than chat history
- the workflow should prefer deterministic state transitions over free-form agent behavior

Do not use this skill when the user only wants a one-off code change with no persisted workflow.

## Core operating rules

1. Prefer files over chat memory.
2. Keep the orchestrator mechanical: inspect state, choose next step, write artifacts.
3. Keep execution serial: one task at a time until review issues converge.
4. Reviewers do not modify code; they only record issues.
5. Implementers fix all `Pending` issues before moving on unless truly blocked.
6. Record unresolved ambiguity or environment problems in dedicated issue files instead of stopping the whole run.
7. Do not depend on any `superpowers:*` skill.

## Required inputs

- `working/spec.md`

Optional:

- `working/run-config.md`

If `working/run-config.md` is missing, initialize it from `templates/run-config.md`.
If `working/state.md` is missing, initialize it from `templates/state.md`.
If the `working/plan/` tree is missing, create it when planning starts.

## Workflow state machine

### State: INIT

- Ensure `working/` exists.
- Ensure `working/spec.md` exists; if missing, stop and ask for it.
- Initialize missing default files from templates:
  - `working/run-config.md`
  - `working/state.md`
  - issue files
- Read `working/state.md` and continue from the recorded state if possible.

### State: PLAN_INTENT

- Read `working/spec.md`.
- Explore the repo first to reduce ambiguity.
- Use Codex planning behavior to refine requirements only as much as needed.
- Produce a decision-complete implementation plan appropriate for materialization into task files.

### State: PLAN_MATERIALIZE

- Write `working/plan/plan.md`.
- Split work into serial `working/plan/task-NNN/task.md` files.
- Each task must be executable without requiring the implementer to re-read the original spec.
- Each task must contain:
  - objective
  - prerequisites
  - files in scope
  - implementation steps
  - verification commands
  - acceptance criteria

### State: PLAN_REVIEW

- Review the plan against `working/spec.md` using `references/plan-reviewer.md`.
- Record plan problems in `working/plan-review-results.md`.
- If any issue remains `Pending`, return to `PLAN_MATERIALIZE` and fix the plan.
- Continue only when the plan is implementation-ready.

### State: EXECUTE_TASK

- Select the lowest-numbered incomplete task.
- Read its `task.md`.
- Implement it with minimal necessary context from files.
- Write:
  - `working/plan/task-NNN/changes.md`
  - `working/plan/task-NNN/test-results.md`

### State: SPEC_REVIEW

- Review the implemented task against its `task.md` and `working/spec.md`.
- Write or update `working/plan/task-NNN/implement-review-results.md` under `Spec Review Issues`.

### State: CODE_REVIEW

- Review code quality, maintainability, testing realism, and production readiness for the task.
- Write or update `working/plan/task-NNN/implement-review-results.md` under `Code Review Issues`.

### State: TASK_FIX_LOOP

- If any `Pending` issue exists in `implement-review-results.md`, return to `EXECUTE_TASK` for the same task.
- Repeat until there are no `Pending` issues or a genuine blocked condition has been documented as `Don't Fix`.

### State: NEXT_TASK

- If more tasks remain, move to the next task and repeat execution and reviews.
- Otherwise continue to `FINALIZE`.

### State: FINALIZE

- Write `working/commit-message.md`.
- Write `working/task-summary.md`.
- Update `working/state.md` to `completed`.

## Model configuration protocol

Read optional per-phase model preferences from `working/run-config.md`:

- `plan_model`
- `implement_model`
- `review_model`
- `enable_code_review`
- `max_task_review_rounds`

Treat these as workflow configuration. If the runtime cannot truly switch models, preserve and honor the intent operationally as much as possible while continuing with the current session model.

## Issue handling

Use dedicated files so the workflow can proceed without human intervention where possible:

- `working/spec-issues.md`
- `working/plan-issues.md`
- `working/env-issues.md`

Rules:

- Try to solve the problem first.
- If unresolved, record the issue and the assumption or blocker.
- Continue with the safest reasonable assumption unless blocked.

## Files to load

Load these references as needed:

- `references/planner.md`
- `references/plan-reviewer.md`
- `references/implementer.md`
- `references/spec-reviewer.md`
- `references/code-reviewer.md`
- `references/file-protocol.md`

Use these templates when initializing `working/`:

- `templates/run-config.md`
- `templates/state.md`
- `templates/plan.md`
- `templates/task.md`
- `templates/plan-review-results.md`
- `templates/implement-review-results.md`
- `templates/changes.md`
- `templates/test-results.md`
- `templates/spec-issues.md`
- `templates/plan-issues.md`
- `templates/env-issues.md`
- `templates/task-summary.md`
- `templates/commit-message.md`

## Implementation bias

Prefer the minimum system that is robust enough to resume, review, and converge. Avoid recreating Claude plugin mechanics. The value is the persisted workflow protocol, not platform-specific packaging.
