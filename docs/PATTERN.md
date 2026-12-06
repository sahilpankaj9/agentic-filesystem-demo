# The agent discovers context through the filesystem

The path is the unit of discovery. The file section is the unit of context. The stage output is the unit of handoff.

We use **filesystem context discovery** as a descriptive name for this pattern. It is not an ICM or MCP standard. It combines a workspace map, an agent that can use a shell, and files that retain the work.

## The agent chooses its next read

A conventional prompt often starts with context that a program selects in advance. With this pattern, the agent starts with a small entry file. It decides what to inspect after each result.

For example, a person asks for a comparison. The agent reads the route for a comparison, lists option files, and searches their headings. It reads the relevant sections and records which lines support each conclusion. It can search again if the first results leave a gap.

| Step | Question | Unix tools | Output |
|---|---|---|---|
| 1. Locate | Which workspace and stage apply? | `pwd`, `ls`, `sed` | Stage contract |
| 2. Discover | Which sources exist? | `find`, `ls` | Candidate paths |
| 3. Narrow | Which sources match the task? | `rg`, `grep` | Matches with locations |
| 4. Read | Which passages support the answer? | `sed`, `nl` | Evidence with source lines |
| 5. Verify | Does each claim have a source? | `grep`, `diff` | Checked report |
| 6. Hand off | What can the next stage use? | Shell redirection | Files in one run directory |

Try these commands from the repository root. They show a manual discovery pass, separate from the repeatable runner.

```sh
pwd
ls demo/workspace
sed -n '1,100p' demo/workspace/CONTEXT.md
find demo/workspace/sources -type f -print
rg -n '^Topic: options$' demo/workspace/sources
nl -ba demo/workspace/sources/options/batch.md | sed -n '1,32p'
```

If `rg` is unavailable, use `grep -R -n '^Topic: options$' demo/workspace/sources`. Review the matching path for the second option before you compare the two.

## File paths preserve structure that a text search can miss

A search result tells the agent where a term appears. A trusted index tells it whether that path holds instructions, reference material, raw evidence, or an old draft. The agent can use both signals before it adds text to its context.

This pattern works with retrieval systems. An external search service can find candidates in a large corpus. A filesystem view can give the agent paths to inspect and a place to record what it selected. If you use both, preserve the source identifier and enforce the same access rules in each interface.

## A new stage can use the same agent

Use a new stage when the task changes but the agent can keep the same authority. Use a separate worker when you need independent work, a fresh model context, or a separate access boundary. The stage contract gives either worker the same definition of the handoff.

For a separate worker, pass the minimum evidence and the expected output shape. Use an isolated runtime if that worker needs fewer permissions. The parent checks the returned references before it admits them to the next stage.

## The filesystem records work and can also expose it

Separate the files that define policy, the files that supply evidence, and the files each run produces. Give parallel runs separate output directories. If a source changes, preserve its version or content digest when evidence needs stable references.

The standard filesystem commands make the interface easy to inspect. They do not enforce record permissions by themselves. A context file also cannot give itself permission to run a command or add a credential.

Use operating system controls for path access. Enforce each external action at the tool server and the source system. If a worker needs a narrow view, give it a narrow mount or send an approved evidence packet.

Continue with [ICM](ICM.md), [mcpfs](MCPFS.md), or [Build a workspace](BUILD.md).
