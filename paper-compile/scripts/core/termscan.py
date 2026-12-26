"""Count explicitly declared terminology in assembled LaTeX prose."""

from __future__ import annotations

import json
import os
import re
from typing import NamedTuple

from core import macromap, texscan

_INPUT_RE = re.compile(r"\\(?:input|include)\{([^{}]+)\}")
_HEADING_RE = re.compile(r"\\(?:section|subsection)\*?(?:\[[^]]*\])?\s*\{")
_KW_RE = re.compile(r"\\kw\s*\{([^{}]+)\}")
_HIDDEN_RE = re.compile(
    r"\\(?:label|ref|eqref|cite|citep|citet|citealp|citealt|"
    r"parencite|textcite|autocite|nocite|input|include|"
    r"includegraphics|bibliography|bibliographystyle|url)"
    r"(?:\s*\[[^]]*\])*\s*\{[^{}]*\}"
)
_COMMAND_RE = re.compile(r"\\[A-Za-z]+")
_DEFINITION_RE = re.compile(r"\s*\\(?:newcommand|renewcommand|def)\b")


class Term(NamedTuple):
    name: str
    spellings: tuple[str, ...]
    commands: tuple[str, ...]


class Occurrence(NamedTuple):
    term: str
    written: str
    file: str
    line: int
    section: str
    evidence: str


def read_terms(root: str) -> tuple[list[Term], bool]:
    path = os.path.join(root, ".copilot", "config", "terminology.json")
    if not os.path.isfile(path):
        return [], False
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read terminology config: {exc}") from exc
    if not isinstance(data, dict) or not isinstance(data.get("terms"), list):
        raise ValueError("terminology config needs a 'terms' list")
    terms = []
    seen_names = set()
    seen_spellings = set()
    seen_commands = set()
    for item in data["terms"]:
        if not isinstance(item, dict):
            raise ValueError("each terminology entry must be an object")
        name = item.get("term")
        spellings = item.get("spellings", [])
        commands = item.get("commands", [])
        if not isinstance(name, str) or not name.strip():
            raise ValueError("each terminology entry needs a non-empty term")
        if not isinstance(spellings, list) or not all(
            isinstance(s, str) and s.strip() for s in spellings
        ):
            raise ValueError(f"invalid spellings for term: {name}")
        if not isinstance(commands, list) or not all(
            isinstance(s, str) and re.fullmatch(r"[A-Za-z]+", s)
            for s in commands
        ):
            raise ValueError(f"invalid commands for term: {name}")
        if not spellings and not commands:
            raise ValueError(f"term has no spellings or commands: {name}")
        if name.casefold() in seen_names:
            raise ValueError(f"duplicate term name: {name}")
        seen_names.add(name.casefold())
        for spelling in spellings:
            key = spelling.casefold()
            if key in seen_spellings:
                raise ValueError(f"spelling declared more than once: {spelling}")
            seen_spellings.add(key)
        for command in commands:
            if command in seen_commands:
                raise ValueError(f"command declared more than once: {command}")
            seen_commands.add(command)
        terms.append(Term(name, tuple(spellings), tuple(commands)))
    return terms, True


def _evidence(line: str, start: int, end: int) -> str:
    left, right = max(0, start - 75), min(len(line), end + 75)
    return ("…" if left else "") + line[left:right].strip() + ("…" if right < len(line) else "")


def _scan_text(
    path: str, content: str, terms: list[Term], start_section: str = ""
) -> tuple[list[Occurrence], dict[int, str]]:
    found = []
    sections = {}
    section = start_section
    aliases = {spelling.casefold(): term.name for term in terms
               for spelling in term.spellings}
    for line_number, line in enumerate(content.splitlines(), 1):
        heading = _HEADING_RE.search(line)
        if heading:
            title, _rest = macromap.take_braced(line[heading.end() - 1:])
            if title is not None:
                section = title.strip()
        sections[line_number] = section
        if _DEFINITION_RE.match(line):
            continue
        occupied = []
        for match in _KW_RE.finditer(line):
            name = match.group(1).strip()
            canonical = aliases.get(name.casefold(), name)
            found.append(Occurrence(canonical, match.group(), path, line_number,
                                    section, _evidence(line, *match.span())))
            occupied.append(match.span())
        masked = list(line)
        for start, end in occupied:
            masked[start:end] = " " * (end - start)
        for match in _HIDDEN_RE.finditer(line):
            masked[match.start():match.end()] = " " * len(match.group())
        visible = "".join(masked)
        for term in terms:
            for command in term.commands:
                pattern = re.compile(r"\\" + re.escape(command) + r"(?![A-Za-z])")
                for match in pattern.finditer(visible):
                    found.append(Occurrence(term.name, match.group(), path,
                                            line_number, section,
                                            _evidence(line, *match.span())))
        plain = _COMMAND_RE.sub(lambda m: " " * len(m.group()), visible)
        candidates = []
        for term in terms:
            for spelling in term.spellings:
                pattern = re.compile(r"(?<![A-Za-z0-9])" + re.escape(spelling)
                                     + r"(?![A-Za-z0-9])", re.IGNORECASE)
                candidates.extend((m.start(), m.end(), term.name, m.group())
                                  for m in pattern.finditer(plain))
        used = []
        for start, end, name, written in sorted(
            candidates, key=lambda item: (item[0], -(item[1] - item[0]))
        ):
            if any(start < other_end and end > other_start
                   for other_start, other_end in used):
                continue
            used.append((start, end))
            found.append(Occurrence(name, written, path, line_number,
                                    section, _evidence(line, start, end)))
    return found, sections


def collect_terms(
    root: str, swallow: frozenset[str]
) -> tuple[list[Occurrence], list[str], list[str], bool]:
    terms, configured = read_terms(root)
    body = texscan.document_body(os.path.join(root, "paper.tex"))
    if not body:
        raise ValueError("paper.tex has no complete document body")
    body = macromap.blank_swallowed(body, swallow)
    found, root_sections = _scan_text("paper.tex", body, terms)
    sources = ["paper.tex"]
    unresolved = []
    included = {}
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
            if relative in included:
                continue
            included[relative] = line_number
            sources.append(relative)
            content = macromap.read_content(full, swallow)
            child, _sections = _scan_text(relative, content, terms,
                                          root_sections[line_number])
            found.extend(child)
    found.sort(key=lambda item: (
        item.line if item.file == "paper.tex" else included[item.file],
        0 if item.file != "paper.tex" else 1,
        item.line if item.file != "paper.tex" else 0,
    ))
    return found, sources, unresolved, configured
