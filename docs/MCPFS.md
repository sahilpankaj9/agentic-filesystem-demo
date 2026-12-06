# mcpfs projects tools and data into paths

OpenAI's `mcpfs` is a Model Context Protocol (MCP) client. It turns a server's advertised resources, skills, and tools into a directory tree. A process can then use normal Linux shell commands to inspect that tree and invoke tools. The server still supplies the data and executes each requested action. OpenAI describes this implementation as a developer demo. [mcpfs README](https://github.com/openai/mcpfs/blob/48b359f59fb58b7d679594d42dadaa205fd2e62c/README.md)

## A mount gives the shell an interface

MCP defines messages that a client uses to discover and call a server. `mcpfs` handles those messages on behalf of a shell process. The operating system presents the resulting paths through a mount point. You can explore those paths alongside ordinary workspace files. A mounted resource may be the output of a live request. [MCP resources](https://modelcontextprotocol.io/specification/latest/server/resources) · [MCP tools](https://modelcontextprotocol.io/specification/latest/server/tools)

| Path under the mount | Use | What happens |
| --- | --- | --- |
| `search` | Search for a name or description | A local command searches the catalog snapshot. |
| `resources/…` | Read a document or other data | The mount fetches bytes on open or serves cached bytes. |
| `skills/…/SKILL.md` | Read a skill and its references | The mount presents skill files as data. |
| `tools/<name>` | Inspect or invoke a tool | The path holds a generated Bash script. Execution sends a tool request. |

For example, a resource with the identifier `notes://team/status.md` appears under `resources/notes/team/status.md`. The mount preserves the identifier's scheme, authority, and path where possible. It encodes names that would be unsafe as path components. A mount can expose named server directories and a combined view. In the combined view, collisions receive a server prefix. [Files and names](https://github.com/openai/mcpfs/blob/48b359f59fb58b7d679594d42dadaa205fd2e62c/README.md#files-and-names)

## Listing, opening, and executing are different operations

**List or search.** The mount discovers names and descriptions at startup. It follows catalog pages and builds a local index. The `search` command matches literal substrings in names and descriptions. It does not search the contents of all documents. Narrow the file set with this metadata before you read any contents. [Catalog search](https://github.com/openai/mcpfs/blob/48b359f59fb58b7d679594d42dadaa205fd2e62c/README.md#search-the-catalog)

**Open.** Text reads return text from a resource. A response with one binary item can return decoded bytes. A response with several items can return a JSON representation of those items. An open handle keeps a stable copy across reads. The server can publish a size in the catalog. The size can appear as zero before the first open if the server supplies none. [Resource mapping](https://github.com/openai/mcpfs/blob/48b359f59fb58b7d679594d42dadaa205fd2e62c/README.md#files-and-names)

**Inspect a tool.** Read the wrapper as text or call it with `--help` to inspect its name, description, and schema. Neither operation invokes the remote tool. A wrapper accepts named options or a JSON object. Use JSON on standard input if you need to pass a complex object. [Tool arguments](https://github.com/openai/mcpfs/blob/48b359f59fb58b7d679594d42dadaa205fd2e62c/README.md#tool-arguments)

**Call a tool.** The wrapper and a local helper encode the arguments as JSON. The helper opens the wrapper and makes Linux device control requests on that file handle. The daemon selects the tool from the file identity, sends the MCP request, and returns the result in chunks. The wrapper writes the result to standard output. If the operation fails, the command returns a nonzero exit status. [Invocation interface](https://github.com/openai/mcpfs/blob/48b359f59fb58b7d679594d42dadaa205fd2e62c/README.md#invocation-abi)

## Names and file contents have different lifetimes

The catalog stays fixed for the life of a mount. Remount to discover new names or revised tool schemas. The resource cache holds bytes separately from the catalog. The reviewed version caches resource and skill bytes for up to 30 seconds unless the server requests a shorter lifetime. A tool call clears the cache for its server. Resource subscriptions can invalidate some cached entries sooner. An already open file keeps its snapshot. These details make a mount useful for discovery. They give no guarantee that all read operations in a workflow see the same remote revision. [Mount cache](https://github.com/openai/mcpfs/blob/48b359f59fb58b7d679594d42dadaa205fd2e62c/README.md#mount-cache)

Use a snapshot or record a resource revision if a run must work from stable inputs. A large mount or a slow server can delay discovery. The implementation imposes catalog size limits and does not project all MCP features. Prompts, model requests from the server, interactive requests, and interactive authorization have no filesystem mapping. [Discovery limits](https://github.com/openai/mcpfs/blob/48b359f59fb58b7d679594d42dadaa205fd2e62c/README.md#files-and-names)

## The mount does not grant new authority

The local adapter uses Filesystem in Userspace (FUSE) on Linux. A second adapter uses `virtio-fs` to share the projected tree with a Linux virtual machine. In the second case, the host daemon holds the MCP session. The guest can access mounted paths through its filesystem without a direct network connection to the MCP server. A guest process that can execute a mounted tool can act with the host daemon's MCP authority. [Local mount](https://github.com/openai/mcpfs/blob/48b359f59fb58b7d679594d42dadaa205fd2e62c/README.md#mount-with-fuse) · [Guest access](https://github.com/openai/mcpfs/blob/48b359f59fb58b7d679594d42dadaa205fd2e62c/README.md#serve-a-virtio-fs-share)

The mount is read-only at the filesystem layer. A server can still offer a tool that changes data. The server must check the active identity and the requested action. If you share one connection with several agents, the mount does not assign them separate identities. An approval for an external change belongs in the host or service. If a call times out, check its result before you retry a write. The server may already have changed data. [Tool invocation](https://github.com/openai/mcpfs/blob/48b359f59fb58b7d679594d42dadaa205fd2e62c/README.md#invocation-abi)

For HTTP connections, the mount can use a bearer token supplied to its process. Use HTTPS for that connection. Obtain and refresh the token outside the mount. A connection through standard input and output launches a local command. Use a trusted command and server. Treat fetched documents and tool responses as data. A statement in a fetched document cannot authorize a tool call. [Transport and credentials](https://github.com/openai/mcpfs/blob/48b359f59fb58b7d679594d42dadaa205fd2e62c/README.md#mount-with-fuse)

## Choose between a mount and a direct connection

| Use a mount when… | Use direct MCP when… |
| --- | --- |
| The agent already has a shell and works with filenames. | The client already coordinates MCP tools and approvals. |
| Operators want to inspect the same paths with shell tools. | The workflow depends on protocol features with no filesystem mapping. |
| The process needs to stream part of a result into a local command. | The client already has a suitable way to bound and process tool outputs. |

Neither choice changes the ICM stage contract. It can name a workspace file, a mounted resource, or a result that a direct client saves. The filesystem context pattern in this repository works with ordinary files first. [Filesystem context pattern](PATTERN.md)

## Run the upstream Linux example

Use a Linux host with access to `/dev/fuse`. Follow the upstream dependency and build instructions. Run the bundled example from the root of your `mcpfs` checkout. [Build instructions](https://github.com/openai/mcpfs/blob/48b359f59fb58b7d679594d42dadaa205fd2e62c/README.md#build) · [FUSE example](https://github.com/openai/mcpfs/blob/48b359f59fb58b7d679594d42dadaa205fd2e62c/examples/fuse-single/README.md)

```sh
./examples/fuse-single/run.sh
```

The example mounts a bundled local fixture. It searches the catalog, reads a resource and a skill, and calls `do_stuff --foo 7`. The expected tool result is `{"foo":7}`. The script unmounts on exit. It needs no remote service credentials. [Example source](https://github.com/openai/mcpfs/blob/48b359f59fb58b7d679594d42dadaa205fd2e62c/examples/fuse-single/run.sh)

The upstream README also uses the public OpenAI documentation server. To inspect it manually, start this mount from the `mcpfs` checkout.

```sh
mkdir -p /tmp/openai-docs
target/release/mcpfs-fusefs mount https://developers.openai.com/mcp /tmp/openai-docs
```

Keep that command running. In another shell, locate the search tool before you invoke it.

```sh
/tmp/openai-docs/search --tools 'search'
sed -n -e '1,35p' -e '35q' /tmp/openai-docs/tools/search_openai_docs
/tmp/openai-docs/tools/search_openai_docs --help
/tmp/openai-docs/tools/search_openai_docs --query 'streaming responses' --limit=1
fusermount3 -u -- /tmp/openai-docs
```

Only the fourth command calls the document search tool. The first two inspect projected data. The third shows the wrapper help. [Mount example](https://github.com/openai/mcpfs/blob/48b359f59fb58b7d679594d42dadaa205fd2e62c/README.md#mount-with-fuse)
