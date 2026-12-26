"""Approximate prose sentence starts and literal TeX source-line lengths."""

from __future__ import annotations

import bisect
import os
import re
from typing import NamedTuple

from core import macromap, texscan

_INPUT_RE = re.compile(r"\\(?:input|include)\s*\{([^{}]+)\}")
_ENV_RE = re.compile(r"\\(begin|end)\s*\{([^{}]+)\}")
_SKIP_ENVS = frozenset((
    "figure", "figure*", "table", "table*", "tabular", "tabular*",
    "equation", "equation*", "align", "align*", "verbatim",
    "lstlisting", "algorithm", "algorithm*", "tikzpicture",
))
_STRUCTURAL_RE = re.compile(
    r"^\s*\\(?:section|subsection|subsubsection|paragraph|"
    r"input|include|label|maketitle|bibliography|bibliographystyle|"
    r"newcommand|renewcommand|def)\b"
)
_MATH_RE = re.compile(r"\$[^$]*\$|\\\([^)]*\\\)|\\\[[^]]*\\\]")
_TEXT_CITATION_RE = re.compile(
    r"\\(?:citet|citealt|citealp|textcite|citeauthor)\*?(?![A-Za-z])"
    r"(?:\s*\[[^]]*\])*\s*\{[^{}]*\}"
)
_HIDDEN_RE = re.compile(
    r"\\(?:label|ref|eqref|pageref|autoref|cref|Cref|cite|citep|"
    r"citet|citealp|citealt|nocite|url|href)"
    r"(?:\s*\[[^]]*\])*\s*\{[^{}]*\}"
)
_FORMAT_RE = re.compile(r"\\(?:emph|textbf|textit|textsc|underline)\s*(?=\{)")
_FORMAT_COMMANDS = frozenset(("emph", "textbf", "textit", "textsc", "underline"))
_COMMAND_RE = re.compile(r"\\[A-Za-z]+\*?")
_SENTENCE_END_RE = re.compile(r"[.!?。！？]")
_OPENER_RE = re.compile(r"\[MACRO\]|[A-Za-z]+|[\u4e00-\u9fff]")
_ABBREVIATIONS = ("e.g.", "i.e.", "et al.", "fig.", "eq.", "dr.", "mr.")
_NO_IDENTIFIER_RE = re.compile(r"\s+(?:\d|[A-Za-z]+\d)")


class Start(NamedTuple):
    token: str
    kind: str
    file: str
    line: int
    evidence: str


class SourceLine(NamedTuple):
    file: str
    line: int
    length: int


class Inventory(NamedTuple):
    starts: list[Start]
    lines: list[SourceLine]
    sources: list[str]
    unresolved: list[str]
    skipped_macro_starts: int


def _protect_macro_arguments(text: str) -> str:
    """Hide sentence punctuation inside opaque macro arguments.

    The words remain as context, but examples or footnotes cannot create
    new sentence boundaries in the surrounding prose. Formatting wrappers
    are transparent because their argument is the prose itself.
    """
    protected = list(text)
    for command in _COMMAND_RE.finditer(text):
        if command.group()[1:].rstrip("*") in _FORMAT_COMMANDS:
            continue
        cursor = command.end()
        while cursor < len(text) and text[cursor].isspace():
            cursor += 1
        while cursor < len(text) and text[cursor] == "{":
            inner, remainder = macromap.take_braced(text[cursor:])
            if inner is None:
                break
            end = len(text) - len(remainder)
            for index in range(cursor + 1, end - 1):
                if protected[index] in ".!?。！？":
                    protected[index] = " "
            cursor = end
            while cursor < len(text) and text[cursor].isspace():
                cursor += 1
    return "".join(protected)


def _prose_line(line: str) -> str:
    line = _MATH_RE.sub(" ", line)
    # Author-style citations print unknown leading text; do not treat the
    # following source word as the sentence opener.
    line = _TEXT_CITATION_RE.sub(" [MACRO] ", line)
    line = _HIDDEN_RE.sub(" ", line)
    line = _FORMAT_RE.sub("", line)
    line = _COMMAND_RE.sub(" [MACRO] ", line)
    line = line.replace("{", "").replace("}", "")
    line = line.replace("~", " ").replace("&", " ")
    return " ".join(line.split())


