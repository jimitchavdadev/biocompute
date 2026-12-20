"""Verify no source, test, or config file exceeds 200 lines."""
from __future__ import annotations

import sys
from pathlib import Path

EXTS = {".py", ".ts", ".tsx", ".vue", ".js", ".css", ".yml", ".yaml"}
SKIP_DIRS = {".venv", "node_modules", ".git", "dist", "__pycache__"}
MAX_LINES = 200


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    violations: list[tuple[str, int]] = []
    for path in sorted(root.rglob("*")):
        if not path.is_file() or any(part in SKIP_DIRS for part in path.parts):
            continue
        if path.suffix not in EXTS and path.name != "Dockerfile":
            continue
        count = len(path.read_text(encoding="utf-8", errors="replace").splitlines())
        if count > MAX_LINES:
            violations.append((str(path.relative_to(root)), count))
    if violations:
        for rel, c in violations:
            print(f"VIOLATION ({c} > {MAX_LINES}): {rel}")
        return 1
    print(f"OK: All source/test/config files are <= {MAX_LINES} lines.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
