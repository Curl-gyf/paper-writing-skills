#!/usr/bin/env python3
"""Check whether curated claim quotations still occur at their source lines.

This checks source anchors, not claim evidence or author approval.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from check_dependency_sources import resolve_root


ID_RE = re.compile(r"^## (CLM-[0-9]+)\s*$")
SOURCE_RE = re.compile(r"^(.+\.tex):([1-9][0-9]*)(?: \(.+\))?$")


def load_claims(ledger: Path) -> list[tuple[str, str, Path, int]]:
    if not ledger.is_file():
        raise ValueError(f"claims ledger not found: {ledger}")

    claims: list[tuple[str, str, Path, int]] = []
    seen: set[str] = set()
    current = ""
    verbatim = ""
    source = ""

    def finish() -> None:
        if not current:
            return
        if not verbatim or not source:
            raise ValueError(f"{ledger.name}: {current} needs verbatim and source")
        match = SOURCE_RE.fullmatch(source)
        if not match:
            raise ValueError(f"{ledger.name}: {current} has invalid source; expected relative .tex path:line")
        relative = Path(match.group(1))
        if relative.is_absolute() or relative.suffix.lower() != ".tex":
            raise ValueError(f"{ledger.name}: {current} source must be a relative .tex path")
        claims.append((current, verbatim, relative, int(match.group(2))))

    for raw in ledger.read_text(encoding="utf-8").splitlines():
        heading = ID_RE.fullmatch(raw)
        if heading:
            finish()
            current = heading.group(1)
            if current in seen:
                raise ValueError(f"{ledger.name}: duplicate ID {current}")
            seen.add(current)
            verbatim = ""
            source = ""
        elif current and raw.startswith("- verbatim:"):
            if verbatim:
                raise ValueError(f"{ledger.name}: {current} has duplicate verbatim")
            verbatim = raw.split(":", 1)[1].strip()
        elif current and raw.startswith("- source:"):
            if source:
                raise ValueError(f"{ledger.name}: {current} has duplicate source")
            source = raw.split(":", 1)[1].strip()
    finish()
    return claims


def check(root: Path, claims: list[tuple[str, str, Path, int]]) -> list[dict[str, object]]:
    findings: list[dict[str, object]] = []
    cache: dict[Path, list[str]] = {}
    for record_id, verbatim, relative, line_number in claims:
        target = (root / relative).resolve()
        try:
            target.relative_to(root)
        except ValueError as exc:
            raise ValueError(f"source escapes paper root: {relative}") from exc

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
                if verbatim not in actual:
                    reason = "claim wording not found at recorded line"
        if reason:
            findings.append({"rule_id": "CLM-SOURCE-001", "record_id": record_id,
                             "file": relative.as_posix(), "line": line_number,
                             "message": reason, "expected": verbatim, "actual": actual})
    return findings


def main() -> int:
    try:
        root = resolve_root()
        ledger = root / ".copilot" / "ledgers" / "claims.md"
        claims = load_claims(ledger)
        findings = check(root, claims)
    except (OSError, UnicodeError, ValueError) as exc:
        print(json.dumps({"status": "ERROR", "message": str(exc)}, ensure_ascii=False, indent=2))
        return 2

    report = {"status": "WARN" if findings else "PASS",
              "scope": "claim source anchors only", "evidence_checked": False,
              "record_count": len(claims), "checked_claims": len(claims),
              "finding_count": len(findings), "findings": findings}
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
