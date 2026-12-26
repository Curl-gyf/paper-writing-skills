#!/usr/bin/env python3
"""compile.py -- the paper-compile state compiler: entry point.

Builds the machine views into $PAPER_ROOT/.copilot/compiled/.
Views this round: file_map, notation, numbers, terminology, labels, todos, patterns.
The CLI knows only the built set; each contract lands with its artifact.

The implementation lives in two packages: core/ (view-agnostic
machinery, one job per module) and views/ (one module per machine
view). Bare-name scripts at this level are the only public
interfaces; core/ and views/ modules are import-only.

Pipeline (author ruling, 2026-11-02): map first -- discovery and
content classification (macro source vs prose) precede the views.
No corpus file name is hardcoded; commands.tex / keywords.tex
style names are found by scanning, never assumed.

Language ruling (author, 2026-11-02): Python, standard library
only, Python >= 3.9. Readability is part of the contract -- the
verdict rule grants a script an artifact only as a mechanical
function of its sources, and the author must be able to audit it.

Contracts: references/ (one per built view). The .tex sources are
always authoritative; views regenerate wholesale.

Usage: python3 compile.py [view ...]     (default: every view)
       PAPER_ROOT=path/to/paper python3 compile.py [view ...]
Exit:  0 ok, 1 fatal, 2 unknown view name.
"""

from __future__ import annotations

import datetime
import os
import signal
import sys

from core import macromap, mathmode, texscan
from views import file_map, labels, notation, numbers, patterns, terminology, todos

VIEWS = ("file_map", "notation", "numbers", "terminology", "labels", "todos", "patterns")


def die(message: str) -> None:
    print(f"compile.py: error: {message}", file=sys.stderr)
    sys.exit(1)


def die2(message: str) -> None:
    print(f"compile.py: error: {message}", file=sys.stderr)
    sys.exit(2)


# --- hardening (carried over from the predecessor's disk-fill incident)


def limit_write_size() -> None:
    """Cap any single file this process writes; views are KB-scale."""
    cap = 4 * 1024 * 1024
    try:
        import resource
        resource.setrlimit(resource.RLIMIT_FSIZE, (cap, cap))
    except (ImportError, OSError, ValueError):
        pass


def _raise_exit(signum: int, _frame: object) -> None:
    raise SystemExit(1)


def install_signal_exits() -> None:
    """HUP/TERM unwind through the finally blocks (temp cleanup)."""
    for name in ("SIGHUP", "SIGTERM"):
        sig = getattr(signal, name, None)
        if sig is not None:
            signal.signal(sig, _raise_exit)


def resolve_root() -> str:
    """PAPER_ROOT env, else the CWD when it holds paper.tex, else die."""
    env = os.environ.get("PAPER_ROOT", "")
    if env:
        if not os.path.isfile(os.path.join(env, "paper.tex")):
            die(f"PAPER_ROOT='{env}' holds no paper.tex")
        root = env
    elif os.path.isfile("paper.tex"):
        root = "."
    else:
        die(f"no PAPER_ROOT set and no paper.tex in {os.getcwd()}")
    return os.path.abspath(root)


def parse_args(argv: list[str]) -> list[str]:
    """Requested views, first-occurrence order; default: every view."""
    want: list[str] = []
    for arg in argv:
        if arg not in VIEWS:
            die2(f"unknown view '{arg}' (known: {' '.join(VIEWS)})")
        if arg not in want:
            want.append(arg)
    return want or list(VIEWS)


def main(argv: list[str]) -> int:
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ")

    limit_write_size()
    install_signal_exits()

    want = parse_args(argv)
    root = resolve_root()
    inventory = texscan.discover_tex(root)
    assembly = texscan.assembly_order(root, inventory)

    # Map scan first (author ruling, 2026-11-02): discovery + content
    # classification (macro source vs prose) precede the views. Later
    # stages and the persisted file_map.md read these results; no
    # corpus file name is hardcoded anywhere.
    scans = {
        path: macromap.scan_file(os.path.join(root, path))
        for path, _mentioned in assembly
    }
    macro_files = {
        path for path, (_defs, is_macro) in scans.items() if is_macro}
    def_counts = {path: len(scans[path][0]) for path in macro_files}
    # paper.tex is omitted from the discovered file-map inventory. Its
    # preamble still supplies macro definitions; views that inventory
    # actual prose separately scan its document body.
    definitions = macromap.parse_commands_tex(
        os.path.join(root, "paper.tex")) + [
        definition
        for path, _mentioned in assembly
        for definition in scans[path][0]
    ]
    # \\eat-style wrappers: a declared argument the live body never
    # uses. Their calls are blanked before any prose scan, so removed
    # content is not usage, not a heading, not anything.
    swallow = macromap.swallow_names(definitions)

    order = [path for path, _command in assembly if path not in macro_files]
    tokens = (mathmode.collect_tokens(root, order, swallow,
                                    include_root_body=True)
              if "notation" in want else [])

    for view in want:
        if view == "file_map":
            file_map.compile_file_map(
                root, assembly, macro_files, def_counts, swallow, stamp)
        elif view == "notation":
            notation.compile_notation(
                root, definitions, tokens, len(order) + 1, stamp)
        elif view == "numbers":
            try:
                numbers.compile_numbers(root, swallow, stamp)
            except ValueError as exc:
                die(str(exc))
        elif view == "terminology":
            try:
                terminology.compile_terminology(root, swallow, stamp)
            except ValueError as exc:
                die(str(exc))
        elif view == "labels":
            try:
                labels.compile_labels(root, swallow, stamp)
            except ValueError as exc:
                die(str(exc))
        elif view == "todos":
            try:
                todos.compile_todos(root, stamp)
            except (OSError, ValueError) as exc:
                die(str(exc))
        elif view == "patterns":
            try:
                patterns.compile_patterns(root, swallow, stamp)
            except ValueError as exc:
                die(str(exc))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
