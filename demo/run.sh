#!/bin/sh
set -eu
export LC_ALL=C
umask 077

usage() {
    printf 'Usage: sh demo/run.sh TASK\nSample tasks: brief, compare\n'
}

fail() {
    printf '%s\n' "$1" >&2
    exit 1
}

if [ "$#" -eq 1 ] && [ "$1" = "--help" ]; then
    usage
    exit 0
fi
if [ "$#" -ne 1 ]; then
    usage >&2
    exit 2
fi
task=$1
case "$task" in
    ''|*[!a-z0-9-]*) usage >&2; exit 2 ;;
esac

absolute_path() {
    case "$1" in
        /*) printf '%s\n' "$1" ;;
        *) printf '%s/%s\n' "$(pwd -P)" "$1" ;;
    esac
}

script_dir=$(CDPATH='' cd -P "$(absolute_path "$(dirname "$0")")" && pwd)
workspace=$script_dir/workspace
source_root=$(absolute_path "${DEMO_SOURCE_ROOT:-"$workspace/sources"}")
run_root=$(absolute_path "${DEMO_RUN_ROOT:-"${script_dir%/*}/.runs"}")
[ -d "$source_root" ] || fail 'The source directory does not exist.'
source_root=$(CDPATH='' cd -P "$source_root" && pwd)

route=$(awk -F '\t' -v task="$task" '
    { sub(/\r$/, "") }
    NR > 1 && NF == 3 && $1 == task { count++; print $2 "\t" $3 }
    END { if (count != 1) exit 1 }
' "$workspace/routes.tsv") || fail 'The task requires one route.'
tab=$(printf '\t')
stage=${route%%"$tab"*}
topic=${route#*"$tab"}
case "$stage" in
    ''|*[!a-z0-9-]*) fail 'The route contains an invalid stage.' ;;
esac
case "$topic" in
    ''|*[!a-z0-9-]*) fail 'The route contains an invalid topic.' ;;
esac
stage_contract=$workspace/stages/$stage/CONTEXT.md
[ -f "$stage_contract" ] || fail 'The selected stage contract is missing.'

mkdir -p "$run_root"
run_dir=$(mktemp -d "$run_root/run.XXXXXXXX")
printf 'Run directory: %s\n' "$run_dir"
trace() {
    printf '%s\n' "$1" >> "$run_dir/trace.txt"
}

if command -v rg >/dev/null 2>&1; then
    search=rg
    search_metadata() { rg --no-config -n -x -F -- "$1"; }
else
    search=grep
    search_metadata() { grep -n -x -F -- "$1"; }
fi

trace "1. Read the routing table with awk. Select $stage for $task."
trace "2. Read the first 36 lines of stages/$stage/CONTEXT.md with sed."
sed -n '1,36p;36q' "$stage_contract" > "$run_dir/stage.md"
trace '3. Use find and sort to inventory Markdown paths.'
if ! (
    CDPATH='' cd "$source_root"
    find . -type f -name '*.md' -exec sh -c '
        for path do
            case "$path" in
                *[!a-zA-Z0-9/_.-]*) printf "A source path uses unsupported characters.\n" >&2; exit 1 ;;
                *) printf "%s\n" "${path#./}" ;;
            esac
        done
    ' sh {} +
) > "$run_dir/inventory.unsorted"; then
    fail 'The source inventory failed.'
fi
sort "$run_dir/inventory.unsorted" > "$run_dir/inventory.txt"
rm "$run_dir/inventory.unsorted"
source_count=$(awk 'END { print NR }' "$run_dir/inventory.txt")
[ "$source_count" -le 64 ] || fail 'The demo accepts up to 64 Markdown files.'
trace "4. Use awk to read up to 8 lines per file. Use $search to match Topic: $topic."
: > "$run_dir/matches.tsv"
while IFS= read -r path; do
    header=$(awk '{ sub(/\r$/, ""); print } NR == 8 { exit }' "$source_root/$path") ||
        fail "Cannot read source metadata: $path"
    match=$(printf '%s\n' "$header" | search_metadata "Topic: $topic") || {
        result=$?
        [ "$result" -eq 1 ] || fail "Cannot search source metadata: $path"
        continue
    }
    case "$match" in
        *'
'*) fail "Source contains duplicate topic labels: $path" ;;
    esac
    printf '%s\t%s\t%s\n' "$path" "${match%%:*}" "$topic" >> "$run_dir/matches.tsv"
    trace "   Select $path at line ${match%%:*}."
done < "$run_dir/inventory.txt"
match_count=$(awk 'END { print NR }' "$run_dir/matches.tsv")
[ "$match_count" -le 8 ] || fail 'The demo accepts up to 8 matches per route.'

trace '5. Use awk to read up to 3 evidence bullets per match within the first 32 lines.'
: > "$run_dir/evidence.tsv"
while IFS="$tab" read -r path _line _topic; do
    awk -v path="$path" '
        { sub(/\r$/, "") }
        $0 == "## Evidence" && !in_evidence {
            in_evidence = 1
            if (NR == 32) exit
            next
        }
        in_evidence && /^#/ { exit }
        in_evidence && /^- / {
            value = substr($0, 3)
            gsub(/[[:cntrl:]]/, " ", value)
            if (value ~ /[^ ]/ && length(value) <= 240) {
                printf "%s\t%d\t%s\n", path, NR, value
                if (++items == 3) exit
            }
        }
        NR == 32 { exit }
    ' "$source_root/$path" >> "$run_dir/evidence.tsv" ||
        fail "Cannot read source evidence: $path"
done < "$run_dir/matches.tsv"

trace '6. Write a report with source paths and line numbers.'
{
    case "$task" in
        brief) printf '# Context brief\n\n' ;;
        compare) printf '# Source comparison\n\n' ;;
        *) printf '# Context report for %s\n\n' "$task" ;;
    esac
    printf 'Stage: `%s`. Topic: `%s`.\n\n' "$stage" "$topic"
    printf 'The inventory contains %s files. The route selects %s files.\n\n' "$source_count" "$match_count"
    if [ -s "$run_dir/evidence.tsv" ]; then
        printf '## Selected evidence\n\n```text\n'
        awk -F '\t' '{ printf "%s:%s: %s\n", $1, $2, $3 }' "$run_dir/evidence.tsv"
        printf '```\n'
    else
        printf 'No evidence meets the route and excerpt limits.\n'
    fi
} > "$run_dir/report.md"
cat "$run_dir/report.md"
