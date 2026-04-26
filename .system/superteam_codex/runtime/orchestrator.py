#!/usr/bin/env python3
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
import argparse
import json
import re
import shutil
from typing import Iterable

STATUS_SEQUENCE = {
    "init": "plan_intent",
    "plan_intent": "plan_materialize",
    "plan_materialize": "plan_review",
    "plan_review": "execute_task",
    "execute_task": "spec_review",
    "spec_review": "code_review",
    "code_review": "task_fix_loop",
    "task_fix_loop": "next_task",
    "next_task": "finalize",
    "finalize": "completed",
    "completed": "completed",
}

TASK_RE = re.compile(r"task-(\d{3})")
STATE_RE = re.compile(r"- `(?P<key>[^`]+)`: (?P<value>.*)")
PENDING_RE = re.compile(r"- Status: Pending")


@dataclass
class Context:
    repo_root: Path
    skill_root: Path
    working_dir: Path
    templates_dir: Path

    @property
    def state_file(self) -> Path:
        return self.working_dir / "state.md"

    @property
    def spec_file(self) -> Path:
        return self.working_dir / "spec.md"

    @property
    def plan_dir(self) -> Path:
        return self.working_dir / "plan"

    @property
    def plan_file(self) -> Path:
        return self.plan_dir / "plan.md"

    @property
    def plan_review_file(self) -> Path:
        return self.working_dir / "plan-review-results.md"

    @property
    def task_summary_file(self) -> Path:
        return self.working_dir / "task-summary.md"

    @property
    def commit_message_file(self) -> Path:
        return self.working_dir / "commit-message.md"


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def ensure_file(src: Path, dst: Path) -> None:
    if not dst.exists():
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)


def load_state(path: Path) -> dict[str, str]:
    state: dict[str, str] = {}
    if not path.exists():
        return state
    for line in path.read_text().splitlines():
        match = STATE_RE.match(line.strip())
        if match:
            state[match.group("key")] = match.group("value")
    return state


def write_state(path: Path, *, status: str, current_task: str, last_result: str) -> None:
    path.write_text(
        "\n".join(
            [
                "# Workflow State",
                "",
                f"- `status`: {status}",
                f"- `current_task`: {current_task}",
                f"- `last_result`: {last_result}",
                f"- `updated_at`: {utc_now()}",
                "",
            ]
        )
    )


def parse_config(path: Path) -> dict[str, str]:
    config: dict[str, str] = {}
    if not path.exists():
        return config
    for line in path.read_text().splitlines():
        match = STATE_RE.match(line.strip())
        if match:
            config[match.group("key")] = match.group("value")
    return config


def init_working_tree(ctx: Context) -> None:
    ctx.working_dir.mkdir(parents=True, exist_ok=True)
    ctx.plan_dir.mkdir(parents=True, exist_ok=True)
    base_files = [
        "run-config.md",
        "state.md",
        "plan-review-results.md",
        "spec-issues.md",
        "plan-issues.md",
        "env-issues.md",
        "task-summary.md",
        "commit-message.md",
    ]
    for name in base_files:
        ensure_file(ctx.templates_dir / name, ctx.working_dir / name)
    if ctx.state_file.exists():
        state = ctx.state_file.read_text()
        if "YYYY-MM-DDTHH:MM:SSZ" in state:
            ctx.state_file.write_text(state.replace("YYYY-MM-DDTHH:MM:SSZ", utc_now()))


def summarize_spec(spec_text: str) -> str:
    stripped = [line.strip() for line in spec_text.splitlines() if line.strip()]
    if not stripped:
        return "No usable spec content found."
    return " ".join(stripped[:5])[:500]


def infer_tasks(spec_text: str) -> list[dict[str, str]]:
    lines = [line.strip("- *\t") for line in spec_text.splitlines() if line.strip()]
    bullets = [line for line in lines if len(line.split()) > 2][:6]
    tasks: list[dict[str, str]] = []
    if bullets:
        for idx, bullet in enumerate(bullets, start=1):
            title = bullet[:72].rstrip(".。")
            tasks.append(
                {
                    "id": f"{idx:03d}",
                    "title": title or f"Task {idx}",
                    "goal": bullet,
                }
            )
    else:
        tasks = [
            {"id": "001", "title": "Analyze spec and repository", "goal": "Translate the spec into executable repo changes."},
            {"id": "002", "title": "Implement requested behavior", "goal": "Apply the smallest set of changes that satisfy the spec."},
            {"id": "003", "title": "Verify and summarize", "goal": "Verify the implementation and write workflow outputs."},
        ]
    return tasks


