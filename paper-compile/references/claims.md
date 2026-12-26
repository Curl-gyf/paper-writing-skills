# Contract: claims.md (curated ledger)

`claims.md` records important claims in a paper, their source wording, evidence state, and author review. Its target location is `$PAPER_ROOT/.copilot/ledgers/claims.md`. Unlike the machine views in `.copilot/compiled/`, this file is durable, should be tracked by the paper repository, and must not be regenerated or overwritten by `compile.py`. The `test-paper-prototype` example contains two explicitly fictional, unconfirmed candidate claims, one with an intentionally stale source anchor.

**Owner: author, with LLM proposals.** A script may help locate a source sentence or highlight a change; it cannot decide which sentences deserve a record, assign evidence status, or approve a claim. This contract defines the format, not an automated claim extractor or reviewer.

## Format

Copy a claim's verbatim wording from the current .tex source, preserving LaTeX characters such as the backslash in \%. The status and review values defined below are the only allowed values in this version. Do not invent a value such as withdrawn; if an author decision cannot be represented, report the gap before extending the contract.

The file starts with `# Claims ledger`. It may contain a short introductory note. An empty ledger has no claim headings. Each added claim uses a stable `## CLM-001` style heading and these fields in order:

```markdown
## CLM-001
- verbatim: <exact wording copied from the paper>
- source: <paper-root-relative .tex path:line, with section or brief context>
- status: placeholder
- support: <missing evidence, who will check it, and the next action>
- review: candidate
- confirmed_by:
- confirmed_on:
- note: <optional question, scope, or proposed status>
```

The angle brackets above are instructions, never valid claim content. A real record must have a `verbatim` quote and `source` that the author can find in the paper. `CLM-001` is an example ID; assign the next unused ID for each new record and never reuse an old ID after source lines move or a record is removed. `note` may be omitted when there is nothing to add. Record the path relative to the paper root; line numbers aid location but are not stable identifiers.

## Field meanings

| Field | Meaning |
|---|---|
| `verbatim` | Exact paper wording captured for this record; after author review, preserve what was confirmed until a new review. Do not silently paraphrase it. |
| `source` | Source file, line, and section or short context. |
| `status` | `placeholder` = key fact or evidence missing; `planned` = future work; `built` = stated ability implemented; `proven` = specific evidence supports the stated result or fact within its stated scope. |
| `support` | For `placeholder`, what is missing and who will check it; for `planned`, the plan and the fact that it is not yet implemented; for `built`, a checkable implementation location; for `proven`, specific supporting evidence and relevant conditions. Do not invent a path or result. |
| `review` | `candidate` = not yet author-confirmed; `author-confirmed` = author checked current wording and support; `needs-review` = previously confirmed wording or support may be stale. |
| `confirmed_by` / `confirmed_on` | Most recent author identifier and confirmation date (`YYYY-MM-DD`). Both are blank for a never-confirmed candidate. With `needs-review`, they describe the **previous** confirmation, not approval of the current paper text. |
| `note` | Optional scope, open question, reason for re-review, or LLM proposal. |

An `author-confirmed` row must have both `confirmed_by` and `confirmed_on`. A `candidate` that has never been confirmed leaves both blank.

Only treat `status` as a current, author-backed judgment when `review: author-confirmed` **and** the quoted wording and support still match the paper and its evidence. A `needs-review` row keeps its earlier `verbatim`, `support`, and confirmation fields as audit clues until the author resolves the change. The old `status` is then historical. A tool may propose a difference, but it must not rewrite the ledger. The author decides whether to correct the paper, update evidence, change the claim, or reconfirm it; reconfirmation updates the review fields and date.

If a sentence mixes an implemented ability with an unverified effect, split it into separately reviewable claims or ask the author to revise the sentence. A `built` implementation does not prove a claimed experimental improvement. Cross-section requirements such as “abstract and conclusion numbers must agree” belong to the later `dependencies` ledger, not to an automatically inferred relationship here.

## Creation and change rules

- Create an empty ledger once, by hand in this first version. Do not prefill it with fictional claims or mechanically extracted sentences.
- Keep it separate from generated machine views. Recompiling views must leave it unchanged.
- When wording or evidence changes, ask the author to mark the row `needs-review` and note the reason. An LLM can propose the change; an author makes the decision. Do not silently weaken, delete, or relabel an author-confirmed claim.
- Preserve ledger history in the paper repository. Extend this contract by adding fields; changing or removing existing fields requires a migration with the author.

This first version has no initialization script, claim selection automation, or semantic verification test. The `test-paper-prototype` ledger contains two intentional G2 fixtures marked `candidate` / `placeholder`; neither is a real research result. Its other `.tex` errors are independent G1 test fixtures.

The separate `check_claim_sources.py` helper only checks whether each recorded single-line `verbatim` text still occurs at its `source` file and line. The quotation may be a substring of a longer source line. The script does not expand TeX macros, relocate moved sentences, inspect `support`, evaluate `status`, or change `review`. A matching anchor is `PASS` / exit `0`; a missing or changed source is `WARN` / exit `1`; invalid or unreadable input is `ERROR` / exit `2`. The report explicitly says `evidence_checked: false`. In `test-paper-prototype`, CLM-001 is a matching fictional fixture and CLM-002 is an intentionally stale fictional fixture. Neither is an author-confirmed research claim.
