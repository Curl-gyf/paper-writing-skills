#!/usr/bin/env python3
"""Extract a heading-bounded section from a captured HTML source, offline."""
from __future__ import annotations

import argparse
import hashlib
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import sys
import uuid

from fetch_source import atomic_write

VERSION = "0.1"
HEADINGS = {f"h{n}" for n in range(1, 7)}
BLOCKS = HEADINGS | {"p", "li", "pre", "blockquote", "tr"}
SKIP = {"head", "script", "style", "nav", "header", "footer", "template"}
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}


def normalize(text):
    return " ".join(text.split())


class Blocks(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.frames = []
        self.items = []

    def flush(self, frame, end_line):
        text = normalize("".join(frame["parts"]))
        if text:
            self.items.append({"tag": frame["tag"], "text": text,
                               "line_start": frame["start"], "line_end": end_line,
                               "links": frame["links"][:]})
        frame["parts"] = []
        frame["links"] = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        excluded = (bool(self.stack and self.stack[-1][1]) or tag in SKIP
                    or "hidden" in attrs or attrs.get("aria-hidden", "").lower() == "true")
        if tag not in VOID:
            self.stack.append((tag, excluded))
        if excluded:
            return
        line = self.getpos()[0]
        if tag in BLOCKS:
            if self.frames:
                self.flush(self.frames[-1], line)
            self.frames.append({"tag": tag, "start": line, "parts": [], "links": []})
        elif tag in ("br", "td", "th") and self.frames:
            self.frames[-1]["parts"].append(" ")
        if tag == "a" and attrs.get("href") and self.frames:
            self.frames[-1]["links"].append(attrs["href"])

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        blocked = bool(self.stack and self.stack[-1][1])
        if not blocked:
            for index in range(len(self.frames) - 1, -1, -1):
                if self.frames[index]["tag"] == tag:
                    while len(self.frames) > index:
                        self.flush(self.frames.pop(), self.getpos()[0])
                    break
        for index in range(len(self.stack) - 1, -1, -1):
            if self.stack[index][0] == tag:
                del self.stack[index:]
                break

    def handle_data(self, data):
        if self.frames and not (self.stack and self.stack[-1][1]):
            self.frames[-1]["parts"].append(data)

    def finish(self):
        while self.frames:
            self.flush(self.frames.pop(), self.getpos()[0])


def select_section(items, heading):
    matches = [i for i, item in enumerate(items)
               if item["tag"] in HEADINGS and item["text"] == normalize(heading)]
    if len(matches) != 1:
        raise ValueError(f"Section heading must match exactly once; found {len(matches)}")
    start = matches[0]
    level = int(items[start]["tag"][1])
    stop = next((i for i in range(start + 1, len(items))
                 if items[i]["tag"] in HEADINGS and int(items[i]["tag"][1]) <= level), len(items))
    if not any(item["tag"] not in HEADINGS for item in items[start:stop]):
        raise ValueError("Selected section has no supported text blocks")
    # Carry the actual preceding heading hierarchy into the selected scope.
    headings = []
    units = []
    for index, item in enumerate(items[:stop]):
        if item["tag"] in HEADINGS:
            depth = int(item["tag"][1])
            headings = [(n, title) for n, title in headings if n < depth]
            headings.append((depth, item["text"]))
        if index < start:
            continue
        units.append({"unit_id": f"U{len(units) + 1:04d}", **item,
                      "section": [title for _, title in headings]})
    return units


def run(args):
    root = Path(args.root).resolve()
    lock = root / ".fetch.lock"
    descriptor = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.close(descriptor)
    try:
        manifest = root / "sources.json"
        document = json.loads(manifest.read_text(encoding="utf-8"))
        if document.get("schema_version") != "0.1" or not isinstance(document.get("sources"), list):
            raise ValueError("Unsupported source manifest")
        rows = [row for row in document["sources"] if row["source_id"] == args.source_id]
        if len(rows) != 1:
            raise ValueError("source_id must select exactly one source")
        source = rows[0]
        if source["kind"] != "web" or source["capture_status"] != "captured":
            raise ValueError("Requires a captured web source")
        if source.get("extraction") and not args.reextract:
            raise ValueError("Extraction already exists; use --reextract to retain history and create a new version")
        raw = (root / source["raw_path"]).resolve()
        raw.relative_to(root)
        if raw.stat().st_size > 10 * 1024 * 1024:
            raise ValueError("Source exceeds 10 MiB limit")
        data = raw.read_bytes()
        if hashlib.sha256(data).hexdigest() != source["sha256"]:
            raise ValueError("Raw source digest mismatch; refusing to extract changed evidence")
        parser = Blocks()
        parser.feed(data.decode(args.encoding, errors="strict"))
        parser.close()
        parser.finish()
        units = select_section(parser.items, args.section)
        extraction_id = "EXT-" + uuid.uuid4().hex
        limitations = ["HTML entities decoded; whitespace normalized; inline formatting removed.",
                       "Only heading/paragraph/list/pre/blockquote/table-row blocks are collected; not a browser render.",
                       "Excluded head/script/style/nav/header/footer/template and explicit hidden/aria-hidden blocks.",
                       "Nested blocks may split a list item; line spans can be broad. Table structure is flattened.",
                       "Heading scope is user-selected, not inferred submission-stage applicability.",
                       "Links are recorded, not followed. No rule extraction or semantic verification."]
        artifact = {"schema_version": "0.1", "source_id": args.source_id,
                    "raw_sha256": source["sha256"], "extraction_id": extraction_id,
                    "tool": "extract_html.py", "tool_version": VERSION,
                    "encoding": args.encoding, "selected_section": args.section,
                    "limitations": limitations, "units": units}
        directory = root / "text"
        directory.mkdir(exist_ok=True)
        directory.resolve().relative_to(root)
        output = directory / (extraction_id + ".json")
        preview = directory / (extraction_id + ".md")
        payload = (json.dumps(artifact, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        lines = ["# Extracted source text", "", f"Source: {args.source_id}",
                 f"Extraction: {extraction_id}", "", "## Limits", ""]
        lines.extend("- " + item for item in limitations)
        for unit in units:
            lines.extend(["", f"## {unit['unit_id']} | {unit['tag']} | HTML lines {unit['line_start']}-{unit['line_end']}",
                          "", "Section: " + " > ".join(unit["section"]), "", unit["text"]])
            if unit["links"]:
                lines.extend(["", "Links (not fetched): " + json.dumps(unit["links"], ensure_ascii=False)])
        atomic_write(output, payload)
        atomic_write(preview, ("\n".join(lines) + "\n").encode("utf-8"))
        if source.get("extraction"):
            source.setdefault("extraction_history", []).append(source["extraction"])
        source["extraction"] = {"tool": "extract_html.py", "tool_version": VERSION,
                                "text_path": output.relative_to(root).as_posix(),
                                "text_sha256": hashlib.sha256(payload).hexdigest(),
                                "extraction_id": extraction_id,
                                "preview_path": preview.relative_to(root).as_posix(),
                                "encoding": args.encoding, "selected_section": args.section}
        atomic_write(manifest, (json.dumps(document, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
        return {"status": "EXTRACTED", "source_id": args.source_id,
                "unit_count": len(units), "text_file": str(output),
                "preview_file": str(preview), "rules_extracted": False}
    finally:
        lock.unlink()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True)
    parser.add_argument("--source-id", required=True)
    parser.add_argument("--section", required=True)
    parser.add_argument("--encoding", default="utf-8-sig")
    parser.add_argument("--reextract", action="store_true")
    args = parser.parse_args()
    try:
        report, code = run(args), 0
    except (OSError, ValueError, KeyError, TypeError, LookupError) as exc:
        report, code = {"status": "ERROR", "error": f"{type(exc).__name__}: {exc}"}, 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return code


if __name__ == "__main__":
    sys.exit(main())
