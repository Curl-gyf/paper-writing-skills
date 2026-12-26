#!/usr/bin/env python3
"""Turn notation-view duplicate signals into structured G1 findings."""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path


DUPLICATE_RE = re.compile(
    r"^- `(?P<symbol>.+?)` hand-typed (?P<count>\d+)x; macro `(?P<macro>.+?)`"
    r" already declares it -- use the macro; first at `(?P<location>.+):(\d+)`$"
)


def resolve_root() -> Path:
    configured = os.environ.get("PAPER_ROOT", "")
    root = Path(configured).expanduser() if configured else Path.cwd()
    root = root.resolve()
    if not (root / "paper.tex").is_file():
        raise ValueError(f"paper root does not contain paper.tex: {root}")
    return root


def check(root: Path) -> tuple[list[dict[str, object]], int]:
    view = root / ".copilot" / "compiled" / "notation.md"
    if not view.is_file():
        raise FileNotFoundError(
            f"notation view not found: {view}; run compile.py notation first")
    lines = view.read_text(encoding="utf-8").splitlines()
    findings = []
    for line in lines:
        match = DUPLICATE_RE.match(line)
        if not match:
            continue
        location = match.group("location")
        line_number = int(match.group(5))
        source = root / location
        evidence = ""
        if source.is_file():
            source_lines = source.read_text(encoding="utf-8", errors="replace").splitlines()
            if 1 <= line_number <= len(source_lines):
                evidence = source_lines[line_number - 1].strip()
        findings.append({
            "rule_id": "SYMBOL-001",
            "level": "WARN",
            "file": location,
            "line": line_number,
            "message": (f"hand-typed {match.group('symbol')} duplicates macro "
                        f"{match.group('macro')} ({match.group('count')} uses); "
                        "use the macro consistently"),
            "evidence": evidence,
        })
    return findings, 1


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        root = resolve_root()
        findings, checked = check(root)
    except Exception as error:
        print(json.dumps({"status": "ERROR", "checked_files": 0,
                          "finding_count": 0, "findings": [],
                          "error": str(error)}, ensure_ascii=False, indent=2))
        return 2
    print(json.dumps({"status": "WARN" if findings else "PASS",
                      "checked_files": checked,
                      "finding_count": len(findings), "findings": findings},
                     ensure_ascii=False, indent=2))
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
