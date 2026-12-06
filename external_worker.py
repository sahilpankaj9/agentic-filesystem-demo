"""Simulate a separate worker with a JSON request and response."""

import argparse
import json
import sys
from collections import defaultdict


def read_evidence():
    request = json.load(sys.stdin)
    if not isinstance(request, dict) or set(request) != {"task", "evidence"}:
        raise ValueError("Invalid request fields.")
    if request["task"] != "Group related issues and propose one follow-up.":
        raise ValueError("Invalid task.")

    evidence = request["evidence"]
    if not isinstance(evidence, list):
        raise ValueError("Evidence must be a list.")
    for item in evidence:
        if not isinstance(item, dict) or set(item) != {"ref", "location", "trades", "type"}:
            raise ValueError("Invalid evidence fields.")
        if any(not isinstance(item[key], str) or not item[key] for key in ("ref", "location", "type")):
            raise ValueError("Invalid evidence text.")
        trades = item["trades"]
        if not isinstance(trades, list) or any(not isinstance(trade, str) or not trade for trade in trades):
            raise ValueError("Invalid trade list.")
    return evidence


def make_proposal(evidence):
    if not evidence:
        return {
            "group": "No evidence",
            "evidence_refs": [],
            "proposed_follow_up": "Select open issues for review.",
        }

    groups = defaultdict(list)
    for item in evidence:
        groups[(item["location"], item["type"])].append(item)

    (location, issue_type), issues = min(
        groups.items(), key=lambda group: (-len(group[1]), group[0])
    )
    trades = sorted({trade for item in issues for trade in item["trades"]})
    team_count = "team" if len(trades) == 1 else "teams"
    follow_up = f"Review the {issue_type} at {location}."
    if trades:
        follow_up = f"Ask the {', '.join(trades)} {team_count} to review the {issue_type} at {location}."

    return {
        "group": f"{location} {issue_type}",
        "evidence_refs": [item["ref"] for item in issues],
        "proposed_follow_up": follow_up,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scenario", choices=("normal", "invented-reference"), default="normal")
    args = parser.parse_args()

    try:
        proposal = make_proposal(read_evidence())
    except ValueError:
        print("The worker received an invalid request.", file=sys.stderr)
        return 1

    if args.scenario == "invented-reference":
        proposal["evidence_refs"].append("E999")
    print(json.dumps(proposal))
    return 0


if __name__ == "__main__":
    sys.exit(main())
