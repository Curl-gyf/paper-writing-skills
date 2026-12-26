# scripts/ — the state compiler

Paper sources and trial fixtures are external to this tool repo. Any
`../papers/...` paths in trial records are local workspace examples, not
bundled directories. Use `PAPER_ROOT=/path/to/your/paper`; historical AMDB
paths below describe the original prototype's verification environment.

`compile.py` is the state compiler entry point. The G1 check scripts
are separate command-line tools. The compiler implementation lives in
two packages, one job per module:

| Path | Job |
|---|---|
| `compile.py` | CLI contract (views, exit codes), root resolution, hardening, dispatch |
| `core/texscan.py` | reading the .tex sources: comment stripping, .tex discovery, assembly order |
| `core/mathmode.py` | math segmentation ($...$, \(...\), \[...\], display envs) + tokenization |
| `core/macromap.py` | macro-source files → definitions + macro-source classification |
| `core/copilot.py` | .copilot/ output: atomic view writes + diagnostics |
| `views/file_map.py` | the file-map view: assembly order, roles, heading scan |
| `views/notation.py` | the notation view: policy lists, normalization, folding, rendering |
| `core/numscan.py` | numeric-literal extraction from the active document and direct inputs |
| `views/numbers.py` | the numbers view: frequencies and source evidence |
| `core/termscan.py` | extraction of explicitly marked and author-declared terms |
| `views/terminology.py` | the terminology view: counts, sections, and source evidence |
| `core/labelscan.py` | TeX label/reference extraction and optional aux number/page lookup |
| `views/labels.py` | the labels view: definitions and reference connections |
| `core/todoscan.py` | shared G1/G2 configured marker extraction |
| `views/todos.py` | the TODO view: counts, comment category, and evidence |
| `core/patternscan.py` | approximate sentence starts and TeX source-line lengths |
| `views/patterns.py` | the patterns view: frequencies and line-length distribution |

Structure rules (author ruling, 2026-11-02): `core/` is
view-agnostic machinery; `views/` holds one module per machine
view. Bare-name scripts at this level are the only public
interfaces — everything under `core/` and `views/` is import-only.
Views take their inputs from compile.py and core/, never from each
other's output. The skill directory is symlinked as a whole, so the
packages resolve from any installed location.

**Map-first pipeline, no hardcoded file names** (author ruling,
2026-11-02): discovery and content classification run before any
view. `commands.tex` / `keywords.tex` style names are corpus
conventions, not contracts — a file is a macro source iff it holds
definitions and no prose sentences (the walk in `macromap.scan_file`);
everything else is prose. `paper.tex` stays the one name the skill
assumes: it is the documented anchor of the paper root.

**Swallow blanking** (author ruling, 2026-11-02): a macro whose
live definition takes an argument the body never references
(`\eat`-style; `\warn`/`\revise` reference `#1` and keep content)
has its `\name{...}` calls blanked — spaces, newlines preserved —
in `macromap.read_content`, the single content reader every prose
scan goes through. Removed content is not usage, not a heading,
not anything. One braced argument only (a multi-arg swallow macro's
later arguments stay visible: under-blanking is the safe
direction); an unclosed argument is noted and left as-is. Empty
definition bodies `{}` are real definitions (the macro expands to
nothing) — a walker bug that silently dropped them (falsy-body
check) was fixed with this ruling; AMDB recovered `\eat` and
`\copyrightspace` (610 → 612 definitions).

**Notation scans the root document body**: for notation only,
`paper.tex` is also scanned between its active `\begin{document}` and
`\end{document}` markers. Its preamble remains a source of macro
definitions, not prose. Discovered prose files continue to be scanned
separately, so content in `\input` / `\include` files is not lost when
the root file is scanned.

Machine views land in `$PAPER_ROOT/.copilot/compiled/`. Independent G1
check scripts also live here and are not invoked by `compile.py`.

