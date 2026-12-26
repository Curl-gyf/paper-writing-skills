# Contract: patterns.md (machine view)

`patterns.md` is a disposable, approximate inventory of prose sentence
openers and literal TeX source-line lengths. Produce it with
`python compile.py patterns`; the result lives in
`$PAPER_ROOT/.copilot/compiled/patterns.md`. Regenerate after source edits;
never hand-edit it.

**Verdict: script-perfect for the stated extraction algorithm.** It counts
what the algorithm recognized, not every linguistic sentence, and it makes
no style, venue, or quality judgment.

## Sources and measurements

- Active body of `paper.tex` plus directly referenced `\input` and
  `\include` `.tex` files, once per source. Comments, preamble, nested
  inputs, and unassembled drafts are excluded. Unresolved direct inputs
  are listed.
- Sentence starts come from approximate prose cleanup and punctuation
  boundaries across lines in a paragraph. Math, figure/table content,
  code/drawing environments, and structural command lines are excluded.
  A directly included file inherits the inclusion site's excluded-environment
  state for sentence analysis; if included both inside and outside such an
  environment, it is analyzed once. Its source lines are always counted.
  Simple formatting commands retain their text and sentence punctuation.
  Punctuation inside braced arguments of other commands is ignored for
  sentence boundaries, including nested and multiline arguments. This
  removes many inline example and footnote boundaries, but can undercount
  prose enclosed in a custom command. Unexpanded macro starts are counted
  as skipped candidates. Common abbreviations and decimal points are
  protected. `No.` is protected only when the next token starts with a
  digit or letters followed by a digit; `No. We ...` keeps a sentence
  boundary. Other abbreviation boundaries may be wrong.
  Author-style citation commands at a sentence start are treated as
  unexpanded macro starts: the following source word is not counted
  as the first word, because the rendered author text is unknown.
- English starts use the first alphabetic word, case-insensitively;
  Chinese starts use only the first Han character, not word segmentation.
  Each occurrence keeps a source location and excerpt.
- Source-line length is the Unicode character count of a nonblank,
  comment-stripped active TeX line after trailing whitespace removal.
  Markup, indentation, and table lines count. This is not PDF line width.

## Format

1. Scanned sources and unresolved direct inputs.
2. Sentence-start frequency, skipped macro-start count, first location,
   and example evidence; then all recognized occurrences.
3. Source-line count, minimum/median/maximum, fixed descriptive bins,
   and up to ten longest source locations.
4. Explicit scan limits.

An empty table means no supported item was recognized in this scan scope.
Source line numbers are review locations, not durable identifiers.
