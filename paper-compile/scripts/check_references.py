#!/usr/bin/env python3
"""Check LaTeX labels for duplicates and unresolved references."""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

from core import macromap, texscan


LABEL_RE = re.compile(r"\\label\s*\{([^{}]+)\}")
REFERENCE_RE = re.compile(
    r"\\(ref|eqref|pageref|autoref|cref|Cref)\s*\{([^{}]+)\}")


def resolve_root() -> Path:
    configured = os.environ.get("PAPER_ROOT", "")
    root = Path(configured).expanduser() if configured else Path.cwd()
    root = root.resolve()
    if not (root / "paper.tex").is_file():
        raise ValueError(f"paper root does not contain paper.tex: {root}")
    return root


def source_files(root: Path) -> list[str]:
    """Find prose sources, including paper.tex, but skip macro libraries."""
    discovered = texscan.discover_tex(str(root))
    paths = ["paper.tex", *discovered]
    prose = []
    for relative in paths:
        if relative != "paper.tex":
            _definitions, is_macro_source = macromap.scan_file(
                str(root / Path(relative)))
            if is_macro_source:
                continue
        prose.append(relative)
    return sorted(prose)


def read_source(root: Path, relative: str) -> tuple[str, list[str]]:
    raw_lines = texscan.read_lines(str(root / Path(relative)))
    clean_lines = [texscan.strip_comment(line) for line in raw_lines]
    return "\n".join(clean_lines), raw_lines


def source_location(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def load_label_prefixes(config_path: Path) -> list[str]:
    if not config_path.is_file():
        raise FileNotFoundError(f"configuration file not found: {config_path}")
    with config_path.open(encoding="utf-8") as handle:
        config = json.load(handle)
    if not isinstance(config, dict):
        raise ValueError("configuration root must be a JSON object")
    prefixes = config.get("label_prefixes")
    if (not isinstance(prefixes, list) or not prefixes
            or any(not isinstance(item, str) or not item for item in prefixes)):
        raise ValueError("label_prefixes must be a non-empty list of strings")
    return prefixes


def check(root: Path, prefixes: list[str]) -> list[dict[str, object]]:
    labels: dict[str, list[tuple[str, int, str]]] = {}
    references: list[tuple[str, str, int, str, str]] = []

    for relative in source_files(root):
        text, raw_lines = read_source(root, relative)
        for match in LABEL_RE.finditer(text):
            name = match.group(1).strip()
            line = source_location(text, match.start())
            evidence = raw_lines[line - 1].strip()
            labels.setdefault(name, []).append((relative, line, evidence))
        for match in REFERENCE_RE.finditer(text):
            command, name = match.group(1), match.group(2).strip()
            line = source_location(text, match.start())
            evidence = raw_lines[line - 1].strip()
            references.append((name, relative, line, evidence, command))

    findings: list[dict[str, object]] = []
    for name, occurrences in labels.items():
        if len(occurrences) > 1:
            for relative, line, evidence in occurrences[1:]:
                findings.append({
                    "rule_id": "LABEL-001",
                    "level": "FAIL",
                    "file": relative,
                    "line": line,
                    "message": f"duplicate label: {name}",
                    "evidence": evidence,
                })

    defined = set(labels)
    referenced = {name for name, _relative, _line, _evidence, _command in references}
    for name, relative, line, evidence, command in references:
        if name not in defined:
            findings.append({
                "rule_id": "REF-001",
                "level": "FAIL",
                "file": relative,
                "line": line,
                "message": f"{command} references undefined label: {name}",
                "evidence": evidence,
            })

    for name, occurrences in labels.items():
        if not name.startswith(tuple(prefixes)):
            relative, line, evidence = occurrences[0]
            findings.append({
                "rule_id": "LABEL-002",
                "level": "WARN",
                "file": relative,
                "line": line,
                "message": f"label does not use a configured prefix: {name}",
                "evidence": evidence,
            })
        if name not in referenced:
            relative, line, evidence = occurrences[0]
            findings.append({
                "rule_id": "REF-002",
                "level": "WARN",
                "file": relative,
                "line": line,
                "message": f"label is never referenced: {name}",
                "evidence": evidence,
            })
    return findings


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    try:
        root = resolve_root()
        config_path = root / ".copilot" / "config" / "g1.json"
        prefixes = load_label_prefixes(config_path)
        findings = check(root, prefixes)
        checked = source_files(root)
    except Exception as error:
        print(json.dumps({
            "status": "ERROR",
            "checked_files": 0,
            "finding_count": 0,
            "findings": [],
            "error": str(error),
        }, ensure_ascii=False, indent=2))
        return 2

    status = (
        "FAIL" if any(item["level"] == "FAIL" for item in findings)
        else "WARN" if findings else "PASS"
    )
    result = {
        "status": status,
        "checked_files": len(checked),
        "finding_count": len(findings),
        "findings": findings,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