`python check_dependency_sources.py` is a separate, read-only G2 helper.
It checks whether each file, line, and exact source excerpt in
`$PAPER_ROOT/.copilot/ledgers/dependencies.md` still matches the current
`.tex` source. It checks anchors even for `candidate` rows, but does not
confirm their relationship or compare values. The JSON report includes
`relationship_checked: false`. `PASS` / exit `0` means all source anchors
match, `WARN` / exit `1` means at least one is missing or changed, and
`ERROR` / exit `2` means the paper root, ledger, or member format cannot
be read. This is not a G1 check or a `compile.py` view.

`python check_claim_sources.py` is a separate, read-only G2 helper. It
checks each single-line `verbatim` quotation in
`$PAPER_ROOT/.copilot/ledgers/claims.md` against its recorded relative
`.tex` `source` path and line. A quotation may occupy part of a longer
source line. It reads raw TeX source; it does not expand macros, follow a
moved sentence, evaluate supporting evidence, or change `review`.
The JSON report says `evidence_checked: false`. `PASS` / exit `0` means
all recorded source anchors match, `WARN` / exit `1` means a source is
missing or its wording changed, and `ERROR` / exit `2` means the paper
root or ledger cannot be read as required. The test paper has one
matching fictional claim and one deliberately stale fictional claim.
This is not a G1 check or a `compile.py` view.

`python check_dependency_numbers.py` is the first narrow G2 numeric
comparison tool. It reads the author-maintained dependencies ledger and
uses the same numeric-literal extractor as the `numbers` view. Only a
current `review: author-confirmed` record with
`relation_type: equal_numeric` and matching source excerpts is compared.
`candidate` / `needs-review` are skipped; changed excerpts are `STALE`;
missing or ambiguous literals are `UNAVAILABLE`. It never decides
whether the relationship or experiment is true, and never edits the
ledger. JSON `PASS` means all compared records match, `WARN` means a
mismatch or a record that cannot safely be compared, `SKIP` means no
record was compared, and `ERROR` means bad input. Exit codes are `0`
for `PASS` / `SKIP`, `1` for `WARN`, and `2` for `ERROR`. This tool is
separate from `compile.py` and the G1 scripts.

`python compile.py numbers` builds the numeric-literal inventory. It
records spellings, counts, and locations without deciding which values
must agree. Its format and scan limits are in `references/numbers.md`.

`python compile.py terminology` builds a term-use inventory from `\kw{...}`
markers and an optional paper-local `.copilot/config/terminology.json`.
The config maps literal spellings and command names to author-declared terms;
the view records variants and locations without judging which is correct.
See `references/terminology.md` for its schema and scan limits.

`python compile.py labels` builds a source label/reference inventory. If
`paper.aux` exists, it also reads resolved numbers and pages; otherwise the
view marks them unavailable. This does not run `check_references.py`. See
`references/labels.md` for the format and boundaries.

`python compile.py todos` builds a source marker inventory from the same
`g1.json` markers and extractor as `check_todos.py`. It includes comments,
preamble, and unassembled drafts; see `references/todos.md`.

`python compile.py patterns` builds approximate prose sentence-start
frequencies and literal TeX source-line length distributions. It makes no
style verdict; see `references/patterns.md` for the exact boundaries.

## Independent G1 checks

The G1 check scripts below are standalone tools. `compile.py` does not
run them; run only the check you need. They print a JSON report. For
these checks, exit code `0` means no findings, `1` means one or more
findings (including warnings), and `2` means an execution error.

| Script | What it checks |
|---|---|
| `check_todos.py` | Configured draft markers in TeX source, matched case-insensitively as literal text, including comments |
| `check_references.py` | Duplicate labels, undefined references, unused labels, and labels outside configured prefixes |
| `check_citations.py` | Missing citation keys, unused entries, duplicate keys, and missing required `@article` fields |
| `check_inputs.py` | Missing active `\\input` / `\\include` targets |
| `check_figures.py` | Missing local image files named by `\\includegraphics` |
| `check_figure_captions.py` | Non-empty captions in `figure` / `figure*` environments (`FIG-002/WARN`) |
| `check_table_captions.py` | Non-empty captions in `table` / `table*` environments (`TABLE-001/WARN`) |
| `check_symbols.py` | Hand-typed notation that duplicates a declared macro (`SYMBOL-001/WARN`) |

