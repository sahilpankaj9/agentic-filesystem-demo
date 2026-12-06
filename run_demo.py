"""Run a file-based construction workflow with one simulated external worker."""

import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parent
EXPORT_FIELDS = ("location", "trades", "type")
RESPONSE_FIELDS = {"group", "evidence_refs", "proposed_follow_up"}


class Denied(Exception):
    """A workflow gate rejected an input or result."""


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def audit(run_dir, stage, decision, **details):
    event = {"stage": stage, "decision": decision, **details}
    with (run_dir / "audit.jsonl").open("a", encoding="utf-8") as log:
        log.write(json.dumps(event) + "\n")


def has_access(record, actor):
    readers = record.get("readers")
    return isinstance(readers, list) and actor in readers


def require_project(source, actor, project):
    matches = [record for record in source["projects"] if record["id"] == project]
    if len(matches) != 1 or not has_access(matches[0], actor):
        raise Denied("The actor has no read access to this project.")


def retrieve(source, actor, project, run_dir):
    require_project(source, actor, project)
    candidates = [
        issue for issue in source["issues"]
        if issue["project"] == project and issue["status"] == "open"
    ]
    visible = [issue for issue in candidates if has_access(issue, actor)]
    ids = [issue["id"] for issue in visible]
    if any(not isinstance(issue_id, str) or not re.fullmatch(r"[A-Za-z0-9-]{1,80}", issue_id) for issue_id in ids):
        raise Denied("The visible issues require valid identifiers.")
    if len(set(ids)) != len(ids):
        raise Denied("The visible issues require unique identifiers.")
    evidence = [
        {"ref": f"E{index}", "record": issue}
        for index, issue in enumerate(visible, 1)
    ]
    audit(
        run_dir, "retrieve", "allow",
        visible_count=len(visible), denied_count=len(candidates) - len(visible),
        outside_query_count=len(source["issues"]) - len(candidates),
    )
    return evidence


def is_export_label(value):
    return isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9 -]{1,80}", value) is not None


def export_evidence(evidence, run_dir):
    if not evidence:
        raise Denied("There are no authorized open issues to export.")
    projected = []
    omitted = 0
    for item in evidence:
        record = item["record"]
        fields = {field: record[field] for field in EXPORT_FIELDS}
        trades = fields["trades"]
        if (
            not is_export_label(fields["location"])
            or not is_export_label(fields["type"])
            or not isinstance(trades, list)
            or not 1 <= len(trades) <= 6
            or not all(is_export_label(trade) for trade in trades)
        ):
            raise Denied("An issue does not meet the demo export rules.")
        projected.append({"ref": item["ref"], **fields})
        omitted += len(set(record) - set(EXPORT_FIELDS))
    audit(
        run_dir, "export", "allow",
        record_count=len(projected), fields_per_record=["ref", *EXPORT_FIELDS],
        omitted_field_count=omitted,
    )
    return {
        "task": "Group related issues and propose one follow-up.",
        "evidence": projected,
    }


def run_worker(payload, scenario):
    worker_scenario = "invented-reference" if scenario == "invented-reference" else "normal"
    # A clean working directory and empty environment reduce what this subprocess receives.
    # The subprocess still runs as the same OS user. This provides no process isolation.
    try:
        with tempfile.TemporaryDirectory(prefix="construction-worker-") as worker_dir:
            result = subprocess.run(
                [sys.executable, "-I", str(ROOT / "external_worker.py"), "--scenario", worker_scenario],
                input=json.dumps(payload), text=True, capture_output=True,
                check=True, timeout=10, cwd=worker_dir, env={},
            )
        proposal = json.loads(result.stdout)
    except (subprocess.SubprocessError, ValueError):
        raise Denied("The simulated external worker did not return a valid JSON result.") from None
    if not isinstance(proposal, dict) or set(proposal) != RESPONSE_FIELDS:
        raise Denied("The result does not match the expected response fields.")
    for field in ("group", "proposed_follow_up"):
        value = proposal[field]
        if not isinstance(value, str) or not 1 <= len(value) <= 300 or not value.isprintable():
            raise Denied("The result contains invalid text.")
    refs = proposal["evidence_refs"]
    if not isinstance(refs, list) or not refs or not all(isinstance(ref, str) for ref in refs):
        raise Denied("The result requires a nonempty list of evidence references.")
    if len(set(refs)) != len(refs):
        raise Denied("The result contains duplicate evidence references.")
    return proposal