def materialize_plan(ctx: Context, tasks: list[dict[str, str]], spec_summary: str) -> None:
    ctx.plan_dir.mkdir(parents=True, exist_ok=True)
    task_lines = [
        "# Plan",
        "",
        "## Summary",
        "",
        spec_summary,
        "",
        "## Task Index",
        "",
        "| Task | Title | Goal | Status |",
        "|------|-------|------|--------|",
    ]
    for task in tasks:
        task_lines.append(f"| {task['id']} | {task['title']} | {task['goal']} | Pending |")
    task_lines.append("")
    ctx.plan_file.write_text("\n".join(task_lines))

    total = len(tasks)
    for position, task in enumerate(tasks, start=1):
        task_dir = ctx.plan_dir / f"task-{task['id']}"
        task_dir.mkdir(parents=True, exist_ok=True)
        task_file = task_dir / "task.md"
        if not task_file.exists():
            task_file.write_text(
                "\n".join(
                    [
                        f"# Task {task['id']}: {task['title']}",
                        "",
                        "## Objective",
                        "",
                        task["goal"],
                        "",
                        "## Position",
                        "",
                        f"Task {position} of {total}.",
                        "",
                        "## Prerequisites",
                        "",
                        "- Read `working/spec.md` and `working/plan/plan.md`.",
                        "- Complete all lower-numbered tasks first.",
                        "",
                        "## Files in Scope",
                        "",
                        "- Modify: determine from repository inspection before implementation",
                        "- Verify: project-specific verification commands selected during implementation",
                        "",
                        "## Implementation Steps",
                        "",
                        "1. Re-read the task objective and inspect the affected code or files.",
                        "2. Apply the smallest change set that satisfies the objective.",
                        "3. Update any related tests or verification artifacts needed for confidence.",
                        "",
                        "## Verification Commands",
                        "",
                        "- Select the narrowest relevant automated checks for the touched area.",
                        "- If no automated tests exist, record manual verification steps in `test-results.md`.",
                        "",
                        "## Acceptance Criteria",
                        "",
                        f"- The repository state satisfies: {task['goal']}",
                        "- Verification results are recorded in `changes.md` and `test-results.md`.",
                        "- Any unresolved blocker is documented in the appropriate issue file.",
                        "",
                        "## Notes",
                        "",
                        "- Keep changes scoped to this task whenever practical.",
                        "",
                    ]
                )
            )
        review_file = task_dir / "implement-review-results.md"
        ensure_file(ctx.templates_dir / "implement-review-results.md", review_file)
        changes_file = task_dir / "changes.md"
        ensure_file(ctx.templates_dir / "changes.md", changes_file)
        test_results_file = task_dir / "test-results.md"
        ensure_file(ctx.templates_dir / "test-results.md", test_results_file)


def list_task_dirs(plan_dir: Path) -> list[Path]:
    return sorted([p for p in plan_dir.iterdir() if p.is_dir() and TASK_RE.fullmatch(p.name)]) if plan_dir.exists() else []


def select_current_task(plan_dir: Path) -> str:
    for task_dir in list_task_dirs(plan_dir):
        review_file = task_dir / "implement-review-results.md"
        if review_file.exists() and PENDING_RE.search(review_file.read_text()):
            return task_dir.name
        changes_file = task_dir / "changes.md"
        if not changes_file.exists() or "execution placeholder recorded" not in changes_file.read_text():
            return task_dir.name
    return "none"


def pending_plan_issues(plan_review_file: Path) -> bool:
    return plan_review_file.exists() and PENDING_RE.search(plan_review_file.read_text()) is not None


def any_pending_task_issues(plan_dir: Path) -> bool:
    for task_dir in list_task_dirs(plan_dir):
        review_file = task_dir / "implement-review-results.md"
        if review_file.exists() and PENDING_RE.search(review_file.read_text()):
            return True
    return False


def count_tasks(plan_dir: Path) -> int:
    return len(list_task_dirs(plan_dir))


def completed_task_count(plan_dir: Path) -> int:
    completed = 0
    for task_dir in list_task_dirs(plan_dir):
        changes_file = task_dir / "changes.md"
        if changes_file.exists() and "[Brief summary]" not in changes_file.read_text():
            completed += 1
    return completed


