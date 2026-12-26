#!/usr/bin/env python3
"""Warn when a figure environment has no non-empty full caption."""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

from core import macromap, texscan


FIGURE_ENV_RE = re.compile(r"\\(begin|end)\s*\{(figure\*?)\}")
CAPTION_RE = re.compile(r"\\caption(?![a-zA-Z*])")


def resolve_root() -> Path:
    configured = os.environ.get("PAPER_ROOT", "")
    root = Path(configured).expanduser() if configured else Path.cwd()
    root = root.resolve()
    if not (root / "paper.tex").is_file():
        raise ValueError(f"paper root does not contain paper.tex: {root}")
    return root


def source_files(root: Path) -> list[str]:
    """Return paper.tex and directly assembled prose sources."""
    inventory = texscan.discover_tex(str(root))
    assembly = texscan.assembly_order(str(root), inventory)
    sources = ["paper.tex"]
    for relative, included in assembly:
        if not included:
            continue
        _definitions, is_macro_source = macromap.scan_file(str(root / relative))
        if not is_macro_source:
            sources.append(relative)
    return sources


def skip_space(text: str, index: int) -> int:
    while index < len(text) and text[index].isspace():
        index += 1
    return index


def read_group(text: str, index: int, opening: str, closing: str) -> tuple[str | None, int]:
    """Read one balanced {...} or [...] group starting at index."""
    if index >= len(text) or text[index] != opening:
        return None, index
    depth = 0
    cursor = index
    while cursor < len(text):
        char = text[cursor]
        if char == "\\":
            cursor += 2
            continue
        if char == opening:
            depth += 1
        elif char == closing:
            depth -= 1
            if depth == 0:
                return text[index + 1:cursor], cursor + 1
        cursor += 1
    return None, index


def has_nonempty_caption(block: str) -> bool:
    for match in CAPTION_RE.finditer(block):
        index = skip_space(block, match.end())
        if index < len(block) and block[index] == "[":
            _short_caption, index = read_group(block, index, "[", "]")
            if index == match.end():
                continue
            index = skip_space(block, index)
        full_caption, _end = read_group(block, index, "{", "}")
        if full_caption is not None and full_caption.strip():
            return True
    return False


def check(root: Path) -> tuple[list[dict[str, object]], int]:
    findings: list[dict[str, object]] = []
    sources = source_files(root)

    for relative in sources:
        raw_lines = texscan.read_lines(str(root / relative))
        clean = [texscan.strip_comment(line) for line in raw_lines]
        text = "\n".join(clean)
        offset_to_line: list[int] = []
        for number, line in enumerate(clean, start=1):
            offset_to_line.extend([number] * (len(line) + 1))

        active_figure: tuple[str, int, int] | None = None
        for match in FIGURE_ENV_RE.finditer(text):
            action, environment = match.group(1), match.group(2)
            if action == "begin":
                if active_figure is None:
                    line = offset_to_line[match.start()]
                    active_figure = (environment, match.start(), line)
            elif active_figure is not None and environment == active_figure[0]:
                _name, start, line = active_figure
                block = text[start:match.end()]
                if not has_nonempty_caption(block):
                    findings.append({
                        "rule_id": "FIG-002",
                        "level": "WARN",
                        "file": relative,
                        "line": line,
                        "message": f"missing caption for {environment}",
                        "evidence": raw_lines[line - 1].strip(),
                    })
                active_figure = None

    return findings, len(sources)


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

    print(json.dumps({
        "status": "WARN" if findings else "PASS",
        "checked_files": checked,
        "finding_count": len(findings),
        "findings": findings,
    }, ensure_ascii=False, indent=2))
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
