# Skill references: artifact contracts

The references travel with the skill; the artifacts themselves land
in each paper repo that ships the `.copilot/` state layout. One
contract per **built** artifact: machine views under
`.copilot/compiled/` (disposable — the target repo gitignores them;
`compile.py` regenerates them wholesale). Machine-view contracts state
the format, source, and **script-perfect** producer verdict
(regenerate, never hand-edit). The curated-ledger contracts `claims.md`
and `dependencies.md` each accompany a fictional, unconfirmed candidate
record in a separate pilot paper. A second dependency fixture simulates
author confirmation solely to exercise the numeric mismatch path.
Selection and review remain manual; the first numeric checker handles
only confirmed `equal_numeric` relationships, and no automated ledger
maintenance exists.

| Artifact contract | Producer | Owner of the judgment half |
|---|---|---|
| file_map.md | script | — |
| notation.md | script | meaning / notation choice (skill + author) |
| numbers.md | script | links between values / consistency (skill + author) |
| terminology.md | script | synonyms / preferred wording (skill + author) |
| labels.md | script | meaning and choice of labels (skill + author) |
| todos.md | script | whether a matched draft marker needs action (skill + author) |
| patterns.md | script | interpretation of writing patterns (skill + author) |
| claims.md | author + LLM proposals | author confirms important claims, evidence, and changes |
| dependencies.md | author + LLM proposals | author confirms which paper locations must stay consistent |

These files are also the **interop API**: other skills
(`paper-scaffold`, reviewer, supervisor) read the same views without
coupling to this repo's internals. Changing a format here is
changing that API.

**The verdict rule** (the grammar-check lesson, standing): a script
may own an artifact only when its output is a mechanical function of
the sources — extraction, counting, lookup. Anything that needs
judgment (what a symbol means, whether a claim is load-bearing,
whether abstract and experiments agree) belongs to a ledger the
writing skill maintains with the author: the script layer can
inventory or diff, never create.

Generated views never enter git. Curated ledgers should be tracked in
the paper repository and must not be overwritten by view compilation.
The `.tex` sources are always authoritative.