def finalize_outputs(ctx: Context) -> None:
    task_total = count_tasks(ctx.plan_dir)
    completed = completed_task_count(ctx.plan_dir)
    summary = "\n".join(
        [
            "# Task Summary",
            "",
            "## Outcome",
            "",
            f"Workflow reached finalize/completed with {completed} of {task_total} tasks showing non-template change summaries.",
            "",
            "## Completed Tasks",
            "",
        ]
    )
    lines = [summary]
    for task_dir in list_task_dirs(ctx.plan_dir):
        changes = (task_dir / "changes.md").read_text() if (task_dir / "changes.md").exists() else ""
        first_summary = next((line.strip() for line in changes.splitlines() if line.strip() and not line.startswith("#") and not line.startswith("##") and not line.startswith("- [")), "No summary recorded.")
        lines.append(f"- {task_dir.name}: {first_summary}")
    lines.extend([
        "",
        "## Open Issues / Assumptions",
        "",
        "- Review `working/spec-issues.md`, `working/plan-issues.md`, and `working/env-issues.md` for unresolved items.",
        "",
    ])
    ctx.task_summary_file.write_text("\n".join(lines))
    ctx.commit_message_file.write_text("chore: update superteam_codex workflow artifacts\n")


def next_status(current: str, ctx: Context) -> str:
    if current == "init":
        return "plan_intent"
    if current == "plan_intent":
        return "plan_materialize"
    if current == "plan_materialize":
        return "plan_review"
    if current == "plan_review":
        return "plan_materialize" if pending_plan_issues(ctx.plan_review_file) else "execute_task"
    if current == "execute_task":
        return "spec_review"
    if current == "spec_review":
        config = parse_config(ctx.working_dir / "run-config.md")
        enable = config.get("enable_code_review", "true").strip().lower()
        return "code_review" if enable == "true" else "task_fix_loop"
    if current == "code_review":
        return "task_fix_loop"
    if current == "task_fix_loop":
        return "execute_task" if any_pending_task_issues(ctx.plan_dir) else "next_task"
    if current == "next_task":
        return "finalize" if select_current_task(ctx.plan_dir) == "none" else "execute_task"
    if current == "finalize":
        return "completed"
    return STATUS_SEQUENCE.get(current, "completed")


