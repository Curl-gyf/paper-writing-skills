#!/usr/bin/env python3
"""Check that active LaTeX input/include targets exist."""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

from core import macromap, texscan


INPUT_RE = re.compile(r"\\(input|include)\s*\{([^{}]*)\}")


def resolve_root() -> Path:
    configured = os.environ.get("PAPER_ROOT", "")
    root = Path(configured).expanduser() if configured else Path.cwd()
    root = root.resolve()
    if not (root / "paper.tex").is_file():
        raise ValueError(f"paper root does not contain paper.tex: {root}")
    return root


def tex_target(root: Path, name: str) -> Path:
    target = Path(name.strip())
    if not target.suffix:
        target = target.with_suffix(".tex")
    return (root / target).resolve()


def check(root: Path) -> tuple[list[dict[str, object]], int]:
    findings: list[dict[str, object]] = []
    visited: set[str] = set()

    def scan(relative: str) -> None:
        normalized = Path(relative).as_posix()
        if normalized in visited:
            return
        visited.add(normalized)

        path = root / Path(normalized)
        raw_lines = texscan.read_lines(str(path))
        for line_number, raw_line in enumerate(raw_lines, start=1):
            clean_line = texscan.strip_comment(raw_line)
            for match in INPUT_RE.finditer(clean_line):
                command, name = match.group(1), match.group(2).strip()
                if not name:
                    findings.append({
                        "rule_id": "INPUT-001",
                        "level": "FAIL",
                        "file": normalized,
                        "line": line_number,
                        "message": f"empty target in \\{command}",
                        "evidence": raw_line.strip(),
                    })
                    continue

                target = tex_target(root, name)
                if not target.is_file():
                    findings.append({
                        "rule_id": "INPUT-001",
                        "level": "FAIL",
                        "file": normalized,
                        "line": line_number,
                        "message": f"target of \\{command} not found: {name}",
                        "evidence": raw_line.strip(),
                    })
                    continue

                if target.suffix.lower() != ".tex":
                    continue
                try:
                    target_relative = target.relative_to(root).as_posix()
                except ValueError:
                    # External files can be valid TeX inputs but are outside
                    # this paper-root checker’s traversal scope.
                    continue

                _definitions, is_macro_source = macromap.scan_file(str(target))
                if not is_macro_source:
                    scan(target_relative)

    scan("paper.tex")
    return findings, len(visited)


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    try:
        root = resolve_root()
        findings, checked = check(root)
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
        "status": "FAIL" if findings else "PASS",
        "checked_files": checked,
        "finding_count": len(findings),
        "findings": findings,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
