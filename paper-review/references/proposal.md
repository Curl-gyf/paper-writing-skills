# G2 proposal and author handoff

Before presenting a proposal, check source wording and line numbers against the current .tex files, preserving characters such as the backslash in \%. If an accepted dependency becomes a ledger row, its member anchors must contain full source lines. Do not propose a ledger field or state value outside the relevant contract as if it already exists.

Use this format in the Agent's response before changing a ledger. It is a review packet, not a machine view or a new ledger schema. Keep IDs provisional until the author accepts a new record; refer to an existing `CLM-xxx` or `DEP-xxx` when reviewing one.

| Field | Required content |
|---|---|
| Target | `claim` or `dependency`; existing ledger ID if any. |
| Exact source | Paper-root-relative `.tex` path, line, and verbatim wording or source excerpt. Recheck the line against the current file before reporting it; if the line cannot be verified, mark it unverified and ask the author to locate it. |
| Evidence read | Verified source locations and the particular facts they show. Recheck line numbers for assembly commands, headings, tables, and macro definitions too. Name a relevant view separately as a locator, not as proof of semantic support. Report matching names as matching text, not as verified identical experimental conditions. |
| Proposed interpretation | The claim's significance or the possible relationship between locations, including metric, dataset, run, group, and unit when relevant. If actual experimental identity is unverified, say it is a candidate inference requiring author review. |
| Uncertainty | Missing or ambiguous evidence, alternative interpretations, and limits of the current scripts. For "not found," state which assembled `.tex` files or sections were actually inspected; do not generalize a partial search to the whole paper. |
| Suggested action | Keep as candidate, request evidence, propose a correction, or ask the author to confirm a precise scope. Do not assign `proven` solely because the source anchor matches. |
| Author decision | If the author has not responded, write `pending (no decision received)`. Do not describe pending as a decision already made. Record acceptance, request for more evidence, rejection with reason, or explicit confirmation only after the author actually responds. |

An accepted proposal may be entered as a `candidate` in the relevant durable ledger using the `paper-compile` contract. Author confirmation is a separate decision with real `confirmed_by` and `confirmed_on` values. If a previously confirmed record is changed, preserve its prior wording and confirmation as history and ask the author how to handle `needs-review`. No response is approval.

For example, "all three passages name Method A, ToySet, and Run Alpha" is an observed fact when their source text confirms it. "They describe the same experimental run" remains a proposed interpretation until the author verifies the underlying experiment. Keep that distinction even when the numeric literals match or conflict.

If the source is missing, the quotation is not exact, or a required link between evidence and claim cannot be established, say so and stop at a question for the author. A clean source-anchor report says only that the registered text is still at that location.
