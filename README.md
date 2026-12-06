# Filesystem context for agents

An agent can find context the way a person explores an unfamiliar repository. It lists files, reads an index, searches for relevant terms, and opens only the sections it needs. It saves its result with source references so the next stage can continue.

This repository explains the pattern and gives you two ways to see it. Run the Unix walkthrough for a repeatable trace. Ask a shell agent to explore the same workspace to see how a model chooses its next read.

## Start here

| Guide | What it explains |
|---|---|
| [The pattern](docs/PATTERN.md) | How an agent discovers context, follows a contract, and leaves a handoff. |
| [Interpretable Context Methodology](docs/ICM.md) | Why the authors use a folder hierarchy, what they tested, and where it fits. |
| [OpenAI mcpfs](docs/MCPFS.md) | How files map to a server's resources, skills, and tools. |
| [Build a workspace](docs/BUILD.md) | How to add a task, define source boundaries, and extend the demo. |
| [Agent walkthrough](docs/WALKTHROUGH.md) | The commands, evidence, and decision from a live shell agent. |
| [Linux mount demo](docs/LINUX-DEMO.md) | How to expose the same synthetic sources through a real `mcpfs` mount. |

## Run the Unix walkthrough

From the repository root, run:

```sh
sh demo/run.sh brief
sh demo/run.sh compare
```

The two requests follow different stage contracts and select different sources. Each run prints the path to a new directory. Open its `report.md` for the result. Open `trace.txt` to see how the runner arrived there.

| File | What it shows |
|---|---|
| `stage.md` | The stage contract that the runner reads. |
| `inventory.txt` | The paths found under the source root. |
| `matches.tsv` | The sources that match the topic. |
| `evidence.tsv` | The selected evidence with paths and line numbers. |
| `report.md` | The report built from that evidence. |
| `trace.txt` | The stages and shell operations for the run. |

The walkthrough uses synthetic files and standard shell utilities. The runner follows fixed rules, so you can repeat the result. A shell agent can use its own judgment about which evidence to read and how to write the report.

## Give a shell agent the same task

Open this repository in Codex or another agent that can run shell commands. Give it this request:

> Use `demo/workspace` to compare the two processing options. Start at its `CONTEXT.md`. Find the stage contract, search for related sources, and cite the exact paths and lines you use. Save a short report in a new run directory.

The workspace [entry file](demo/workspace/CONTEXT.md) tells the agent where to look. The [agent guide](AGENTS.md) separates trusted instructions from source files. Ask the agent to include its read commands if you want to compare its route with the repeatable trace.

## Two projects address different parts of the pattern

Interpretable Context Methodology (ICM) uses folders and Markdown to describe work. Each stage names its inputs, rules, and output. The runner or agent reads the contract for the current stage. [ICM repository](https://github.com/bschnur/icm) · [ICM paper](https://arxiv.org/html/2603.16021v2)

The Model Context Protocol (MCP) connects clients to tools and resources. OpenAI's `mcpfs` projects an MCP catalog as paths on Linux. An agent can list paths, open a resource file, or execute a wrapper that calls a remote tool. The same agent can read ordinary files when no mount is necessary. [OpenAI mcpfs](https://github.com/openai/mcpfs)

## Access follows the runtime and the server

A path tells an agent where to look. The runtime controls which paths it can reach. The MCP server and the source system control which records and actions the caller can access.

A read-only mount protects the files in the mount from edits. A program in that mount can still call a remote tool that changes data. The sample MCP server publishes only synthetic data and one read tool. [mcpfs tool invocation](https://github.com/openai/mcpfs#invocation-abi)
