# Contract: labels.md (machine view)

`labels.md` is a disposable inventory of label definitions, reference
connections, and optional LaTeX-resolved numbers and pages. The producer is
`python compile.py labels`; the output is
`$PAPER_ROOT/.copilot/compiled/labels.md`. Regenerate after editing sources
or recompiling the paper; never hand-edit this view.

**Verdict: script-perfect.** The producer extracts and looks up source facts.
It does not issue G1 `PASS/WARN/FAIL` findings, judge label quality, or infer
a missing label merely because an aux entry is absent.

## Inputs

- Active `paper.tex` document body and its directly referenced `\input` /
  `\include` `.tex` files, each scanned once. Comments, preamble, unassembled
  drafts, and nested TeX inputs are excluded. Argument-swallowing macros
  recognized by the compiler are blanked before scanning.
- `\label{key}` definitions and targets of `\ref`, `\eqref`, `\pageref`,
  `\autoref`, `\cref`, and `\Cref`. Comma-separated targets are listed
  individually at the same source line. Empty keys are listed as skipped.
- Optional `paper.aux` in the paper root, and existing auxiliary files it
  references with `\@input`. For `\newlabel{key}{{number}{page}...}`, only
  the first two fields are read. Later definitions of the same aux key
  replace earlier values, following aux command order. Paths outside the
  paper root are not followed.

The view records scanned TeX and aux files, missing inputs, and aux status.
If `paper.aux` is missing, numbers and pages are reported as unavailable;
source definitions and references still appear. If an aux file predates any
scanned TeX source, the status is stale and resolved values are marked as
such. A partial aux read is also disclosed. The user should refresh a stale
or partial LaTeX build before treating numbers and pages as current.
`current` is only a file timestamp check; it cannot prove that a TeX engine
produced the aux files or that cross-references have settled.

## Format

1. `## Sources and aux status`: scanned sources, aux files/status/notes,
   unresolved direct inputs, and skipped empty keys.
2. `## Label definitions`: one row per source definition with key,
   `file:line`, reference count, number, page, and source evidence.
3. `## Reference connections`: one row per target with command, key,
   source `file:line`, all matching definition locations or `no source
   definition`, and evidence.
4. Optional `## Aux-only keys`: aux entries without a definition in the
   scanned sources; these may be stale or outside the current scan scope.
5. `## Scan limits`: a reminder of what was not parsed.

The view uses source positions for review, not durable identifiers. The
independent `check_references.py` continues to own G1 findings for duplicate
labels, undefined references, unused labels, and prefix rules. `file_map.md`
continues to own the file assembly map.
