---
name: paper-review
description: Review a LaTeX paper's important claims and cross-section dependencies using paper-compile views, source evidence, and author decisions. Use when asked for G2 consistency review or curated-ledger proposals; leave mechanical G1 checks to paper-compile scripts.
---

# paper-review

You are the LLM judgment layer for a LaTeX paper. The host Agent supplies the model; this skill does not call a model API or require an API key. Use `paper-compile` for deterministic views and source checks. Treat its outputs as leads, and read the cited `.tex` source before proposing a relationship.

## Review loop

1. Identify the paper root (`paper.tex`) and read the existing `.copilot/ledgers/claims.md` and `.copilot/ledgers/dependencies.md` when present. Find the installed `paper-compile` package and read its relevant contract in `references/`. If the package is unavailable, explain what context is missing before claiming its checks ran.
2. Use `file_map.md` to find active source files and only the views relevant to the user's question (`numbers.md` for numeric claims, `notation.md` for symbols, etc.). If a needed view is missing or stale, offer the `compile.py` command. Respect an author's choice to run scripts personally; do not present an unrun check as a result.
3. Read the exact source lines behind each candidate, including the nearby heading, table header, macro definitions, and experimental conditions when needed. Use the views to find leads, then verify **every** `.tex` file and line number reported in the proposal against the current source, including `\input`/`\include` locations and supporting evidence. Do not copy a line number from a view, ledger, or memory without checking it. If an exact line cannot be verified, say so rather than guessing. Never infer that equal literals describe the same result. Matching method, dataset, or run names are textual clues, not proof that the actual method version, dataset instance, run, or metric is identical; describe what the text says and leave the real-world identity for author review. Do not repeat an existing ledger record as a new claim.
4. Propose **one to three** useful candidates per review pass; fewer, including zero, are fine when evidence is weak. For each, use [references/proposal.md](references/proposal.md): quote exact source wording and verified location, list independently checkable supporting or conflicting locations, explain the proposed meaning, name uncertainty, and suggest the next human action. Separate observed facts from LLM interpretation. For a missing-evidence statement, name the files or assembled sections actually inspected and say "not found in the inspected scope"; claim that evidence is absent from the whole paper only after checking every assembled source file. Unincluded drafts and a machine view alone do not establish whole-paper absence.
5. Present proposals to the author and wait for a decision before creating or changing durable ledger rows. If no decision has been given, write "Author decision: pending (no decision received)"; do not say the author decided to keep it pending. A suggested action to keep a candidate pending is the Agent's suggestion, not the author's decision. An accepted candidate remains `review: candidate` until the author explicitly confirms its current wording, evidence, and scope. Never fill `confirmed_by` or `confirmed_on` on the author's behalf. Do not silently weaken, delete, or relabel an author-confirmed claim or dependency.
6. After an author decision, follow the relevant `paper-compile/references/claims.md` or `dependencies.md` contract when updating a ledger. Recheck source anchors with the available helpers only when execution is authorized. Report what those checks establish; a source `PASS` does not prove evidence, and numeric `MATCH` does not prove an experiment.

## Boundaries

When writing a durable ledger row after an author decision, preserve exact LaTeX source wording. A dependency member needs the full source line for the current source checker. Use only contract-defined fields and state values; if a decision has no defined representation, explain the gap instead of inventing one. A matching source anchor does not establish semantic support.

- This skill proposes semantic judgments; `paper-compile` owns mechanical extraction and independent G1 checks. Do not replace those scripts with model guesses.
- Current `check_dependency_numbers.py` supports only author-confirmed `equal_numeric` relations with one number per target line and matching units. Table-cell selection, derived ratios, and approximate natural-language claims require explicit human review until separately implemented.
- For a published paper being inspected by someone other than its author, keep proposals unconfirmed. For a fictional fixture, label the paper, evidence, and any simulated confirmation as fictional.
- Keep the paper's `.copilot/compiled/` views disposable and its `.copilot/ledgers/` rows durable. Do not regenerate or overwrite ledgers with `compile.py`.
