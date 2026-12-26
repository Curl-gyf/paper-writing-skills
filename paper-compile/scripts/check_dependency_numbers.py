#!/usr/bin/env python3
"""Compare numeric literals only for current, author-confirmed dependencies."""

from __future__ import annotations

import json
import re
import sys
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

from core import macromap, numscan, texscan
from check_dependency_sources import check as check_sources
from check_dependency_sources import load_members, resolve_root


ID_RE = re.compile(r"^## (DEP-[0-9]+)\s*$")
VALID_REVIEWS = {"candidate", "author-confirmed", "needs-review"}


def load_reviews(ledger: Path) -> dict[str, tuple[str, str]]:
    reviews: dict[str, tuple[str, str]] = {}
    current = ""
    review = ""
    relation_type = ""
    confirmed_by = ""
    confirmed_on = ""

    def finish() -> None:
        if not current:
            return
        if review not in VALID_REVIEWS:
            raise ValueError(f"{ledger.name}: {current} has invalid or missing review")
        if not relation_type:
            raise ValueError(f"{ledger.name}: {current} has no relation_type")
        if review == "author-confirmed" and (not confirmed_by or not confirmed_on):
            raise ValueError(f"{ledger.name}: {current} lacks author confirmation fields")
        reviews[current] = (review, relation_type)

    for raw in ledger.read_text(encoding="utf-8").splitlines():
        heading = ID_RE.fullmatch(raw)
        if heading:
            finish()
            current = heading.group(1)
            review = ""
            relation_type = ""
            confirmed_by = ""
            confirmed_on = ""
        elif current and raw.startswith("- review:"):
            review = raw.split(":", 1)[1].strip()
        elif current and raw.startswith("- relation_type:"):
            relation_type = raw.split(":", 1)[1].strip()
        elif current and raw.startswith("- confirmed_by:"):
            confirmed_by = raw.split(":", 1)[1].strip()
        elif current and raw.startswith("- confirmed_on:"):
            confirmed_on = raw.split(":", 1)[1].strip()
    finish()
    return reviews


def swallow_names(root: Path) -> frozenset[str]:
    """Use the same macro blanking policy as compile.py numbers."""
    root_text = str(root)
    inventory = texscan.discover_tex(root_text)
    assembly = texscan.assembly_order(root_text, inventory)
    definitions = macromap.parse_commands_tex(str(root / "paper.tex"))
    for relative, _command in assembly:
        found, _is_macro = macromap.scan_file(str(root / relative))
        definitions.extend(found)
    return macromap.swallow_names(definitions)


def compare(root: Path) -> dict[str, object]:
    ledger = root / ".copilot" / "ledgers" / "dependencies.md"
    members, record_count = load_members(ledger)
    reviews = load_reviews(ledger)
    source_findings = check_sources(root, members)
    drift_ids = {str(item["record_id"]) for item in source_findings}
    by_record: dict[str, list[tuple[str, Path, int, str]]] = defaultdict(list)
    for record_id, role, path, line, excerpt in members:
        by_record[record_id].append((role, path, line, excerpt))

    active_ids = [record_id for record_id in by_record
                  if reviews[record_id] == ("author-confirmed", "equal_numeric")
                  and record_id not in drift_ids]
    occurrences: dict[tuple[str, int], list[numscan.Occurrence]] = defaultdict(list)
    if active_ids:
        found, _sources, _unresolved = numscan.collect_numbers(
            str(root), swallow_names(root))
        for item in found:
            occurrences[(item.file, item.line)].append(item)

    results: list[dict[str, object]] = []
    for record_id, entries in by_record.items():
        review, relation_type = reviews[record_id]
        result: dict[str, object] = {"record_id": record_id, "review": review,
                                     "relation_type": relation_type}
        if review != "author-confirmed":
            result.update({"result": "SKIPPED", "message": "relationship is not currently author-confirmed"})
        elif relation_type != "equal_numeric":
            result.update({"result": "UNSUPPORTED", "message": "numeric equality checker does not support this relation type"})
        elif record_id in drift_ids:
            result.update({"result": "STALE", "message": "a source excerpt is missing or changed",
                           "drift": [item for item in source_findings
                                     if item["record_id"] == record_id]})
        elif len(entries) < 2:
            result.update({"result": "UNAVAILABLE", "message": "numeric equality needs at least two members"})
        else:
            values = []
            unavailable = []
            for role, path, line, _excerpt in entries:
                location = f"{path.as_posix()}:{line}"
                matches = occurrences[(path.as_posix(), line)]
                if len(matches) != 1:
                    unavailable.append({"role": role, "source": location,
                                        "message": f"expected one numeric literal, found {len(matches)}"})
                    continue
                item = matches[0]
                values.append({"role": role, "source": location,
                               "value": item.value, "unit": item.unit or ""})
            if unavailable:
                result.update({"result": "UNAVAILABLE", "details": unavailable})
            elif len({item["unit"] for item in values}) != 1:
                result.update({"result": "UNAVAILABLE", "message": "units differ; no conversion is defined",
                               "values": values})
            else:
                same = len({Decimal(str(item["value"])) for item in values}) == 1
                result.update({"result": "MATCH" if same else "MISMATCH", "values": values})
        results.append(result)

    problematic = {"MISMATCH", "STALE", "UNAVAILABLE", "UNSUPPORTED"}
    status = ("WARN" if any(item["result"] in problematic for item in results)
              else "PASS" if any(item["result"] == "MATCH" for item in results)
              else "SKIP")
    return {"status": status, "scope": "numeric literals in confirmed dependencies",
            "record_count": record_count,
            "compared_count": sum(item["result"] in {"MATCH", "MISMATCH"} for item in results),
            "results": results}


def main() -> int:
    try:
        report = compare(resolve_root())
    except (OSError, UnicodeError, ValueError, KeyError) as exc:
        print(json.dumps({"status": "ERROR", "message": str(exc)}, ensure_ascii=False, indent=2))
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if report["status"] == "WARN" else 0


if __name__ == "__main__":
    sys.exit(main())
