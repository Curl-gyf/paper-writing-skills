#!/usr/bin/env python3
"""Check source anchors in an author-maintained dependencies ledger.

This does not confirm relationships or compare numeric values.
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path


ID_RE = re.compile(r"^## (DEP-[0-9]+)\s*$")
MEMBER_RE = re.compile(r"^  - ([^|]+) \| ([^|]+) \| (.+)$")


def resolve_root() -> Path:
    configured = os.environ.get("PAPER_ROOT", "")
    root = (Path(configured).expanduser() if configured else Path.cwd()).resolve()
    if not (root / "paper.tex").is_file():
        raise ValueError(f"paper root does not contain paper.tex: {root}")
    return root


def load_members(ledger: Path) -> tuple[list[tuple[str, str, Path, int, str]], int]:
    if not ledger.is_file():
        raise ValueError(f"dependencies ledger not found: {ledger}")

    members: list[tuple[str, str, Path, int, str]] = []
    record_ids: set[str] = set()
    current_id = ""
    in_members = False
    member_count = 0
    for ledger_line, raw in enumerate(ledger.read_text(encoding="utf-8").splitlines(), 1):
        heading = ID_RE.fullmatch(raw)
        if heading:
            if current_id and member_count == 0:
                raise ValueError(f"{ledger.name}:{ledger_line}: {current_id} has no members")
            current_id = heading.group(1)
            if current_id in record_ids:
                raise ValueError(f"{ledger.name}:{ledger_line}: duplicate ID {current_id}")
            record_ids.add(current_id)
            in_members = False
            member_count = 0
            continue
        if raw == "- members:":
            if not current_id:
                raise ValueError(f"{ledger.name}:{ledger_line}: members outside a DEP record")
            in_members = True
            continue
        if not in_members:
            continue
        if not raw.startswith("  - "):
            in_members = False
            continue
        match = MEMBER_RE.fullmatch(raw)
        if not match:
            raise ValueError(f"{ledger.name}:{ledger_line}: invalid member format")
        role, location, excerpt = (part.strip() for part in match.groups())
        if not role or not excerpt or ":" not in location:
            raise ValueError(f"{ledger.name}:{ledger_line}: incomplete member")
        path_text, line_text = location.rsplit(":", 1)
        if not line_text.isdecimal() or int(line_text) < 1:
            raise ValueError(f"{ledger.name}:{ledger_line}: invalid source line")
        path = Path(path_text)
        if path.is_absolute() or path.suffix.lower() != ".tex":
            raise ValueError(f"{ledger.name}:{ledger_line}: source must be a relative .tex path")
        members.append((current_id, role, path, int(line_text), excerpt))
        member_count += 1
    if current_id and member_count == 0:
        raise ValueError(f"{ledger.name}: {current_id} has no members")
    return members, len(record_ids)


def check(root: Path, members: list[tuple[str, str, Path, int, str]]) -> list[dict[str, object]]:
    findings: list[dict[str, object]] = []
    cache: dict[Path, list[str]] = {}
    for record_id, role, relative, line_number, excerpt in members:
        target = (root / relative).resolve()
        try:
            target.relative_to(root)
        except ValueError as exc:
            raise ValueError(f"source escapes paper root: {relative}") from exc

        source = relative.as_posix()
        reason = ""
        actual = ""
        if not target.is_file():
            reason = "source file not found"
        else:
            if target not in cache:
                cache[target] = target.read_text(encoding="utf-8").splitlines()
            lines = cache[target]
            if line_number > len(lines):
                reason = "source line not found"
            else:
                actual = lines[line_number - 1].strip()
                if actual != excerpt:
                    reason = "source excerpt changed"
        if reason:
            findings.append({
                "rule_id": "DEP-SOURCE-001",
                "record_id": record_id,
                "role": role,
                "file": source,
                "line": line_number,
                "message": reason,
                "expected": excerpt,
                "actual": actual,
            })
    return findings


def main() -> int:
    try:
        root = resolve_root()
        ledger = root / ".copilot" / "ledgers" / "dependencies.md"
        members, record_count = load_members(ledger)
        findings = check(root, members)
    except (OSError, UnicodeError, ValueError) as exc:
        print(json.dumps({"status": "ERROR", "message": str(exc)}, ensure_ascii=False, indent=2))
        return 2

    report = {
        "status": "WARN" if findings else "PASS",
        "scope": "source anchors only",
        "relationship_checked": False,
        "record_count": record_count,
        "checked_members": len(members),
        "finding_count": len(findings),
        "findings": findings,
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
