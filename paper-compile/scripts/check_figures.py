#!/usr/bin/env python3
"""Check literal local paths used by LaTeX \\includegraphics commands."""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

from core import macromap, texscan


GRAPHICS_RE = re.compile(
    r"\\includegraphics\*?(?:\s*\[[^\]]*\])?\s*\{([^{}]+)\}"
)


def resolve_root() -> Path:
    configured = os.environ.get("PAPER_ROOT", "")
    root = Path(configured).expanduser() if configured else Path.cwd()
    root = root.resolve()
    if not (root / "paper.tex").is_file():
        raise ValueError(f"paper root does not contain paper.tex: {root}")
    return root


def load_extensions(root: Path) -> list[str]:
    path = root / ".copilot" / "config" / "g1.json"
    with path.open(encoding="utf-8") as handle:
        config = json.load(handle)
    if not isinstance(config, dict):
        raise ValueError("configuration root must be a JSON object")
    extensions = config.get("graphics_extensions")
    if (not isinstance(extensions, list) or not extensions
            or any(not isinstance(item, str) or not item for item in extensions)):
        raise ValueError("graphics_extensions must be a non-empty list of strings")
    return [item if item.startswith(".") else f".{item}" for item in extensions]


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        root = resolve_root()
        extensions = load_extensions(root)
        # MVP scope: scan paper.tex and its directly included prose files.
        inventory = texscan.discover_tex(str(root))
        assembly = texscan.assembly_order(str(root), inventory)
        sources = ["paper.tex"]
        for relative, included in assembly:
            if included:
                _definitions, is_macro_source = macromap.scan_file(str(root / relative))
                if not is_macro_source:
                    sources.append(relative)

        findings = []
        for relative in sources:
            lines = texscan.read_lines(str(root / relative))
            for number, raw in enumerate(lines, 1):
                clean = texscan.strip_comment(raw)
                for match in GRAPHICS_RE.finditer(clean):
                    name = match.group(1).strip()
                    if "\\" in name:
                        continue  # macro-generated paths are outside MVP scope
                    target = root / name
                    candidates = [target] if target.suffix else [
                        target, *(Path(f"{target}{ext}") for ext in extensions)
                    ]
                    if not any(candidate.is_file() for candidate in candidates):
                        findings.append({
                            "rule_id": "FIG-001",
                            "level": "FAIL",
                            "file": relative,
                            "line": number,
                            "message": f"image file not found: {name}",
                            "evidence": raw.strip(),
                        })
    except Exception as error:
        print(json.dumps({"status": "ERROR", "checked_files": 0,
                          "finding_count": 0, "findings": [],
                          "error": str(error)}, ensure_ascii=False, indent=2))
        return 2

    print(json.dumps({"status": "FAIL" if findings else "PASS",
                      "checked_files": len(sources),
                      "finding_count": len(findings), "findings": findings},
                     ensure_ascii=False, indent=2))
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
