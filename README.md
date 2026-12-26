# paper-writing-skills

Agent Skills for the academic writing loop, maintained as one monorepo.
This [development fork](https://github.com/Curl-gyf/paper-writing-skills)
extends the [luck-seu prototype](https://github.com/luck-seu/paper-writing-skills)
for an undergraduate graduation project on LLM-and-script collaborative
academic-writing consistency review. Work is ongoing; see `DEVLOG.md`.

项目架构、实现思路与当前进度见 [项目架构与开发进度](docs/项目架构与开发进度.md)。

| Skill | What it does | Status |
|---|---|---|
| `paper-compile` | Tracks a LaTeX paper's writing state through file map and six G2 machine views: notation, numbers, terminology, labels, todos, patterns | seven machine views checked; two ledger formats and fictional candidates exist; narrow numeric comparison was user-validated on simulated-confirmation fixtures |
| `paper-review` | Uses the host Agent's LLM to propose G2 claims and cross-section dependencies, then hands decisions to the author | first-version candidate discovery, authorized ledger updates and change review tried on fictional papers; Qwen Code and initial Codex read-only replies inspected, not a general reliability evaluation; no standalone model API runner or author UI |
| `paper-scaffold` | Section scaffolding: lays a structural skeleton per section under `.copilot/scaffold/`, filled in and merged into the section file via paper-compile's file map | empty stub |
| `paper-init` | Venue bootstrap: capture source versions and extract located HTML text; rule adaptation under development | source/rule format drafts, capture/cache and offline HTML extraction helpers exist; one ICML HTML capture, cache reuse and 32-unit extraction user-validated; automatic rule extraction, template parsing and activation not implemented |

## Install

Install the entire Skill directories, including `references/` and `scripts/`.
`paper-review` also needs `paper-compile` to read its contracts. The host
Agent supplies the LLM; these Skills are not tied to Qwen or a separate API key.

### Codex

Copy or symlink `paper-compile` and `paper-review` into
`<working-directory>/.agents/skills/` (project scope), or
`~/.agents/skills/` (user scope). For example, in PowerShell, from this repo:

```powershell
$destination = 'C:/path/to/working-directory/.agents/skills'
foreach ($name in @('paper-compile', 'paper-review')) {
    if (Test-Path -LiteralPath (Join-Path $destination $name)) {
        throw "Skill already exists; review it before replacing: $name"
    }
}
New-Item -ItemType Directory -Path $destination -Force | Out-Null
foreach ($name in @('paper-compile', 'paper-review')) {
    Copy-Item -LiteralPath $name -Destination (Join-Path $destination $name) -Recurse
}
```

Open a new Codex conversation in that working directory and explicitly ask
to use `$paper-review`. Confirm the loaded `SKILL.md` path; restart Codex if
the Skill does not appear. CLI/IDE users can also find it with `/skills` or `$`.
Copies are snapshots: later repo changes require an explicit copy update.
Local Codex discovery and two claim proposals followed by ledger deduplication
were observed in user-provided replies; full tool traces have not been audited.

### Qwen Code

Qwen Code can load the Skill directories in this repository without copying
them. In the paper project's `.qwen/settings.json`, point `skills.directories`
to the absolute path of this repository (use forward slashes on Windows):

```json
{
  "skills": {
    "directories": ["C:/path/to/paper-writing-skills"]
  }
}
```

Start Qwen Code from the paper root after configuring its model access. Inside
Qwen Code, use `/skills` to confirm `paper-compile` and `paper-review` are
listed, then invoke `/paper-review` for a G2 review. The repository also
also contains `paper-init` (under development) and `paper-scaffold` (stub),
which may appear in the list. This is
Qwen Code's Skill discovery setting, not a model API key; the paper-review
Skill does not call a model API itself. A local example is in
`../papers/test-paper-prototype/.qwen/settings.json` in the developer's local
workspace, not included in a clone of this repo; create your own configuration
using the generic path above. Qwen Code 0.30.6 discovered
both Skills there in the user's `/skills` list. A first Qwen-hosted review
pass produced a traceable fictional CLM-001 proposal but misstated an assembly
line and overstated its scan scope. After the Skill guidance was tightened,
the user's second-pass screenshots showed the corrected line and bounded scan
scope through the conclusion. The ledger stayed a candidate. The response
did not include a separate author-decision field, and Qwen Code reported two
auto-saved memories; see `DEVLOG.md`.

### Claude Code

Symlink a skill directory into `~/.claude/skills/` (personal) or
`<paper-root>/.claude/skills/` (per paper repo):

```bash
ln -s /path/to/paper-writing-skills/paper-compile ~/.claude/skills/paper-compile
ln -s /path/to/paper-writing-skills/paper-review ~/.claude/skills/paper-review
```

Against a paper, state lands in that paper's `.copilot/compiled/`
(views, disposable, gitignore them). Durable claims and dependencies live
under the paper's `.copilot/ledgers/` and are never regenerated by the compiler.
The local fictional pilot has candidate records and one maintainer-confirmed
numeric relationship whose mismatch/change/reconfirmation cycle was exercised.
This confirms a fictional synchronization constraint, not a real experiment.
Ledger updates require author decisions; scripts do not approve records.
`paper-review` needs `paper-compile` available to read its view and ledger
contracts; installing only the reviewer will not provide those sources.

## Development

- Paper sources, trial notes and captured venue materials stay outside this
  tool repo. Paths such as `../papers/...` and `../g3-workspaces/...` in local
  trial records describe the developer's workspace; those directories are
  not bundled. Set `PAPER_ROOT=/path/to/your/paper` for paper tools and choose
  an external `--output /path/to/venue-workspace` for G3 material capture.
- One directory per skill; shared conventions in the root
  `CLAUDE.md` (Conventional Commits, verdict rule, additive-only
  ledger contracts).
- `test/` is a gitignored local sandbox: skills linked at
  `test/.claude/skills/` in the installed shape, `test/amdb`
  pointing at the real corpus outside the repo.
- Synthetic fixtures are deliberately out of scope for the prototype
  (author ruling, 2026-11-02); `test/` holds only machine-local links
  and disposable state, and the compiler is verified against the real
  corpus plus disposable out-of-repo synthetic runs (see
  `paper-compile/scripts/README.md`).