def run_step(ctx: Context) -> dict[str, str]:
    init_working_tree(ctx)
    if not ctx.spec_file.exists():
        raise FileNotFoundError("Missing required input: working/spec.md")

    state = load_state(ctx.state_file)
    current_status = state.get("status", "init")
    current_task = state.get("current_task", "none")

    if current_status == "plan_intent":
        spec_summary = summarize_spec(ctx.spec_file.read_text())
        write_state(ctx.state_file, status="plan_materialize", current_task="none", last_result=f"spec_summary={json.dumps(spec_summary)}")
        return {"status": "plan_materialize", "current_task": "none", "last_result": spec_summary}

    if current_status in {"plan_materialize", "plan_review", "execute_task", "spec_review", "code_review", "task_fix_loop", "next_task", "finalize", "completed"} and not ctx.plan_file.exists():
        current_status = "plan_materialize"

    if current_status == "init":
        new_status = next_status("init", ctx)
        write_state(ctx.state_file, status=new_status, current_task="none", last_result="initialized working tree")
        return {"status": new_status, "current_task": "none", "last_result": "initialized working tree"}

    if current_status == "plan_materialize":
        spec_text = ctx.spec_file.read_text()
        spec_summary = summarize_spec(spec_text)
        tasks = infer_tasks(spec_text)
        materialize_plan(ctx, tasks, spec_summary)
        write_state(ctx.state_file, status="plan_review", current_task="none", last_result=f"materialized {len(tasks)} tasks")
        return {"status": "plan_review", "current_task": "none", "last_result": f"materialized {len(tasks)} tasks"}

    if current_status == "plan_review":
        result = "plan ready" if not pending_plan_issues(ctx.plan_review_file) else "plan has pending issues"
        new_status = next_status("plan_review", ctx)
        write_state(ctx.state_file, status=new_status, current_task="none", last_result=result)
        return {"status": new_status, "current_task": "none", "last_result": result}

    if current_status == "execute_task":
        task = select_current_task(ctx.plan_dir)
        if task == "none":
            write_state(ctx.state_file, status="finalize", current_task="none", last_result="no remaining tasks")
            return {"status": "finalize", "current_task": "none", "last_result": "no remaining tasks"}
        task_dir = ctx.plan_dir / task
        (task_dir / "changes.md").write_text(
            "\n".join(
                [
                    f"# Changes: {task}",
                    "",
                    "## Files",
                    "",
                    "- [mod] no repository files changed by runtime placeholder",
                    "",
                    "## Summary",
                    "",
                    "execution placeholder recorded by orchestrator",
                    "",
                ]
            )
        )
        (task_dir / "test-results.md").write_text(
            "\n".join(
                [
                    f"# Test Results: {task}",
                    "",
                    "## Status",
                    "",
                    "EXPECTED",
                    "",
                    "## Test Results",
                    "",
                    "| Test | Result | Expected | Blocked | Details |",
                    "|------|--------|----------|---------|---------|",
                    "| runtime-placeholder | PASS | PASS | no | placeholder execution only |",
                    "",
                    "## Unfixed Blocked Tests",
                    "",
                    "None.",
                    "",
                    "## Summary",
                    "",
                    "- EXPECTED (Result=Expected, Blocked=no): 1",
                    "- UNEXPECTED (Result≠Expected, Blocked=no): 0",
                    "- Blocked (Blocked=yes): 0",
                    "",
                ]
            )
        )
        write_state(ctx.state_file, status="spec_review", current_task=task, last_result=f"selected {task}")
        return {"status": "spec_review", "current_task": task, "last_result": f"selected {task}"}

    if current_status == "spec_review":
        new_status = next_status("spec_review", ctx)
        write_state(ctx.state_file, status=new_status, current_task=current_task, last_result=f"spec review placeholder for {current_task}")
        return {"status": new_status, "current_task": current_task, "last_result": f"spec review placeholder for {current_task}"}

    if current_status == "code_review":
        write_state(ctx.state_file, status="task_fix_loop", current_task=current_task, last_result=f"code review placeholder for {current_task}")
        return {"status": "task_fix_loop", "current_task": current_task, "last_result": f"code review placeholder for {current_task}"}

    if current_status == "task_fix_loop":
        new_status = next_status("task_fix_loop", ctx)
        next_task_name = select_current_task(ctx.plan_dir) if new_status == "execute_task" else "none"
        write_state(ctx.state_file, status=new_status, current_task=next_task_name, last_result="evaluated task review loop")
        return {"status": new_status, "current_task": next_task_name, "last_result": "evaluated task review loop"}

    if current_status == "next_task":
        new_status = next_status("next_task", ctx)
        next_task_name = select_current_task(ctx.plan_dir) if new_status == "execute_task" else "none"
        write_state(ctx.state_file, status=new_status, current_task=next_task_name, last_result="advanced workflow")
        return {"status": new_status, "current_task": next_task_name, "last_result": "advanced workflow"}

    if current_status == "finalize":
        finalize_outputs(ctx)
        write_state(ctx.state_file, status="completed", current_task="none", last_result="finalized workflow outputs")
        return {"status": "completed", "current_task": "none", "last_result": "finalized workflow outputs"}

    write_state(ctx.state_file, status="completed", current_task="none", last_result="no-op")
    return {"status": "completed", "current_task": "none", "last_result": "no-op"}


def build_context(repo_root: Path) -> Context:
    skill_root = repo_root / ".system" / "superteam_codex"
    return Context(
        repo_root=repo_root,
        skill_root=skill_root,
        working_dir=repo_root / "working",
        templates_dir=skill_root / "templates",
    )


def run_until_stop(ctx: Context, max_steps: int) -> list[dict[str, str]]:
    transitions: list[dict[str, str]] = []
    for _ in range(max_steps):
        state_before = load_state(ctx.state_file).get("status", "init") if ctx.state_file.exists() else "init"
        result = run_step(ctx)
        transitions.append(result)
        if result["status"] == "completed" or result["status"] == state_before:
            break
    return transitions


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Minimal orchestrator for the superteam_codex workflow")
    parser.add_argument("command", choices=["init", "step", "run", "status"], help="workflow command")
    parser.add_argument("--repo-root", default=".", help="repository root containing .system/superteam_codex and working/")
    parser.add_argument("--max-steps", type=int, default=20, help="maximum steps for the run command")
    args = parser.parse_args(list(argv) if argv is not None else None)

    repo_root = Path(args.repo_root).resolve()
    ctx = build_context(repo_root)

    if args.command == "init":
        init_working_tree(ctx)
        print(json.dumps({"status": "ok", "working_dir": str(ctx.working_dir)}, ensure_ascii=False))
        return 0
    if args.command == "status":
        print(json.dumps(load_state(ctx.state_file), ensure_ascii=False))
        return 0
    if args.command == "step":
        print(json.dumps(run_step(ctx), ensure_ascii=False))
        return 0
    if args.command == "run":
        print(json.dumps(run_until_stop(ctx, args.max_steps), ensure_ascii=False))
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
