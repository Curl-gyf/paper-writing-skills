---
name: paper-init
description: Venue bootstrap under development. Source and rule format drafts plus a single-source capture helper await user-run verification; automatic extraction, template parsing and rule activation are not implemented.
---

# paper-init

Mission: venue bootstrap — the venue-side
counterpart of the sibling `paper-compile` (writing-state
tracking). The student owning the graduation project designs and
builds it; the surrounding conventions (one directory per skill,
`.copilot/` state root, additive-only ledger contracts) are recorded
in the monorepo root `CLAUDE.md`.

## G3 design drafts

The following references define proposed data formats; they do not
activate automatic extraction, validation, or checks:

- [sources.md](references/sources.md): source versions, capture state and evidence locations.
- [rules.md](references/rules.md): extracted candidates, classification, review and activation boundaries.

## Single-source capture helper (one HTML capture user-validated)

[scripts/README.md](scripts/README.md) documents fetch_source.py, which
saves a user-selected HTTPS HTML/PDF source and its provenance record.
Respect the user's choice to run Python personally; provide the command
instead of executing it. Source capture does not verify official policy,
extract rules, or enable checks. One ICML 2027 HTML capture returned CAPTURED/0
in the user's run; other paths remain unverified. See scripts/README.md.

Do not treat draft formats, manual examples, or the capture helper as a
completed automatic venue-adaptation pipeline.

## Offline HTML extraction helper (one section user-validated)

scripts/extract_html.py selects an explicitly named heading section from
a captured local HTML source. It checks the source digest, preserves raw
files, and writes versioned JSON units and a Markdown preview with source
line spans and heading paths. It does not infer policy applicability or
extract rules. Follow scripts/README.md and the user's personal execution
preference. One ICML 2027 section extraction returned EXTRACTED/0 with 32
units in the user's run; other extraction paths remain unverified.
