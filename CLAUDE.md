# paper-writing-skills

Agent Skills for academic paper writing, maintained as one monorepo:
**one directory per skill, one repository for all**. This undergraduate
graduation-project fork extends the luck-seu prototype. The host Agent
supplies the LLM; the workflow is not tied to Claude Code or Qwen Code.

- `paper-compile/` — seven machine views, independent G1 checks, claims
  and dependencies contracts, source-anchor helpers and a narrow numeric checker
- `paper-scaffold/` — section scaffolding: per-section structural
  skeletons under `.copilot/scaffold/`, merged into the section
  file via paper-compile's file map (empty stub)
- `paper-init/` — venue bootstrap under development: source/rule drafts,
  source capture/cache and offline HTML extraction; rule generation and activation pending
- `paper-review/` — G2 semantic review using the host Agent's LLM;
  proposes evidence-backed claims/dependencies for author decisions,
  consuming `paper-compile` views without owning mechanical extraction

## Git conventions

Every commit message follows [Conventional Commits 1.0.0](
https://www.conventionalcommits.org/en/v1.0.0/):

    <type>(<scope>): <short imperative summary>

    [optional body: motivation and what changed, wrapped at ~72]

- Types: `feat` `fix` `docs` `style` `refactor` `perf` `test` `build`
  `ci` `chore`. Scope names the skill touched (`paper-compile`,
  `paper-scaffold`, `paper-init`, `paper-review`) or `repo` for shared files; omit
  when unclear.
- Summary: imperative mood, lowercase, no trailing period, under ~50
  characters when possible.
- Commit only when the author asks; split into small logical units.
- End every commit message created by Claude Code with:

      Co-Authored-By: Claude Code <noreply@anthropic.com>

- PR descriptions end with:

      🤖 Generated with [Claude Code](https://claude.com/claude-code)

The development fork is `Curl-gyf/paper-writing-skills`; the prototype
source is `luck-seu/paper-writing-skills`. Verify `git remote -v` before
any push; commit and push only when the author asks.

## Layout & install

- Each top-level directory is one skill (`SKILL.md` at its root).
  See README.md for Codex (`.agents/skills/`), Qwen Code and Claude Code
  installation. Copy-based installs need explicit updates; symlinks follow the repo.
  Install = symlink the skill directory into `~/.claude/skills/<name>`
  (personal, all projects) or `<paper-root>/.claude/skills/<name>`
  (per paper repo; takes precedence over the personal level).
- `test/` — **gitignored local sandbox**: links the skills at
  `test/.claude/skills/` in the installed shape and points
  `test/amdb -> ../../AMDB` at the real development corpus, so basic
  tests run without touching the corpus or the global config.
- Paper sources, trial notes and venue workspaces stay OUTSIDE this repo.
  Local `../papers/` and `../g3-workspaces/` examples are not bundled;
  use your own `PAPER_ROOT` and output paths. The original development corpus was at
  `~/Workspace/program/AMDB` — an svn-severed copy of a real paper;
  it must never interact with its upstream repo, and it never enters
  version control here. Skill state output lands in the target
  paper's `.copilot/` (views disposable, ledgers durable).

## Standing rules (all skills)

1. **The verdict rule.** A script may own an artifact only when its
   output is a mechanical function of its sources. Judgment belongs
   to ledgers maintained with the author.
2. **Ledger contracts only extend, never break.** Skills are
   consumed via live symlinks into the dev clone; a format change
   that renames/removes fields breaks every existing paper repo's
   ledgers. Additive changes only; breaking moves require a
   with-the-author migration.
3. **One interface: the documented `.copilot/` layout.** No
   target-repo-specific content may live in this repo; skills
   upgrade by pulling it.
