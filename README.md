# superteam_codex

A Codex-native, file-driven, mostly hands-off development workflow inspired by [superteam](https://github.com/abadcafe/superteam), but simplified for Codex and intentionally independent from `superpowers` skills.

## Goals

- man-out-of-the-loop workflow
- file-system based state and artifacts
- serial task execution with review-driven convergence
- low-context orchestration
- configurable per-phase model preferences

## Current contents

This first version includes:

- the `superteam_codex` skill scaffold under `.system/superteam_codex/`
- workflow state machine documentation
- planner / reviewer / implementer role references
- reusable templates for `working/` artifacts
- a bootstrap script to initialize the `working/` tree

## Layout

```text
.system/superteam_codex/
  SKILL.md
  references/
  scripts/
  templates/
working/
```

## Bootstrap

```bash
python3 .system/superteam_codex/scripts/init_working_tree.py
```

## Notes

This repository currently provides the protocol, prompts, and scaffolding for the workflow. A fully automated orchestrator loop can be added in later iterations.


## Minimal orchestrator

A minimal local orchestrator is now included:

```bash
python3 .system/superteam_codex/runtime/orchestrator.py init
python3 .system/superteam_codex/runtime/orchestrator.py step
python3 .system/superteam_codex/runtime/orchestrator.py run
python3 .system/superteam_codex/runtime/orchestrator.py status
```

Behavior in the current version:

- initializes the `working/` tree
- requires `working/spec.md`
- summarizes the spec
- materializes `working/plan/plan.md` and `task-NNN/` directories
- advances workflow state in a resumable way
- finalizes summary artifacts

This is intentionally a minimal runtime. It does not yet perform real implementation or automated review loops by itself; it provides the persisted orchestration layer those future steps can plug into.