From Git Bash, set the paper root once, then run a check by its bare name:

```bash
cd "/path/to/paper-writing-skills/paper-compile/scripts"
export PAPER_ROOT="/path/to/your/paper"
python check_figure_captions.py
```

`check_symbols.py` reads the generated notation view, so refresh that view
first when the paper's notation source has changed:

```bash
python compile.py notation
python check_symbols.py
```

**Current status:** seven machine views, eight independent G1 scripts and
three G2 helpers are implemented. Checks run separately; compilation never
rebuilds ledgers. See `../../DEVLOG.md` for subsequent user-run observations.

**Original prototype verification history** (2026-11-01; split into modules and
focused on notation, map-first, then trimmed to the simplest set —
all 2026-11-02). `compile.py` now builds `file_map`, `notation`, and
`numbers`, `terminology`, `labels`, `todos`, and `patterns`; the CLI knows only the built set. Curated ledgers land
contract-first: the contract arrives with the artifact
(`references/` holds built contracts only; the earlier spec drafts
live in git history). Verified against the AMDB corpus
(`test/amdb` sandbox): CLI contract (unknown view exits 2), all
invocation paths (PAPER_ROOT env, CWD with paper.tex, symlinked
install), a row-by-row review of the AMDB notation table after the
exclusion rules landed (53 rows → 17, all 12 duplicate signals
kept), a byte-differential of the notation view across the
map-first rework (rows and duplicates identical; only the view's
own source description changed), and a synthetic corpus exercising
swallow blanking (eaten math, eaten heading, keep-macro contrast).
Written fresh: the global skills and their Supervisor-Skills
upstream hold nothing reusable (checked 2026-11-02); the MACRO
predecessor stays consultable-but-uncopied without a stated reason.

**Language ruling** (author, 2026-11-02): Python, standard library
only, Python >= 3.9, split into single-job modules — the entry
point stays small. Readability is part of the contract: the verdict
rule grants a script an artifact only as a mechanical function of
its sources, and the author must be able to audit that.

**Notation content ruling** (author, 2026-11-02): three classes are
not the paper's notation and never become table rows — standard
math symbols (`STANDARD_SYMBOLS` in `views/notation.py`: operators,
relations, arrows, dots, delimiters, log-like names, named
constants), a font switch applied to two or more letters
(`\mathit{type}` — prose emphasis), and `\kw{...}` carrier macros
(handled by the terminology view). A hand-typed standard
symbol still reaches the duplicate section when a declared macro
expands to it: that is a typing-consistency signal, independent of
notation-hood.

Contract (all subject to the verdict rule):

- `python3 scripts/compile.py [view ...]` — views: `file_map`,
  `notation`, `numbers`, `terminology`, `labels`, `todos`, `patterns`
  (default: all). Unknown view → exit 2.
- Paper-root resolution: `PAPER_ROOT` env, else the CWD when it
  holds `paper.tex`, else die. The skill is a standalone package —
  no repo-relative derivation.
- File scope is layout-agnostic and name-free: root-level `*.tex`
  plus a `sections/` tree when one exists (the two layouts of the
  AMDB development corpus, linked as `test/amdb` in the sandbox),
  except `paper.tex` (the root anchor). Roles are classified by
  content: macro source (definitions, no prose sentences) vs prose
  — see the map-first ruling above and `references/file_map.md`.
- Missing sources are notes in the report, not errors; the `.tex`
  sources are always authoritative.
- Hardening carried over from the predecessor (proven by its
  disk-fill incident): an `RLIMIT_FSIZE` write cap, atomic
  same-directory temp writes cleaned up on error/interrupt, and one
  coordinate space for all math spans (blanked, never cut) so the
  notation table is true reading order.
