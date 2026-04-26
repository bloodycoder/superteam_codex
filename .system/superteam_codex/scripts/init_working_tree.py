#!/usr/bin/env python3
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import shutil

TEMPLATE_FILES = [
    "run-config.md",
    "state.md",
    "plan-review-results.md",
    "spec-issues.md",
    "plan-issues.md",
    "env-issues.md",
    "task-summary.md",
    "commit-message.md",
]


def ensure_file(src: Path, dst: Path) -> None:
    if not dst.exists():
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)


def main() -> int:
    skill_dir = Path(__file__).resolve().parents[1]
    templates = skill_dir / "templates"
    repo_root = Path.cwd()
    working = repo_root / "working"
    working.mkdir(parents=True, exist_ok=True)
    (working / "plan").mkdir(parents=True, exist_ok=True)

    for name in TEMPLATE_FILES:
        ensure_file(templates / name, working / name)

    state_file = working / "state.md"
    if state_file.exists():
        content = state_file.read_text()
        content = content.replace("YYYY-MM-DDTHH:MM:SSZ", datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
        state_file.write_text(content)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
