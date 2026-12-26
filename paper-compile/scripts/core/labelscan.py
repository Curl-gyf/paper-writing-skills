"""Read label/reference connections from TeX and optional resolved values from aux."""

from __future__ import annotations

import os
import re
from typing import NamedTuple

from core import macromap, texscan

_INPUT_RE = re.compile(r"\\(?:input|include)\s*\{([^{}]+)\}")
_LABEL_RE = re.compile(r"\\label(?![A-Za-z])\s*\{([^{}]*)\}")
_REFERENCE_RE = re.compile(
    r"\\(ref|eqref|pageref|autoref|cref|Cref)(?![A-Za-z])\s*\{([^{}]*)\}"
)
_AUX_COMMAND_RE = re.compile(r"\\(newlabel|@input)\s*\{")
_DEFINITION_RE = re.compile(r"\s*\\(?:newcommand|renewcommand|def)\b")


class Label(NamedTuple):
    key: str
    file: str
    line: int
    evidence: str


class Reference(NamedTuple):
    command: str
    key: str
    file: str
    line: int
    evidence: str


class Resolved(NamedTuple):
    number: str
    page: str
    aux_file: str


class Inventory(NamedTuple):
    labels: list[Label]
    references: list[Reference]
    sources: list[str]
    unresolved_inputs: list[str]
    skipped: list[str]


class AuxInventory(NamedTuple):
    values: dict[str, Resolved]
    files: list[str]
    status: str
    notes: list[str]


def _inside(root: str, path: str) -> bool:
    try:
        return os.path.normcase(os.path.commonpath((root, path))) == os.path.normcase(root)
    except ValueError:
        return False


def _evidence(line: str) -> str:
    trimmed = line.strip()
    return trimmed[:160] + ("…" if len(trimmed) > 160 else "")


def _scan_text(path: str, content: str) -> tuple[list[Label], list[Reference], list[str]]:
    labels = []
    references = []
    skipped = []
    for line_number, line in enumerate(content.splitlines(), 1):
        if _DEFINITION_RE.match(line):
            continue
        evidence = _evidence(line)
        for match in _LABEL_RE.finditer(line):
            key = match.group(1).strip()
            if key:
                labels.append(Label(key, path, line_number, evidence))
            else:
                skipped.append(f"{path}:{line_number}: empty label key")
        for match in _REFERENCE_RE.finditer(line):
            command = match.group(1)
            for part in match.group(2).split(","):
                key = part.strip()
                if key:
                    references.append(Reference(command, key, path, line_number, evidence))
                else:
                    skipped.append(f"{path}:{line_number}: empty {command} target")
    return labels, references, skipped


def collect_sources(root: str, swallow: frozenset[str]) -> Inventory:
    """Scan the active entry body and direct input/include files once each."""
    body = texscan.document_body(os.path.join(root, "paper.tex"))
    if not body:
        raise ValueError("paper.tex has no complete document body")
    body = macromap.blank_swallowed(body, swallow)
    labels, references, skipped = _scan_text("paper.tex", body)
    sources = ["paper.tex"]
    unresolved = []
    seen = set(sources)
    root_abs = os.path.realpath(root)
    for line_number, line in enumerate(body.splitlines(), 1):
        for match in _INPUT_RE.finditer(line):
            target = match.group(1).strip()
            if not target.endswith(".tex"):
                target += ".tex"
            full = os.path.realpath(os.path.join(root_abs, target))
            if not _inside(root_abs, full) or not os.path.isfile(full):
                unresolved.append(f"paper.tex:{line_number}: {match.group(1)}")
                continue
            relative = os.path.relpath(full, root_abs).replace(os.sep, "/")
            if relative in seen:
                continue
            seen.add(relative)
            sources.append(relative)
            content = macromap.read_content(full, swallow)
            found_labels, found_references, found_skipped = _scan_text(relative, content)
            labels.extend(found_labels)
            references.extend(found_references)
            skipped.extend(found_skipped)
    return Inventory(labels, references, sources, unresolved, skipped)


def collect_aux(root: str, sources: list[str]) -> AuxInventory:
    """Read paper.aux and included aux files in command order, last label wins."""
    root_abs = os.path.realpath(root)
    entry = os.path.join(root_abs, "paper.aux")
    if not os.path.isfile(entry):
        return AuxInventory({}, [], "missing", ["paper.aux is absent; numbers and pages are unavailable."])

    values: dict[str, Resolved] = {}
    files = []
    notes = []
    visited = set()

    def read_aux(path: str) -> None:
        full = os.path.realpath(path)
        if not _inside(root_abs, full):
            notes.append(f"aux input outside paper root was skipped: {path}")
            return
        if full in visited:
            return
        if len(visited) >= 128:
            notes.append("aux input limit reached (128 files)")
            return
        visited.add(full)
        relative = os.path.relpath(full, root_abs).replace(os.sep, "/")
        if not os.path.isfile(full):
            notes.append(f"aux input missing: {relative}")
            return
        if os.path.getsize(full) > 4 * 1024 * 1024:
            notes.append(f"aux input exceeds 4 MiB and was skipped: {relative}")
            return
        try:
            with open(full, encoding="utf-8", errors="replace") as handle:
                content = "\n".join(
                    texscan.strip_comment(line) for line in handle
                )
        except OSError as exc:
            notes.append(f"cannot read aux input {relative}: {exc}")
            return
        files.append(relative)
        for match in _AUX_COMMAND_RE.finditer(content):
            first, _tail = macromap.take_braced(content[match.end() - 1:])
            if first is None:
                notes.append(f"incomplete {match.group(1)} in {relative}")
                continue
            if match.group(1) == "@input":
                child = os.path.join(os.path.dirname(full), first.strip())
                read_aux(child)
                continue
            rest = _tail.lstrip()
            if not rest.startswith("{"):
                notes.append(f"newlabel has no value for {first} in {relative}")
                continue
            payload, _after_payload = macromap.take_braced(rest)
            if payload is None or not payload.startswith("{"):
                notes.append(f"newlabel value is incomplete for {first} in {relative}")
                continue
            number, remainder = macromap.take_braced(payload)
            remainder = remainder.lstrip()
            if number is None or not remainder.startswith("{"):
                notes.append(f"newlabel number/page missing for {first} in {relative}")
                continue
            page, _remainder = macromap.take_braced(remainder)
            if page is None:
                notes.append(f"newlabel page missing for {first} in {relative}")
                continue
            values[first] = Resolved(number, page, relative)

    read_aux(entry)
    if not files:
        return AuxInventory(values, files, "unavailable", notes)
    newest_source = max(os.path.getmtime(os.path.join(root_abs, source)) for source in sources)
    oldest_aux = min(os.path.getmtime(os.path.join(root_abs, path)) for path in files)
    status = "stale" if oldest_aux < newest_source else "current"
    if status == "stale":
        notes.append("An aux file is older than a scanned TeX source; refresh the LaTeX build.")
    if any(not note.startswith("An aux file is older") for note in notes):
        status = "partial" if status == "current" else status
    return AuxInventory(values, files, status, notes)
