#!/usr/bin/env python3
"""Check LaTeX sources for configured TODO markers.

This is the first G1 mechanical check. It reports source locations as
JSON so later checks can share the same result format.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from core import todoscan


def resolve_root() -> Path:
    configured = os.environ.get("PAPER_ROOT", "")
    root = Path(configured).expanduser() if configured else Path.cwd()
    root = root.resolve()
    if not (root / "paper.tex").is_file():
        raise ValueError(f"paper root does not contain paper.tex: {root}")
    return root


def source_files(root: Path) -> list[str]:
    return todoscan.source_files(root)


def load_markers(config_path: Path) -> list[str]:
    return todoscan.load_markers(config_path)


def check(root: Path, markers: list[str]) -> list[dict[str, object]]:
    return [{
        "rule_id": "TODO-001",
        "level": "WARN",
        "file": hit.file,
        "line": hit.line,
        "message": f"unresolved marker: {hit.matched}",
        "evidence": hit.evidence,
    } for hit in todoscan.scan(root, markers)]


def main() -> int:
    # Git Bash may expose a GBK stdout on Windows while rendering UTF-8.
    # Emit JSON as UTF-8 so non-ASCII source evidence remains readable.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    try:
        root = resolve_root()
        config_path = root / ".copilot" / "config" / "g1.json"
        markers = load_markers(config_path)
        findings = check(root, markers)
    except Exception as error:
        print(json.dumps({
            "status": "ERROR",
            "checked_files": 0,
            "finding_count": 0,
            "findings": [],
            "error": str(error),
        }, ensure_ascii=False, indent=2))
        return 2

    result = {
        "status": "WARN" if findings else "PASS",
        "checked_files": len(source_files(root)),
        "finding_count": len(findings),
        "findings": findings,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
