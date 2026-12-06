# Retrieve authorized issues

**Inputs.** The actor, project, and synthetic issue source for the current run.

**Process.** Check project access. Select open issues from the requested project. Check the actor's access to each issue.

**Output.** Write the authorized issues to the internal `evidence.json` file. Record the retrieval decision in `audit.jsonl`.
