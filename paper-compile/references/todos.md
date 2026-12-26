# Contract: todos.md (machine view)

`todos.md` is a disposable inventory of configured draft markers in TeX
source. Produce it with `python compile.py todos` at
`$PAPER_ROOT/.copilot/compiled/todos.md`. Regenerate after source or marker
configuration edits; do not hand-edit the view.

**Verdict: script-perfect.** The view extracts literal matches and source
positions. It does not decide whether a comment is a problem in a published
PDF, and it does not emit G1 `PASS/WARN/FAIL` findings. The standalone
`check_todos.py` remains the G1 warning interface.

## Inputs and match rule

- Markers come from `$PAPER_ROOT/.copilot/config/g1.json` under
  `todo_markers`. The file and a nonempty list of nonempty strings are
  required. There is no second G2 marker configuration.
- Scan `paper.tex` and the `.tex` files returned by `texscan.discover_tex()`:
  root-level files and the `sections/` tree. Include comments, preamble,
  and unassembled drafts. This is intentionally broader than the active
  document body scanned by numbers, terminology, and labels.
- Match each configured marker case-insensitively as literal text. Preserve
  the original case. Like G1, record only the first occurrence of each
  configured marker on a line; different markers on one line get separate
  rows. The first unescaped `%` marks the LaTeX comment boundary.
- The G1 check and this view use the same `core/todoscan.py` extractor.
  Corresponding rows have the same marker, source file, line, and evidence.

## Format

1. `## Sources and markers`: scanned files and configured literal markers.
2. `## Frequency by configured marker`: matching-line count, comment count,
   and non-comment source count.
3. `## Occurrences`: configured marker, spelling in source, comment/source
   category, `file:line`, and source excerpt.
4. `## Scan limits`: scope and matching behavior.

An empty view states that no configured marker matched in the stated scan
scope; it does not claim that the paper has no unfinished work. Line numbers
are review locations and change after edits.
