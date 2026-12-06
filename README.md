# Agentic Filesystem Demo

A construction agent finds two related issues and asks one worker to propose a joint review. The runner checks access at retrieval, export, and review.

The main demo runs locally with synthetic data. It needs Python 3.9 or later. All files in `runs/` stay local to the checkout.

## Run the construction demo

```sh
python3 run_demo.py
```

Open `review.md` in the run directory from the command output. It shows a proposed follow-up for two clearance issues on Level 3.

| File | What to inspect |
|---|---|
| `evidence.json` | The authorized issues and internal references |
| `export.json` | The exact packet sent to the worker |
| `proposal.json` | The worker's proposal after the runner checks its format |
| `review.md` | The result that the workflow can show |
| `audit.jsonl` | The recorded access and validation decisions |

The fixture includes an issue the requester cannot read. That issue never reaches the worker. The export also excludes project IDs, issue IDs, and descriptions.

## See a denial

```sh
python3 run_demo.py --scenario invented-reference
python3 run_demo.py --scenario revoked-access
```

In the first case, the worker adds a reference absent from the export. In the second case, the runner simulates loss of access before review. Inspect `audit.jsonl` for each denial. A denied run produces no `review.md`.

## Follow the stage contracts

[CONTEXT.md](CONTEXT.md) routes the work. Each stage lists its inputs, operation, and output. The Python runner implements the same sequence so the demo works without a model or API key.

The worker is one Python subprocess. It simulates an external sub-agent with JSON on standard input and output. This process is not a security sandbox. A production gateway must enforce destination policy and data rules before it sends evidence to a service. Give the external worker no direct access to the source system.

## Mount the same source with mcpfs

Use this optional path on a Linux host that supports Filesystem in Userspace (FUSE). Follow the [mcpfs build and mount instructions](https://github.com/openai/mcpfs#mount-with-fuse). Set these paths to the build and this checkout.

```sh
export MCPFS_BIN=/path/to/mcpfs/target/release/mcpfs-fusefs
export DEMO_REPO=/path/to/agentic-filesystem-demo
mkdir -p /tmp/construction-mcp
"$MCPFS_BIN" mount stdio:// /tmp/construction-mcp -- python3 "$DEMO_REPO/mcp_fixture.py"
```

From a second terminal, inspect the catalog and call the fixture tool.

```sh
cd /path/to/agentic-filesystem-demo
/tmp/construction-mcp/search --tools fixture
/tmp/construction-mcp/tools/describe_fixture
python3 run_demo.py --source /tmp/construction-mcp/resources/demo/construction/issues.json
fusermount3 -u -- /tmp/construction-mcp
```

The mount exposes the full synthetic fixture to the trusted local runner. The runner still applies the retrieval and export checks. A production source must enforce each caller's access before it returns records. A read-only mount can still expose executable tools that change remote data.

## Sources

- [Interpretable Context Methodology](https://github.com/bschnur/icm) defines the folder and handoff pattern.
- [The ICM paper](https://arxiv.org/html/2603.16021v2#S3.SS3) describes stage contracts and review points.
- [OpenAI mcpfs](https://github.com/openai/mcpfs#files-and-names) maps Model Context Protocol (MCP) resources, skills, and tools to paths.
