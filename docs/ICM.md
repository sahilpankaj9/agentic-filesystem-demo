# ICM makes context a workspace

Interpretable Context Methodology (ICM) puts stage instructions, references, and work files in an inspectable folder tree. A workspace gives the agent a map. Each stage tells the agent what to read and what to produce. A person can use the same files to understand and change the workflow. [ICM README](https://github.com/bschnur/icm/blob/ac8f7a6f437c8d8676ca5300db1e74e45e760a15/README.md)

## The authors start with a workflow people can inspect

Jake Van Clief and David McDermott start with a specific case. The work repeats, stages have a clear order, and people benefit from review between stages. A framework can handle these operations, but a simple workflow can express much of its coordination through files. The operator can change a stage's instruction without a change to the agent program. Local scripts can handle fixed operations such as file conversion. [Paper, introduction](https://arxiv.org/html/2603.16021v2#S1)

The authors bring several old software ideas to context engineering.

| Idea | What ICM takes from it |
| --- | --- |
| Unix pipelines | Give each stage one job. Let the output from one stage become the input to the next. |
| Modular design | Give each stage an explicit contract and a small set of dependencies. |
| Compilers with several passes | Save an intermediate form that the next stage can use and a person can inspect. |
| Literate programming | Make the same Markdown describe a stage for people and instruct the agent. |
| Human review | Give the operator an artifact to inspect and edit before the next stage consumes it. |

An ICM handoff resembles a Unix pipe with a durable file in the middle. The file makes it possible to review an intermediate result and resume from it. Preserve a run's inputs and reference versions if you need to reproduce its result. Models can still produce different outputs from the same inputs. [Paper, background](https://arxiv.org/html/2603.16021v2#S2) · [Stage contracts](https://arxiv.org/html/2603.16021v2#S3.SS3)

## Five layers keep context specific to the task

| Layer | Typical file | What it answers |
| --- | --- | --- |
| 0. Workspace entry | `CLAUDE.md` in the upstream example | Where is the work and how do I enter it? |
| 1. Task routing | Workspace `CONTEXT.md` | Which stage handles this request? |
| 2. Stage contract | Stage `CONTEXT.md` | Which inputs, operation, and output belong to this stage? |
| 3. Reference material | Style guide, policy, or format | Which stable rules apply to this step? |
| 4. Run artifacts | Source documents, drafts, or prior output | Which facts and work belong to this run? |

The stage contract controls which context the stage reads. It can point to a specific reference section and an exact file from the current run. Stable rules belong in one reference. Run inputs and outputs change on each execution. This lets the agent read enough to proceed and leave unrelated material on disk. [Paper, context layers](https://arxiv.org/html/2603.16021v2#S3.SS2)

This is **selective context loading**. The filesystem holds the full collection. The model receives selected contents from it. Searching a file with a shell command can still return a large amount of text. Bound the search and read only the relevant lines. A new role prompt also leaves the existing conversation context in place. Use a fresh model session when the next stage requires a clean context. [Paper, design implications](https://arxiv.org/html/2603.16021v2#S5.SS4)

## Read an upstream stage contract

The linked fork describes the general method. In the upstream script-to-animation workspace, a routing file points to three operations. The agent writes a script, produces an animation specification, or optionally builds the animation code. The published paper describes a pipeline that starts with a separate research stage. Use the checked-in files for the current workspace entry points. [Workspace routing](https://github.com/RinDig/Interpretable-Context-Methodology/blob/main/workspaces/script-to-animation/CONTEXT.md) · [Paper, script example](https://arxiv.org/html/2603.16021v2#S4.SS2)

From the upstream checkout, read the routing file and the script contract.

```sh
cd workspaces/script-to-animation
sed -n -e '1,40p' -e '40q' CONTEXT.md
sed -n -e '1,80p' -e '80q' stages/01-script/CONTEXT.md
```

The script stage gives a concrete example.

1. Read only the reference sections named in the contract.
2. Present candidate directions to the operator.
3. Confirm the chosen direction before writing the full script.
4. Check the result against the stage criteria.
5. Save the script in the named output directory.

The animation stage can use a script that the operator edits. That is useful for a one-time change. When the same edit recurs across runs, fix the reference or contract that caused it. [Script contract](https://github.com/RinDig/Interpretable-Context-Methodology/blob/main/workspaces/script-to-animation/stages/01-script/CONTEXT.md) · [Paper, source integrity](https://arxiv.org/html/2603.16021v2#S6.SS3)

## A stage can use the same agent or a sub-agent

A single agent can execute different stages with different instructions. It can also delegate a bounded task, such as comparing two sections, during a stage. The paper describes a lead model that delegates to smaller models within its workflow. Each delegate gets the relevant contract and work file. The contract makes the handoff explicit across both approaches. [Paper, model and environment](https://arxiv.org/html/2603.16021v2#S4.SS1)

A stage file declares the inputs it expects. The agent runtime and source service decide what it can read or execute. Give workers separate permissions when duties differ. Pass the exact output for the current run so unrelated work cannot enter the next stage. [Permission boundaries](PATTERN.md)

## Inspectability helps, and it has limits

An operator can open the handoff and see what the stage produced. That alone cannot show which file version or tool call led to each claim. Record source paths, revisions, results, policy decisions, and approvals if you need traceability. Separate per-run state before you add several users or allow concurrent runs. [Paper, semantic debugging](https://arxiv.org/html/2603.16021v2#S6.SS2)

ICM fits predictable stages and human review. Use a workflow engine when durable retries, high concurrency, or complex branches become core requirements. A workflow engine can still use the stage contracts and reusable file formats. The paper reports informal practitioner observations and one model family. It does not present a controlled quality comparison with a single prompt. [Paper, evidence limits](https://arxiv.org/html/2603.16021v2#S4.SS6) · [Paper, fit](https://arxiv.org/html/2603.16021v2#S5.SS2)

Continue to the [filesystem context pattern](PATTERN.md) for the Unix walkthrough and design choices.
