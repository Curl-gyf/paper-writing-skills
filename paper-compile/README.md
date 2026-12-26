# paper-compile

An Agent Skill that tracks the **writing state** of a LaTeX
paper through machine-compiled views — the file map (assembly order,
file roles, headings), math notation as actually used, numeric literals,
declared terminology, label connections, draft markers, and writing patterns.
Independent scripts provide G1 checks and limited G2 source/numeric checks.
Claims and dependencies have durable-ledger contracts; `paper-review`
guides LLM proposals and updates authorized by the author.

This directory **is** the skill package (`SKILL.md` at its root),
living in the `paper-writing-skills` monorepo beside its siblings
`paper-scaffold/` (section scaffolding, an empty stub) and
`paper-init/` (venue bootstrap under development) and `paper-review/`
(semantic review and author handoff). This graduation-project fork extends
the original luck-seu prototype; see the root README for attribution and installation.

## What it does

While a paper is being written, facts drift: a section moved to
another file, a file written but not yet `\input`, a symbol typed by
hand though a macro exists. The skill's whole job is to make that
drift visible:

- **Machine views** (regenerated wholesale by the compiler,
  gitignored in the paper repo):
  - `file_map.md` — file map: assembly order, file roles (classified
    by content, not name), headings per file, prose not yet included
    (the artifact other skills reference)
  - `notation.md` — math notation actually used; hand-typed
    duplicates of declared macros flagged
  - `numbers.md` — numeric literals as written, with counts and source locations
  - `terminology.md` — explicitly marked or author-declared terms, with original forms and source locations
  - `labels.md` — label definitions and reference connections, plus resolved numbers/pages when `paper.aux` is available
  - `todos.md` — configured draft markers, including comment/source classification and locations
  - `patterns.md` — approximate sentence-start frequencies and TeX source-line lengths

The `claims.md` and `dependencies.md` contracts define persistent records
in each paper. Local fictional pilots include candidates and a synchronization
relationship confirmed by the sample maintainer, including a change/review cycle.
These fixtures do not establish real experimental results. LLM updates are
subject to author authorization; no script confirms or rewrites a ledger.
The read-only `check_claim_sources.py` helper can flag a claim's
registered source wording changing; it does not judge evidence or
approve a claim.
The separate `check_dependency_sources.py` helper can check dependency
file/line/excerpt anchors; it does not confirm relations or compare numbers.
The first `check_dependency_numbers.py` comparator handles only
author-confirmed `equal_numeric` relations with current source anchors;
the pilot confirmation is explicitly fictional. No script approves a
relationship or maintains a ledger.

Against a paper repo, state lands in `$PAPER_ROOT/.copilot/compiled/`
(views).

## Design principles

1. **Minimality — the mechanical layer of writing state.** Machine
   views and machine checks in the core; judgment (style, venue,
   claim-hood) lives with the author, the ledgers, or the sibling
   `paper-init` skill.
2. **Pull-to-upgrade.** The skill is a self-contained package with
   no target-repo-specific content; consumers upgrade by pulling
   this repo (symlinked installs track the working tree live).
3. **The verdict rule.** A script may own an artifact only when its
   output is a mechanical function of its sources (extract, count,
   look up). Judgment belongs to ledgers maintained with the author.
4. **Views are disposable.** Views regenerate wholesale; curated ledgers
   are persistent, maintained with author decisions and never overwritten by compilation.

See the skill `CLAUDE.md` for the extension roadmap and history, and
the monorepo root `CLAUDE.md` for repo-wide conventions.

## Status

First-version implementation: seven views, eight independent G1 scripts
covering fourteen rules, and three G2 source/numeric helpers. `compile.py`
dispatches `core/` extraction and `views/` rendering using the Python standard
library. It does not run the checks automatically or generate ledgers.
Views and checks have been tried on external fictional fixtures and real-paper
copies; scope and parsing limits are documented per artifact. The local G2
pilot exercised candidate handling and one confirmed fictional numeric relation's
mismatch, stale-source and reconfirmation cycle. Broader effectiveness, cost
and repeatability remain to be evaluated; see `../DEVLOG.md` for history.

## Layout

- `SKILL.md` — the skill: session loop + artifact ownership
- `references/` — one format contract per artifact (the interop API)
- `scripts/` — the state compiler: `compile.py` (entry) +
  `core/` + `views/` modules
- `../paper-scaffold/` — the sibling section-scaffolding skill
  (empty stub)
- `../paper-init/` — venue-source capture and HTML extraction; adaptation under development
- `../paper-review/` — LLM candidate proposals and author-authorized ledger maintenance
- `../test/` — gitignored local sandbox (installed-shape skill links
  + corpus pointer); development corpus itself lives outside the
  repo at `~/Workspace/program/AMDB`

Paper sources and generated state are not bundled. For your own paper, use:

```bash
cd /path/to/paper-writing-skills/paper-compile/scripts
export PAPER_ROOT=/path/to/your/paper
python compile.py numbers
```

Generating all views also requires the configurations described in their
contracts (for example TODO markers). Local `../papers/...` examples in trial
notes refer to the developer's external workspace, not a required clone layout.
