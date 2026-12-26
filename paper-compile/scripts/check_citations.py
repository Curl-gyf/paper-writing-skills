#!/usr/bin/env python3
"""Check that citation keys resolve to a BibTeX or bibitem entry."""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

from core import macromap, texscan


BIBLIOGRAPHY_RE = re.compile(r"\\bibliography\s*\{([^{}]+)\}")
ADD_BIB_RESOURCE_RE = re.compile(
    r"\\addbibresource(?:\s*\[[^\]]*\])?\s*\{([^{}]+)\}")
BIB_ENTRY_RE = re.compile(
    r"@([a-zA-Z]+)\s*[\{(]\s*([^,\s{}]+)\s*,")
BIBITEM_RE = re.compile(r"\\bibitem(?:\s*\[[^\]]*\])?\s*\{([^{}]+)\}")
COMMAND_RE_TEMPLATE = r"\\({commands})(?![a-zA-Z])"


def resolve_root() -> Path:
    configured = os.environ.get("PAPER_ROOT", "")
    root = Path(configured).expanduser() if configured else Path.cwd()
    root = root.resolve()
    if not (root / "paper.tex").is_file():
        raise ValueError(f"paper root does not contain paper.tex: {root}")
    return root


def load_commands(config_path: Path) -> list[str]:
    if not config_path.is_file():
        raise FileNotFoundError(f"configuration file not found: {config_path}")
    with config_path.open(encoding="utf-8") as handle:
        config = json.load(handle)
    if not isinstance(config, dict):
        raise ValueError("configuration root must be a JSON object")
    commands = config.get("citation_commands")
    if (not isinstance(commands, list)
            or not commands
            or any(not isinstance(item, str) or not item for item in commands)):
        raise ValueError("citation_commands must be a non-empty list of strings")
    return commands


def active_sources(root: Path) -> list[str]:
    """Entry document body and included prose files; omit macro libraries."""
    inventory = texscan.discover_tex(str(root))
    assembly = texscan.assembly_order(str(root), inventory)
    sources = ["paper.tex"]
    for relative, included in assembly:
        if not included:
            continue
        _definitions, is_macro_source = macromap.scan_file(
            str(root / Path(relative)))
        if not is_macro_source:
            sources.append(relative)
    return sources


def clean_lines(path: Path) -> tuple[list[str], list[str]]:
    raw = texscan.read_lines(str(path))
    return raw, [texscan.strip_comment(line) for line in raw]


def source_text(relative: str, raw_lines: list[str], clean: list[str]) -> str:
    """For paper.tex, mask the preamble while preserving source line numbers."""
    if relative != "paper.tex":
        return "\n".join(clean)
    for index, line in enumerate(clean):
        if r"\begin{document}" in line:
            return "\n".join([""] * (index + 1) + clean[index + 1:])
    return ""


