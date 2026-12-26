# Contract: numbers.md (machine view)

`numbers.md` is a disposable inventory of numeric literals in the
assembled LaTeX paper. The producer is `python compile.py numbers`; the
result lives at `$PAPER_ROOT/.copilot/compiled/numbers.md`. Regenerate
it after source edits; do not hand-edit it.

**Verdict: script-perfect.** Extraction, counting, and source lookup are
mechanical. This view does not infer which literals denote the same
metric, compare claims, or report an inconsistency. Those relations
belong to an author/LLM-maintained ledger in a later build round.

## Sources

- The active body of `paper.tex`, between `\begin{document}` and
  `\end{document}`, plus directly referenced `\input` / `\include`
  `.tex` files. Each source file is scanned once; unassembled drafts,
  comments, preamble, bibliography, and style files are excluded.
- An unresolved direct input is listed in the view. The numbers view
  does not replace the independent G1 input-file check.
- Nested inputs and macro-expanded values are not scanned in this
  first version. The view lists its scanned sources and limitations.

## Format

1. `# Numbers (literal inventory)` and a sentence explaining that
   numeric relationships are not judged here.
2. `## Scanned sources`: source paths and any unresolved direct inputs.
3. `## Frequency by original spelling`: literal, count, first scanned
   source position. Counts group exact original spellings.
4. `## Occurrences`: one row per source occurrence, with original
   spelling, parsed decimal text, unit (`%` or blank), `file:line`,
   and a short source excerpt.
5. `## Scan limits`: explicit first-version boundaries.

Supported literals are integers, decimals, optional signs, and an
immediately adjacent LaTeX percent sign (`\%`). A source expression
such as `$6.2\pm0.9$` produces two rows with the shared source
context. The view preserves `0.9` and `0.90` as different original
spellings; it does not convert units. Number words, scientific
notation, ranges, and figures hidden behind macros are outside the
first-version scope. Digits in identifiers may appear as noise.
Numeric arguments of recognized layout commands, including
`\rotatebox{90}` and `\cmidrule(lr){3-7}`, are excluded.

If no literals are recognized, the view states that none were found
*within the scanned sources and supported forms*. This is not a claim
that the paper contains no numbers. Source line numbers are locations
for review, not durable ledger identifiers.