def escaped(value):
    special = r"\&<>`*_{}[]()#!|~"
    return "".join("\\" + char if char in special else char for char in value)


def review(args, evidence, payload, proposal, run_dir):
    export_refs = {item["ref"] for item in payload["evidence"]}
    refs = proposal["evidence_refs"]
    if not set(refs) <= export_refs:
        raise Denied("The worker cited a reference that it did not receive.")

    issue_ids = {item["ref"]: item["record"]["id"] for item in evidence}
    current = read_json(args.source)
    require_project(current, args.actor, args.project)
    current_issues = {}
    for issue in current["issues"]:
        if issue["project"] != args.project:
            continue
        if issue["id"] in current_issues:
            raise Denied("The current source contains duplicate issue identifiers.")
        current_issues[issue["id"]] = issue

    if args.scenario == "revoked-access":
        current_issues.pop(issue_ids[refs[0]], None)
        audit(run_dir, "simulation", "revoke", ref=refs[0])
    for ref in refs:
        issue = current_issues.get(issue_ids[ref])
        if issue is None or not has_access(issue, args.actor):
            raise Denied("The actor no longer has access to all cited issues.")

    lines = [
        "# Construction issue review", "",
        f"**Group.** {escaped(proposal['group'])}", "",
        f"**Proposed follow-up.** {escaped(proposal['proposed_follow_up'])}", "",
        "Evidence from the current project.", "",
        *(f"- {ref} refers to {escaped(issue_ids[ref])}." for ref in refs),
        "",
    ]
    (run_dir / "review.md").write_text("\n".join(lines), encoding="utf-8")
    audit(run_dir, "review", "allow", reference_count=len(refs))


def run(args, run_dir):
    evidence_path = run_dir / "evidence.json"
    export_path = run_dir / "export.json"
    proposal_path = run_dir / "proposal.json"
    stage = "retrieve"
    try:
        evidence = retrieve(read_json(args.source), args.actor, args.project, run_dir)
        write_json(evidence_path, evidence)

        stage = "export"
        evidence = read_json(evidence_path)
        write_json(export_path, export_evidence(evidence, run_dir))

        stage = "analyze"
        # Keep the exact exported request for review of the worker's references.
        payload = read_json(export_path)
        proposal = run_worker(payload, args.scenario)
        write_json(proposal_path, proposal)
        audit(run_dir, "analyze", "allow", reference_count=len(proposal["evidence_refs"]))

        stage = "review"
        review(args, evidence, payload, read_json(proposal_path), run_dir)
    except Denied as error:
        audit(run_dir, stage, "deny", reason=str(error))
        print(f"Denied at {stage}. {error}", file=sys.stderr)
        return 2
    except (OSError, ValueError, TypeError, KeyError):
        audit(run_dir, stage, "deny", reason="The stage could not read or write valid data.")
        print(f"Denied at {stage}. The stage could not read or write valid data.", file=sys.stderr)
        return 2
    print(f"Review available at {run_dir / 'review.md'}")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--actor", default="casey", help="Use this synthetic actor.")
    parser.add_argument("--project", default="P-DEMO", help="Use this synthetic project.")
    parser.add_argument("--source", type=Path, default=ROOT / "fixtures" / "issues.json",
                        help="Read a fixture file or a synthetic mcpfs resource.")
    parser.add_argument("--run-dir", type=Path, help="Save artifacts in this new directory.")
    parser.add_argument("--scenario", default="normal",
                        choices=("normal", "invented-reference", "revoked-access"))
    args = parser.parse_args()
    try:
        if args.run_dir is None:
            runs = ROOT / "runs"
            runs.mkdir(mode=0o700, exist_ok=True)
            run_dir = Path(tempfile.mkdtemp(prefix="run-", dir=runs))
        else:
            run_dir = args.run_dir.resolve()
            run_dir.mkdir(mode=0o700)
    except OSError as error:
        parser.error(f"Cannot create a new run directory. {error.strerror or 'Choose another path.'}")
    print(f"Run directory {run_dir}", flush=True)
    return run(args, run_dir)


if __name__ == "__main__":
    sys.exit(main())
