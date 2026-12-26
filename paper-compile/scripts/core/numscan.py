"""Extract numeric literals from the assembled TeX source, without judgment."""

from __future__ import annotations

import os
import re
from typing import NamedTuple

from core import macromap, texscan

_INPUT_RE = re.compile(r"\\(?:input|include)\{([^{}]+)\}")
_HIDDEN_ARG_RE = re.compile(
    r"\\(?:label|ref|eqref|cite|citep|citet|citealp|citealt|"
    r"parencite|textcite|autocite|nocite|input|include|"
    r"includegraphics|url|vspace|hspace|vskip)"
    r"(?:\s*\[[^\]]*\])*\s*\{[^{}]*\}"
)
_STRUCTURAL_ARG_RE = re.compile(
    r"\\(?:multicolumn|multirow|cline)\s*\{[^{}]*\}|"
    r"\\cmidrule(?:\([^)]*\))?\s*\{[^{}]*\}|"
    r"\\rotatebox\s*(?:\[[^\]]*\]\s*)?\{[^{}]*\}"
)
_OPTIONS_RE = re.compile(r"\\[A-Za-z]+(?:\s*\[[^\]]*\])+")
_COMMAND_RE = re.compile(r"\\[A-Za-z]+")
_NUMBER_RE = re.compile(
    r"(?<![A-Za-z0-9_.])(?P<value>[+-]?(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+))"
    r"(?P<percent>\\%)?(?![A-Za-z0-9_.])"
)
_DEFINITION_RE = re.compile(
    r"\s*\\(?:newcommand|renewcommand|def|setlength|"
    r"newcolumntype|definecolor)\b"
)


class Occurrence(NamedTuple):
    raw: str
    value: str
    unit: str
    file: str
    line: int
    evidence: str


def _blank_match(match: re.Match[str]) -> str:
    return " " * len(match.group())


def _visible_line(line: str) -> str:
    """Blank common non-prose commands while preserving character offsets."""
    if _DEFINITION_RE.match(line):
        return " " * len(line)
    for pattern in (_HIDDEN_ARG_RE, _STRUCTURAL_ARG_RE,
                    _OPTIONS_RE, _COMMAND_RE):
        line = pattern.sub(_blank_match, line)
    return line


def _scan_text(path: str, content: str) -> list[Occurrence]:
    found = []
    for line_number, source_line in enumerate(content.splitlines(), 1):
        visible = _visible_line(source_line)
        for match in _NUMBER_RE.finditer(visible):
            start = max(0, match.start() - 75)
            end = min(len(source_line), match.end() + 75)
            evidence = ("…" if start else "") + source_line[start:end].strip()
            if end < len(source_line):
                evidence += "…"
            found.append(Occurrence(
                match.group(), match.group("value"),
                "%" if match.group("percent") else "", path,
                line_number, evidence,
            ))
    return found


def collect_numbers(
    root: str, swallow: frozenset[str]
) -> tuple[list[Occurrence], list[str], list[str]]:
    """Scan the entry body and its direct active inputs once per source file."""
    body = texscan.document_body(os.path.join(root, "paper.tex"))
    if not body:
        raise ValueError("paper.tex has no complete document body")
    body = macromap.blank_swallowed(body, swallow)
    occurrences = _scan_text("paper.tex", body)
    sources = ["paper.tex"]
    unresolved = []
    inclusion_lines: dict[str, int] = {}
    root_abs = os.path.abspath(root)

    for line_number, line in enumerate(body.splitlines(), 1):
        for match in _INPUT_RE.finditer(line):
            target = match.group(1).strip()
            if not target.endswith(".tex"):
                target += ".tex"
            full = os.path.abspath(os.path.join(root_abs, target))
            try:
                inside_root = os.path.commonpath((root_abs, full)) == root_abs
            except ValueError:
                inside_root = False
            if not inside_root or not os.path.isfile(full):
                unresolved.append(f"paper.tex:{line_number}: {match.group(1)}")
                continue
            relative = os.path.relpath(full, root_abs).replace(os.sep, "/")
            if relative in inclusion_lines:
                continue
            inclusion_lines[relative] = line_number
            sources.append(relative)
            content = macromap.read_content(full, swallow)
            occurrences.extend(_scan_text(relative, content))

    occurrences.sort(key=lambda item: (
        item.line if item.file == "paper.tex" else inclusion_lines[item.file],
        0 if item.file != "paper.tex" else 1,
        item.line if item.file != "paper.tex" else 0,
    ))
    return occurrences, sources, unresolved
