#!/usr/bin/env python3
"""Validate the repo contribution contract for pull requests.

PRs land by rebase merge (decision ADM-010), so every commit on the PR branch
reaches `main` as written. Besides the branch name, PR title, and issue link,
the script therefore checks that every commit between the PR base and head uses
the Conventional Commit format and that the branch has no merge commits.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any


BRANCH_RE = re.compile(
    r"^(?P<actor>codex|claude|copilot|gemini|local|human)/"
    r"(?P<type>feat|fix|refactor|chore|docs|test|perf)/"
    r"(?P<scope>cli|ui|parser|release|docs|shared)/"
    r"(?P<task>[a-z0-9]+(?:-[a-z0-9]+)*)-(?P<issue>\d+)$"
)
PR_TITLE_RE = re.compile(
    r"^(?P<type>feat|fix|refactor|chore|docs|test|perf)"
    r"\((?P<scope>cli|ui|parser|release|docs|shared)\): .+"
)
ISSUE_REF_RE = re.compile(r"(?i)\b(?:closes|fixes|resolves)\s+#(?P<issue>\d+)\b")


@dataclass(frozen=True)
class BranchInfo:
    actor: str
    change_type: str
    scope: str
    task: str
    issue: int


@dataclass(frozen=True)
class Commit:
    sha: str
    subject: str
    parent_count: int = 1


class GuardrailError(RuntimeError):
    pass


def load_event(event_path: Path | None) -> dict[str, Any]:
    raw_path = event_path or os.environ.get("GITHUB_EVENT_PATH")
    if not raw_path:
        raise GuardrailError("GitHub event payload was not found.")
    resolved = Path(raw_path)
    if not resolved.exists():
        raise GuardrailError(f"GitHub event payload was not found at {resolved}.")
    return json.loads(resolved.read_text(encoding="utf-8"))


def parse_branch(branch: str) -> BranchInfo:
    match = BRANCH_RE.match(branch)
    if not match:
        raise GuardrailError(
            "Branch name must follow <actor>/<type>/<scope>/<task>-<id>, "
            "for example codex/chore/shared/contribution-os-28."
        )
    return BranchInfo(
        actor=match.group("actor"),
        change_type=match.group("type"),
        scope=match.group("scope"),
        task=match.group("task"),
        issue=int(match.group("issue")),
    )


def get_pull_request_payload(event: dict[str, Any]) -> dict[str, Any]:
    pr = event.get("pull_request")
    if not pr:
        raise GuardrailError("This workflow only validates pull request events.")
    return pr


def validate_pr_title(title: str, branch: BranchInfo) -> None:
    match = PR_TITLE_RE.match(title or "")
    if not match:
        raise GuardrailError(
            "PR title must use Conventional Commit format: "
            f"{branch.change_type}({branch.scope}): description"
        )
    if match.group("type") != branch.change_type or match.group("scope") != branch.scope:
        raise GuardrailError(
            "PR title type and scope must match the branch name. "
            f"Expected {branch.change_type}({branch.scope})."
        )


def validate_issue_link(body: str, issue_number: int) -> None:
    match = ISSUE_REF_RE.search(body or "")
    if not match:
        raise GuardrailError(f"PR body must link the issue with 'Closes #{issue_number}'.")
    referenced_issue = int(match.group("issue"))
    if referenced_issue != issue_number:
        raise GuardrailError(
            f"PR body links #{referenced_issue}, but the branch is scoped to #{issue_number}."
        )


def validate_event(event: dict[str, Any]) -> BranchInfo:
    pr = get_pull_request_payload(event)
    branch = parse_branch(pr["head"]["ref"])
    validate_pr_title(pr.get("title", ""), branch)
    validate_issue_link(pr.get("body", ""), branch.issue)
    return branch


def validate_commit_subjects(commits: list[Commit]) -> list[str]:
    """Every commit on a PR branch lands on `main` under rebase merge (ADM-010).

    Each commit subject must use the same Conventional Commit format as the PR
    title, and the branch must not contain merge commits. Returns one error per
    offending commit.
    """
    errors: list[str] = []
    for commit in commits:
        short = commit.sha[:7]
        if commit.parent_count > 1:
            errors.append(
                f"Commit {short} is a merge commit. PRs land by rebase merge, so rebase "
                "the branch onto main instead of merging main into it."
            )
            continue
        if not PR_TITLE_RE.fullmatch(commit.subject):
            errors.append(
                f"Commit {short} subject '{commit.subject}' must use Conventional Commit "
                "format <type>(<scope>): <description> with the canonical type and scope "
                "sets; rebase merge lands every commit on main as written. Reword it "
                "(git rebase -i) before merging."
            )
    return errors


def pull_request_commits(base_sha: str, head_sha: str) -> list[Commit]:
    """Commits reachable from the PR head but not from the base (oldest first)."""
    output = subprocess.check_output(
        ["git", "log", "--reverse", "--format=%H%x00%P%x00%s%x1e", f"{base_sha}..{head_sha}"],
        text=True,
    )
    commits: list[Commit] = []
    for record in output.split("\x1e"):
        record = record.strip("\n")
        if not record:
            continue
        sha, parents, subject = record.split("\x00", 2)
        commits.append(Commit(sha=sha, subject=subject, parent_count=len(parents.split())))
    return commits


def validate_pull_request_commits(event: dict[str, Any]) -> int | None:
    """Check every PR commit; returns the number checked, or None when the payload
    carries no base and head SHAs (a synthetic local payload without them)."""
    pr = get_pull_request_payload(event)
    base_sha = (pr.get("base") or {}).get("sha")
    head_sha = (pr.get("head") or {}).get("sha")
    if not base_sha or not head_sha:
        return None
    try:
        commits = pull_request_commits(base_sha, head_sha)
    except (subprocess.CalledProcessError, OSError) as exc:
        raise GuardrailError(f"Unable to list PR commits for the rebase-merge check: {exc}")
    errors = validate_commit_subjects(commits)
    if errors:
        raise GuardrailError("\n- " + "\n- ".join(errors))
    return len(commits)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--event-path",
        type=Path,
        default=None,
        help="Path to the GitHub event payload JSON file.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        event = load_event(args.event_path)
        branch = validate_event(event)
        checked_commits = validate_pull_request_commits(event)
    except GuardrailError as exc:
        print(f"Contribution guardrails failed: {exc}", file=sys.stderr)
        return 1
    print(
        "Contribution guardrails passed for "
        f"{branch.actor}/{branch.change_type}/{branch.scope}/{branch.task}-{branch.issue}"
    )
    if checked_commits is None:
        print("Commit subjects not checked: the payload has no base and head SHAs.")
    else:
        print(f"All {checked_commits} PR commit subject(s) use the Conventional Commit format.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
