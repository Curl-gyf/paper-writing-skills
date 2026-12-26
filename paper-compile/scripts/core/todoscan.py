"""Shared literal TODO-marker extraction for the G1 check and G2 view."""

from __future__ import annotations

import json
from pathlib import Path
from typing import NamedTuple

from core import texscan


class Hit(NamedTuple):
    marker: str
    matched: str
    file: str
    line: int
    part: str
    evidence: str


def source_files(root: Path) -> list[str]:
    """The same source inventory as the original G1 TODO check."""
    paths = {"paper.tex", *texscan.discover_tex(str(root))}
    return sorted(paths)


def load_markers(config_path: Path) -> list[str]:
    if not config_path.is_file():
        raise FileNotFoundError(f"configuration file not found: {config_path}")
    with config_path.open(encoding="utf-8") as handle:
        config = json.load(handle)
    if not isinstance(config, dict):
        raise ValueError("configuration root must be a JSON object")
    markers = config.get("todo_markers")
    if (not isinstance(markers, list)
            or not markers
            or any(not isinstance(item, str) or not item for item in markers)):
        raise ValueError("todo_markers must be a non-empty list of strings")
    return markers


def scan(root: Path, markers: list[str]) -> list[Hit]:
    hits = []
    for relative in source_files(root):
        path = root / Path(relative)
        for line_number, raw_line in enumerate(texscan.read_lines(str(path)), 1):
            visible_end = len(texscan.strip_comment(raw_line))
            for marker in markers:
                # Preserve G1's first, case-insensitive literal hit per marker/line.
                index = raw_line.lower().find(marker.lower())
                if index >= 0:
                    hits.append(Hit(
                        marker, raw_line[index:index + len(marker)], relative,
                        line_number,
                        "comment" if index >= visible_end else "source",
                        raw_line.strip(),
                    ))
    return hits