def line_at(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def read_braced(text: str, start: int) -> tuple[str | None, int]:
    """Read a balanced {...} argument starting at start; return next offset."""
    if start >= len(text) or text[start] != "{":
        return None, start
    depth = 0
    index = start
    while index < len(text):
        char = text[index]
        if char == "\\":
            index += 2
            continue
        if char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return text[start + 1:index], index + 1
        index += 1
    return None, start


def skip_optional(text: str, index: int) -> int:
    """Skip balanced optional [...] arguments, including nested braces."""
    while index < len(text) and text[index].isspace():
        index += 1
    while index < len(text) and text[index] == "[":
        depth = 0
        while index < len(text):
            char = text[index]
            if char == "\\":
                index += 2
                continue
            if char == "[":
                depth += 1
            elif char == "]":
                depth -= 1
                index += 1
                if depth == 0:
                    break
                continue
            index += 1
        while index < len(text) and text[index].isspace():
            index += 1
    return index


def citation_occurrences(
    text: str, commands: list[str], relative: str, raw_lines: list[str]
) -> list[tuple[str, str, int, str]]:
    pattern = re.compile(COMMAND_RE_TEMPLATE.format(
        commands="|".join(re.escape(command) for command in sorted(commands,
                                                                   key=len,
                                                                   reverse=True))))
    found = []
    for command_match in pattern.finditer(text):
        index = skip_optional(text, command_match.end())
        argument, _end = read_braced(text, index)
        if argument is None:
            continue
        line = line_at(text, command_match.start())
        evidence = raw_lines[line - 1].strip() if line <= len(raw_lines) else ""
        for key in argument.split(","):
            key = key.strip()
            if key:
                found.append((key, relative, line, evidence))
    return found


def bibliography_paths(root: Path, sources: list[str]) -> list[Path]:
    declarations = []
    for relative in sources:
        _raw, clean = clean_lines(root / Path(relative))
        text = "\n".join(clean)
        declarations.extend(BIBLIOGRAPHY_RE.findall(text))
        declarations.extend(ADD_BIB_RESOURCE_RE.findall(text))

    paths: list[Path] = []
    for declaration in declarations:
        for name in declaration.split(","):
            candidate = Path(name.strip())
            if not candidate.suffix:
                candidate = candidate.with_suffix(".bib")
            path = (root / candidate).resolve()
            if path not in paths:
                paths.append(path)
    return paths


def bib_entries(
    root: Path, paths: list[Path]
) -> tuple[dict[str, tuple[str, int, str]], list[tuple[str, str, int, str]]]:
    entries: dict[str, tuple[str, int, str]] = {}
    duplicates: list[tuple[str, str, int, str]] = []
    for path in paths:
        if not path.is_file():
            raise FileNotFoundError(f"bibliography file not found: {path}")
        text = path.read_text(encoding="utf-8", errors="replace")
        lines = text.splitlines()
        for match in BIB_ENTRY_RE.finditer(text):
            entry_type = match.group(1).lower()
            if entry_type not in {"comment", "preamble", "string"}:
                key = match.group(2)
                line = text.count("\n", 0, match.start()) + 1
                relative = path.name
                try:
                    relative = path.resolve().relative_to(root.resolve()).as_posix()
                except ValueError:
                    pass
                evidence = lines[line - 1].strip() if line <= len(lines) else ""
                if key in entries:
                    duplicates.append((key, relative, line, evidence))
                else:
                    entries[key] = (relative, line, evidence)
    return entries, duplicates


def required_article_fields(root: Path, paths: list[Path]) -> list[tuple[str, str, int, str]]:
    """Return missing required fields for classic BibTeX @article entries."""
    required = ("author", "title", "journal", "year")
    missing: list[tuple[str, str, int, str]] = []
    for path in paths:
        text = path.read_text(encoding="utf-8", errors="replace")
        lines = text.splitlines()
        for entry in BIB_ENTRY_RE.finditer(text):
            if entry.group(1).lower() != "article":
                continue
            start = entry.end()
            next_entry = BIB_ENTRY_RE.search(text, start)
            end = next_entry.start() if next_entry else len(text)
            block = text[start:end]
            fields: dict[str, str] = {}
            for field in ("author", "title", "journal", "year"):
                match = re.search(
                    rf"(?ims)(?:^|,)\s*{field}\s*=\s*(\{{(?:[^{{}}]|\{{[^{{}}]*\}})*\}}|\"[^\"]*\")",
                    block,
                )
                if match:
                    value = match.group(1).strip()
                    if value.startswith("{") and value.endswith("}"):
                        value = value[1:-1].strip()
                    elif value.startswith('"') and value.endswith('"'):
                        value = value[1:-1].strip()
                    fields[field] = value
            line = text.count("\n", 0, entry.start()) + 1
            rel = path.name
            try:
                rel = path.resolve().relative_to(root.resolve()).as_posix()
            except ValueError:
                pass
            evidence = lines[line - 1].strip() if line <= len(lines) else ""
            for field in required:
                if not fields.get(field, "").strip():
                    missing.append((field, rel, line, evidence))
    return missing


def check(root: Path, commands: list[str]) -> tuple[list[dict[str, object]], int]:
    sources = active_sources(root)
    citations = []
    tex_keys: set[str] = set()

    for relative in sources:
        raw_lines, clean = clean_lines(root / Path(relative))
        text = source_text(relative, raw_lines, clean)
        citations.extend(citation_occurrences(text, commands, relative, raw_lines))
        for match in BIBITEM_RE.finditer(text):
            tex_keys.add(match.group(1).strip())

    bib_files = bibliography_paths(root, sources)
    entries, duplicate_entries = bib_entries(root, bib_files)
    missing_fields = required_article_fields(root, bib_files)
    available = tex_keys | set(entries)
    findings: list[dict[str, object]] = []
    for key, relative, line, evidence in duplicate_entries:
        findings.append({
            "rule_id": "CITE-003",
            "level": "FAIL",
            "file": relative,
            "line": line,
            "message": f"bibliography key defined more than once: {key}",
            "evidence": evidence,
        })
    for field, relative, line, evidence in missing_fields:
        findings.append({
            "rule_id": "CITE-004",
            "level": "WARN",
            "file": relative,
            "line": line,
            "message": f"@article entry is missing required field: {field}",
            "evidence": evidence,
        })

    used_keys: set[str] = set()
    cite_all = False
    for key, relative, line, evidence in citations:
        if key == "*":
            cite_all = True
            continue
        used_keys.add(key)
        if key not in available:
            findings.append({
                "rule_id": "CITE-001",
                "level": "FAIL",
                "file": relative,
                "line": line,
                "message": f"citation key not found: {key}",
                "evidence": evidence,
            })
    if not cite_all:
        for key, (relative, line, evidence) in entries.items():
            if key not in used_keys:
                findings.append({
                    "rule_id": "CITE-002",
                    "level": "WARN",
                    "file": relative,
                    "line": line,
                    "message": f"bibliography entry is not cited: {key}",
                    "evidence": evidence,
                })
    return findings, len(sources)


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    try:
        root = resolve_root()
        config_path = root / ".copilot" / "config" / "g1.json"
        commands = load_commands(config_path)
        findings, checked = check(root, commands)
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
        "checked_files": checked,
        "finding_count": len(findings),
        "findings": findings,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
