# An agent finds the evidence for a comparison

An agent received a comparison request and one entry path, `demo/workspace/CONTEXT.md`. It used a shell to find the stage and the evidence. This example records the successful commands and the resulting decision.

## Open the entry file and select a stage

```sh
pwd
ls -la
nl -ba demo/workspace/CONTEXT.md
nl -ba demo/workspace/routes.tsv
nl -ba demo/workspace/stages/02-compare/CONTEXT.md
```

The route connects `compare` to stage `02-compare` and topic `options`. The contract asks for a comparison across the same properties. It tells the agent to mark missing evidence as unknown. [Routing table](../demo/workspace/routes.tsv) · [Stage contract](../demo/workspace/stages/02-compare/CONTEXT.md)

## Find candidates and read the relevant lines

```sh
find demo/workspace/sources -type f -name '*.md' | sort
rg -n --glob '*.md' '^Topic: options$' demo/workspace/sources
rg -n '^## ' demo/workspace/sources/options/batch.md demo/workspace/sources/options/on-demand.md
nl -ba demo/workspace/sources/options/batch.md | sed -n '5,$p'
nl -ba demo/workspace/sources/options/on-demand.md | sed -n '5,$p'
```

The inventory contains five files. Two match the topic. The agent inspected the topic lines of the other files and excluded their evidence. It then read the evidence section of each match.

The agent first used a topic search that included backticks. It checked the file headings and corrected the search to match the actual topic text. The result of each command helped determine the next command.

## Record the decision and the gap

Use batch for a shared daily report. Use on-demand when readers need to choose a date range. [Batch, lines 7 and 8](../demo/workspace/sources/options/batch.md#L7-L8) · [On-demand, line 8](../demo/workspace/sources/options/on-demand.md#L8)

| Property | Batch | On-demand |
|---|---|---|
| Start | A schedule sends the report once each day. | A request starts a new report. |
| Reader choice | All readers receive the same report. | Each reader can select a date range. |
| Report age | It can reach 24 hours. | The sample gives no age for the report. |
| Request to delivery | The sample describes a schedule. | The team did not measure the time. |

The final report cites the six source lines. The evidence supports a conditional choice. It does not support a claim that one option delivers faster. [Batch evidence](../demo/workspace/sources/options/batch.md#L7-L9) · [On-demand evidence](../demo/workspace/sources/options/on-demand.md#L7-L9)

Run `sh demo/run.sh compare` to see the repeatable evidence selection. Use the [agent prompt](../README.md#give-a-shell-agent-the-same-task) to repeat the live comparison.
