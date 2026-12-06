# The same Unix workflow can read MCP resources

This optional exercise mounts the synthetic sources from the [portable demo](../README.md). The workflow keeps the same stage contracts. It reads its source files from the mount.

The mount uses Linux Filesystem in Userspace (FUSE). Use a Linux host or guest with access to `/dev/fuse`. The portable demo runs on macOS without a mount. [OpenAI mount instructions](https://github.com/openai/mcpfs#mount-with-fuse)

## Build and mount the fixture

Install Rust, Cargo, Bash, Python 3.9 or later, and the FUSE 3 tools. The upstream build also needs a C compiler, `pkg-config`, and OpenSSL development headers. [OpenAI build instructions](https://github.com/openai/mcpfs#build)

Run these commands from the root of this checkout. The mount process runs in the foreground.

```sh
demo_root=$(pwd -P)
build_root=$(mktemp -d "${TMPDIR:-/tmp}/mcpfs-build.XXXXXX")
git clone https://github.com/openai/mcpfs.git "$build_root/mcpfs"
(cd "$build_root/mcpfs" && cargo build --workspace --locked --release)
mount_dir=$(mktemp -d "${TMPDIR:-/tmp}/context-mcp.XXXXXX")
printf 'Mount path: %s\n' "$mount_dir"
"$build_root/mcpfs/target/release/mcpfs-fusefs" mount stdio:// "$mount_dir" \
  -- python3 "$demo_root/mcp_fixture.py"
```

The mount starts [a local MCP server](../mcp_fixture.py) through standard input and output. This server loads fixed copies of the small source files at startup. Each resource has an address such as `demo://workspace/sources/notes/status.md`.

## Find and read the context

Open a second terminal in this checkout. Replace the example mount path with the printed path.

```sh
mount_dir=/tmp/context-mcp.REPLACE
sources="$mount_dir/resources/demo/workspace/sources"
ls "$mount_dir"
find "$sources" -type f -print | sort
sed -n '1,10p' "$sources/notes/status.md"
grep -nF 'daily report' "$sources/notes/status.md"
```

`ls` and `find` show which paths exist. `sed` reads an excerpt from one resource. `grep` searches that file and shows matching line numbers. If you use `rg`, pass `--no-mmap` for this mount.

```sh
rg --no-mmap -n -F 'daily report' "$sources/notes/status.md"
```

## Inspect and call a mounted tool

```sh
"$mount_dir/search" --tools 'synthetic'
"$mount_dir/tools/search_context" --help
"$mount_dir/tools/search_context" --query 'daily report' --limit 3
```

The first command searches the mounted catalog. The second shows the tool's input rules. The third calls the MCP server to search source text. Each result contains a relative path, the resource address, a line number, and an excerpt. [OpenAI catalog search](https://github.com/openai/mcpfs#search-the-catalog) · [OpenAI tool arguments](https://github.com/openai/mcpfs#tool-arguments)

## Use the mounted sources in the workflow

```sh
DEMO_SOURCE_ROOT="$sources" sh demo/run.sh brief
fusermount3 -u -- "$mount_dir"
rmdir "$mount_dir"
```

The workflow stores its output outside the mount. Compare its source paths and excerpts with the portable demo. Unmount after the run.

The fixture exposes only its synthetic sources. Requests can read only addresses from the catalog. The search tool does not write files. The mount itself does not enforce permissions for real backend operations. [OpenAI tool invocation](https://github.com/openai/mcpfs#invocation-abi)
