# Construction issue review

This workspace groups related open issues and proposes a joint review. The inputs are synthetic. The runner writes each result to its own run directory.

| Stage | Contract | Output |
|---|---|---|
| Retrieve | [01-retrieve](stages/01-retrieve/CONTEXT.md) | `evidence.json` |
| Delegate | [02-delegate](stages/02-delegate/CONTEXT.md) | `export.json` and `proposal.json` on success |
| Review | [03-review](stages/03-review/CONTEXT.md) | `review.md` and the final audit entries |

Read the contract for the current stage. Use the files from the same run. Open `audit.jsonl` to see which checks ran.
