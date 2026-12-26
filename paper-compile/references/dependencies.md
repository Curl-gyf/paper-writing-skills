# Contract: dependencies.md (curated ledger)

`dependencies.md` records author-maintained relationships between paper locations that must stay consistent. Its target location is `$PAPER_ROOT/.copilot/ledgers/dependencies.md`. The first example in `dependencies-numbers-pilot` is fictional and unconfirmed. This ledger is durable, should be tracked by a paper repository, and must not be regenerated or overwritten by `compile.py`.

**Owner: author, with LLM proposals.** A machine view such as `numbers.md` can locate literal values. It cannot decide that two passages describe the same experiment, metric, or result. The LLM may propose a relationship; the author checks and confirms it. The separate first-version numeric checker only compares already-confirmed `equal_numeric` records; it does not make that judgment.

## Format

For the current source-anchor helper, every member excerpt must be the entire current .tex source line after trimming leading and trailing whitespace. Preserve LaTeX syntax exactly, including \% and table row endings. A first sentence from a longer line is not a matching anchor. Put interpretation, including which number matters on a multi-value line, in meaning, relation, or note rather than the excerpt.

The file begins with `# Dependencies ledger`. An empty ledger has no dependency headings. Each relationship uses a stable `## DEP-001` style heading and these fields:

```markdown
## DEP-001
- meaning: <the specific result or concept shared by the locations>
- members:
  - abstract | paper.tex:12 | <exact excerpt>
  - results-table | sections/results.tex:31 | <exact excerpt>
  - conclusion | sections/conclusion.tex:8 | <exact excerpt>
- relation: <what must agree, under which conditions and units>
- relation_type: equal_numeric
- review: candidate
- confirmed_by:
- confirmed_on:
- note: <optional uncertainty or reason for review>
```

The paths and lines in this template are placeholders, not actual data. Use paths relative to the paper root. Each member names its role, source position, and exact excerpt; a line number helps locate text but is not a stable identifier. Add or omit members as the real relationship requires; three locations are an example, not a fixed count. Keep `DEP-001` stable after creation, and never reuse an ID for a different relationship. `note` may be omitted if there is nothing to add.

`relation_type: equal_numeric` declares that the recorded numeric values must be equal under the conditions in `relation`. It is the only type supported by the first numeric checker. Other kinds of dependency require a future contract extension and are **not** silently treated as equality rules.

## Review and comparison

`review` describes **whether the relationship is author-confirmed**, not whether the current numbers match:

- `candidate`: a proposed relationship; `confirmed_by` and `confirmed_on` are blank.
- `author-confirmed`: the author checked that the named locations really refer to the same result or concept under the stated conditions; both confirmation fields are filled, with date in `YYYY-MM-DD` format.
- `needs-review`: a previously confirmed relationship whose wording, source, metric, or experimental conditions may have changed. Preserve the last excerpts and confirmation fields as historical clues; they do not approve the current paper text.

Only a current `author-confirmed` relationship can supply an intended constraint for the numeric checker. Comparing its present values is a **separate action**. A comparison may report current agreement, suspected disagreement, or inability to check, with source evidence. That result changes as the paper changes and is not stored as a permanent PASS/FAIL field in this ledger. Equal literals do not prove the relationship exists or that the experiment is true. A missing or macro-generated value must not silently count as agreement.

The first numeric checker skips formal equality checks when `review` is `candidate` or `needs-review`. If a previously confirmed source excerpt has changed, it reports `STALE` and does not compare values; the author must review the changed source. If a target line has no uniquely identifiable supported number, or units cannot be compared under the recorded relation, it reports `UNAVAILABLE`. It must not count missing evidence as agreement.

When a source excerpt or the relation's meaning changes, a tool may flag the difference, but it must not rewrite the ledger. The author decides whether to mark `needs-review`, correct a paper value, update the relationship, or remove it; record the reason and reconfirm after review. Keep the ledger in version control when used in a real paper repository. Extend the format additively; breaking field changes require an author-reviewed migration.

The separate `check_dependency_sources.py` helper only checks each member's file, line, and exact source excerpt against the current `.tex` file. It reads the ledger but never edits it; a matching excerpt does **not** confirm the relationship or the numbers. A changed comment or formatting on the same source line may also be reported as drift. Its JSON `PASS` / exit `0` means source anchors matched, `WARN` / exit `1` means at least one anchor drifted, and `ERROR` / exit `2` means the ledger or source could not be read as required.

`check_dependency_numbers.py` rechecks those anchors, then uses the `numbers` view's numeric extractor to compare only `author-confirmed` / `equal_numeric` records. It requires at least two members, exactly one supported numeric literal on each target line, and the same unit; it does not convert units. A candidate or `needs-review` record is `SKIPPED`; source drift is `STALE`; missing or ambiguous values are `UNAVAILABLE`; an unsupported relation type is `UNSUPPORTED`. Exact numeric equality is `MATCH`, unequal values are `MISMATCH`. JSON `PASS` / exit `0` means compared records match; `SKIP` / exit `0` means none were compared; `WARN` / exit `1` means a mismatch or an unsafe comparison; `ERROR` / exit `2` means invalid input. These are **current source checks**, not evidence that the experiment is true. No script edits the ledger or confirms relationships. The original pilot ledger is still a hand-written candidate; a separate, fully fictional fixture simulates confirmation with `DEMO-AUTHOR` solely to exercise mismatch reporting.
