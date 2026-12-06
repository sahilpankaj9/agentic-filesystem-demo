# Build a workspace for your own task

Start with one task that has clear inputs and a useful output. A status brief, an option comparison, or a review of a document can use the same structure.

## Define a task before you add an agent

1. Create a workspace with a short `CONTEXT.md`.
2. Give each stage a separate contract.
3. List stable reference files in each contract.
4. Keep inputs for the current run in a separate source directory.
5. Define the expected output and its source references.
6. Run the workflow on synthetic data before you connect a live source.

A stage contract can start with these sections:

```md
# Compare options

## Inputs
Use the options source directory and the comparison criteria.

## Work
Find the current option files. Read the evidence for each criterion.
Record conflicts and gaps.

## Output
Save a report and a source list in the current run directory.

## Review
Check that each claim cites a source.
```

For an example, open [the sample workspace](../demo/workspace/CONTEXT.md). Run its two routes before you change the inputs. Then add a new source that matches an existing topic. Compare the two runs to see what the new source changes.

## Give each component a clear job

| Component | Job |
|---|---|
| Agent | Decide which evidence it needs and explain the result. |
| Stage contract | Describe the task, references, and expected handoff. |
| Script | Handle predictable work such as path search, extraction, or validation. |
| Runtime | Enforce file access and separate concurrent runs. |
| Tool server | Enforce caller identity, operations, and record permissions. |
| Audit log | Record facts such as the selected inputs, decisions, and tool outcomes. |

Use a queue or a workflow service when you need retries, branching, or many users. Keep file handoffs if they make the work easier to inspect. The workspace need not own every runtime function.

## Connect a live source after the task works

Use a native MCP client if the agent already supports it. Try `mcpfs` if the agent uses a Linux shell and benefits from a filesystem interface. Both can reach the same service. Apply the same authorization rules on the server.

Start with a read-only tool set whose backend identity has only the required access. Verify that the agent cannot see or call operations outside that scope. Before you add a write operation, decide who can authorize it and how the system logs the result.

If a stage sends evidence to another service, define the allowed fields and destinations. Recheck source access before you show a result. For local practice, use the [synthetic Linux mount](LINUX-DEMO.md).