def _sentence_starts(file: str, paragraph: list[tuple[int, str, str]]) -> tuple[list[Start], int]:
    if not paragraph:
        return [], 0
    joined = ""
    offsets = []
    for line_number, clean, _raw in paragraph:
        offsets.append(len(joined))
        joined += clean + " "
    candidates = [0]
    for match in _SENTENCE_END_RE.finditer(joined):
        pos = match.start()
        if (match.group() == "." and pos > 0 and pos + 1 < len(joined)
                and joined[pos - 1].isdigit() and joined[pos + 1].isdigit()):
            continue
        if match.group() == "." and joined[max(0, pos - 8):pos + 1].lower().endswith(_ABBREVIATIONS):
            continue
        if (match.group() == "." and pos >= 2
                and joined[pos - 2:pos + 1].casefold() == "no."
                and (pos == 2 or not joined[pos - 3].isalpha())
                and _NO_IDENTIFIER_RE.match(joined, pos + 1)):
            continue
        if (match.group() not in "。！？" and pos + 1 < len(joined)
                and not (joined[pos + 1].isspace() or joined[pos + 1] in "\"'”’)}]")):
            continue
        candidates.append(pos + 1)

    starts = []
    skipped = 0
    for position in candidates:
        rest = joined[position:]
        opening = re.match(r"[\s\"'“‘({]*", rest)
        offset = position + len(opening.group())
        token = _OPENER_RE.match(joined, offset)
        if token is None:
            continue
        if token.group() == "[MACRO]":
            skipped += 1
            continue
        index = min(bisect.bisect_right(offsets, offset) - 1, len(paragraph) - 1)
        line_number, _clean, raw = paragraph[index]
        kind = "han-first-character" if '\u4e00' <= token.group()[0] <= '\u9fff' else "english-first-word"
        starts.append(Start(token.group().casefold(), kind, file, line_number,
                            raw.strip()[:160]))
    return starts, skipped


def _scan_file(
    file: str, content: str, sentence_analysis: bool = True
) -> tuple[list[Start], list[SourceLine], int]:
    starts = []
    lengths = []
    skipped = 0
    paragraph: list[tuple[int, str, str]] = []
    excluded = []
    source_lines = content.splitlines()
    visible_lines = (_protect_macro_arguments(content).splitlines()
                     if sentence_analysis else source_lines)

    def flush() -> None:
        nonlocal skipped
        found, missed = _sentence_starts(file, paragraph)
        starts.extend(found)
        skipped += missed
        paragraph.clear()

    for line_number, (line, visible) in enumerate(zip(source_lines, visible_lines), 1):
        source = line.rstrip()
        if source.strip():
            lengths.append(SourceLine(file, line_number, len(source)))
        if not sentence_analysis:
            continue
        envs = list(_ENV_RE.finditer(line))
        if excluded or any(m.group(1) == "begin" and m.group(2) in _SKIP_ENVS for m in envs):
            flush()
            for match in envs:
                if match.group(1) == "begin" and match.group(2) in _SKIP_ENVS:
                    excluded.append(match.group(2))
                elif match.group(1) == "end" and excluded and match.group(2) == excluded[-1]:
                    excluded.pop()
            continue
        if not source.strip() or _STRUCTURAL_RE.match(line) or envs:
            flush()
            continue
        clean = _prose_line(visible)
        if clean:
            paragraph.append((line_number, clean, line))
    flush()
    return starts, lengths, skipped


def _direct_inputs(body: str) -> list[tuple[int, str, bool]]:
    """Find direct inputs and whether their inclusion is outside skipped environments."""
    inputs = []
    excluded = []
    for line_number, line in enumerate(body.splitlines(), 1):
        events = [(match.start(), "env", match) for match in _ENV_RE.finditer(line)]
        events.extend((match.start(), "input", match) for match in _INPUT_RE.finditer(line))
        for _position, kind, match in sorted(events, key=lambda item: item[0]):
            if kind == "input":
                inputs.append((line_number, match.group(1), not excluded))
            elif match.group(1) == "begin" and match.group(2) in _SKIP_ENVS:
                excluded.append(match.group(2))
            elif match.group(1) == "end" and excluded and match.group(2) == excluded[-1]:
                excluded.pop()
    return inputs


def collect_patterns(root: str, swallow: frozenset[str]) -> Inventory:
    body = texscan.document_body(os.path.join(root, "paper.tex"))
    if not body:
        raise ValueError("paper.tex has no complete document body")
    body = macromap.blank_swallowed(body, swallow)
    starts, lines, skipped = _scan_file("paper.tex", body)
    unresolved = []
    children: dict[str, tuple[str, bool]] = {}
    root_abs = os.path.realpath(root)
    for line_number, raw_target, sentence_analysis in _direct_inputs(body):
        target = raw_target.strip()
        if not target.endswith(".tex"):
            target += ".tex"
        full = os.path.realpath(os.path.join(root_abs, target))
        try:
            inside = os.path.normcase(os.path.commonpath((root_abs, full))) == os.path.normcase(root_abs)
        except ValueError:
            inside = False
        if not inside or not os.path.isfile(full):
            unresolved.append(f"paper.tex:{line_number}: {raw_target}")
            continue
        relative = os.path.relpath(full, root_abs).replace(os.sep, "/")
        if relative == "paper.tex":
            continue
        if relative in children:
            previous_full, previous_analysis = children[relative]
            children[relative] = (previous_full, previous_analysis or sentence_analysis)
        else:
            children[relative] = (full, sentence_analysis)
    sources = ["paper.tex", *children]
    for relative, (full, sentence_analysis) in children.items():
        child_starts, child_lines, child_skipped = _scan_file(
            relative, macromap.read_content(full, swallow), sentence_analysis
        )
        starts.extend(child_starts)
        lines.extend(child_lines)
        skipped += child_skipped
    return Inventory(starts, lines, sources, unresolved, skipped)
