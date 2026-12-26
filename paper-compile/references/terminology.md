# Contract: terminology.md (machine view)

`terminology.md` is a disposable inventory of explicitly marked or
author-declared terminology in the assembled LaTeX paper. The producer is
`python compile.py terminology`; the result lives at
`$PAPER_ROOT/.copilot/compiled/terminology.md`. Regenerate it after source or
declaration edits; do not hand-edit it.

**Verdict: script-perfect.** Extraction, counting, and source lookup are
mechanical. The view does not infer synonyms, decide the preferred wording,
or claim that an empty inventory means the paper has no terminology.

## Declarations

- `\kw{term}` in the scanned source is an explicit marker and needs no
  configuration. Its braced text is the term name unless a configured
  spelling maps it to a declared term.
- Optional `$PAPER_ROOT/.copilot/config/terminology.json` is an
  author-supplied mapping. Example:

  ```json
  {
    "terms": [
      {
        "term": "CheckList",
        "spellings": ["CheckList"],
        "commands": ["name"]
      }
    ]
  }
  ```

  `term` names the row; `spellings` are literal text, matched without
  case sensitivity at whole-word boundaries; `commands` are LaTeX command
  names without the backslash. Values are not regular expressions. The
  author confirms each mapping; the script does not inspect a macro's
  definition to infer its meaning. Empty or ambiguous declarations are
  rejected. If the file is absent, the view says that only `\kw` markers
  were counted.

## Sources and format

The producer scans the active `paper.tex` document body and directly
referenced `\input` / `\include` `.tex` files once each. Comments, preamble,
bibliography, and unassembled drafts are excluded. Unresolved direct inputs
are listed. Nested inputs and text produced only by macro expansion are
outside this version's scope.

The view contains scanned sources and declaration status, a per-term count
with exact original spellings or command calls and section names, a row for
each occurrence with `file:line` and source excerpt, and scan limits.
`\section` and `\subsection` headings supply section names, including
headings that contain nested braced macro calls. The source spelling of a
heading is preserved rather than macro-expanded. A direct input
inherits the heading visible at the call site. A `\kw` marker that also
matches a configured spelling counts once. The source line is a review
location, not a durable identifier.
