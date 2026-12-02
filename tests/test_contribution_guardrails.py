from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest


SCRIPT_PATH = (
    Path(__file__).resolve().parents[1] / ".github" / "scripts" / "validate_contribution_guardrails.py"
)
SPEC = importlib.util.spec_from_file_location("validate_contribution_guardrails", SCRIPT_PATH)
assert SPEC is not None and SPEC.loader is not None
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


def test_parse_branch_accepts_canonical_branch() -> None:
    branch = MODULE.parse_branch("codex/chore/shared/contribution-os-28")

    assert branch.actor == "codex"
    assert branch.change_type == "chore"
    assert branch.scope == "shared"
    assert branch.task == "contribution-os"
    assert branch.issue == 28


def test_parse_branch_rejects_noncanonical_branch() -> None:
    with pytest.raises(MODULE.GuardrailError):
        MODULE.parse_branch("issue-28-contribution-os")


def test_validate_event_accepts_linked_issue_and_matching_title() -> None:
    event = {
        "pull_request": {
            "head": {"ref": "codex/chore/shared/contribution-os-28"},
            "title": "chore(shared): adopt repo contribution operating system",
            "body": "Closes #28",
        }
    }

    validated = MODULE.validate_event(event)

    assert validated.issue == 28


def test_validate_event_rejects_missing_issue_link() -> None:
    event = {
        "pull_request": {
            "head": {"ref": "codex/chore/shared/contribution-os-28"},
            "title": "chore(shared): adopt repo contribution operating system",
            "body": "Tracked in backlog",
        }
    }

    with pytest.raises(MODULE.GuardrailError):
        MODULE.validate_event(event)


def test_validate_pr_title_rejects_scope_mismatch() -> None:
    branch = MODULE.parse_branch("codex/chore/shared/contribution-os-28")

    with pytest.raises(MODULE.GuardrailError):
        MODULE.validate_pr_title("chore(cli): adopt repo contribution operating system", branch)


# Commit subjects: PRs land by rebase merge (ADM-010), so every commit is checked.


def test_validate_commit_subjects_accepts_conventional_commits() -> None:
    commits = [
        MODULE.Commit(sha="a" * 40, subject="feat(parser): read pinned workspace tabs"),
        MODULE.Commit(sha="b" * 40, subject="test(parser): cover pinned workspace tabs"),
    ]

    assert MODULE.validate_commit_subjects(commits) == []


def test_validate_commit_subjects_rejects_and_names_bad_subject() -> None:
    commits = [MODULE.Commit(sha="c0ffee1" + "0" * 33, subject="wip fix stuff")]

    errors = MODULE.validate_commit_subjects(commits)

    assert len(errors) == 1
    assert "c0ffee1" in errors[0]
    assert "wip fix stuff" in errors[0]


def test_validate_commit_subjects_rejects_unknown_scope() -> None:
    commits = [MODULE.Commit(sha="d" * 40, subject="fix(core): scope from another repo")]

    assert len(MODULE.validate_commit_subjects(commits)) == 1


def test_validate_commit_subjects_rejects_merge_commit() -> None:
    commits = [
        MODULE.Commit(sha="e" * 40, subject="Merge branch 'main' into feature", parent_count=2)
    ]

    errors = MODULE.validate_commit_subjects(commits)

    assert len(errors) == 1
    assert "merge commit" in errors[0]


def test_validate_commit_subjects_reports_every_bad_commit() -> None:
    commits = [
        MODULE.Commit(sha="1" * 40, subject="chore(shared): good one"),
        MODULE.Commit(sha="2" * 40, subject="oops"),
        MODULE.Commit(sha="3" * 40, subject="fixup! chore(shared): good one"),
    ]

    errors = MODULE.validate_commit_subjects(commits)

    assert len(errors) == 2
    assert "2222222" in errors[0]
    assert "3333333" in errors[1]


def test_validate_pull_request_commits_skips_payload_without_shas() -> None:
    event = {
        "pull_request": {
            "head": {"ref": "codex/chore/shared/contribution-os-28"},
            "title": "chore(shared): adopt repo contribution operating system",
            "body": "Closes #28",
        }
    }

    assert MODULE.validate_pull_request_commits(event) is None


def test_validate_pull_request_commits_raises_on_bad_commit(monkeypatch) -> None:
    event = {
        "pull_request": {
            "base": {"sha": "f" * 40},
            "head": {"ref": "codex/chore/shared/contribution-os-28", "sha": "9" * 40},
        }
    }
    monkeypatch.setattr(
        MODULE,
        "pull_request_commits",
        lambda base, head: [MODULE.Commit(sha="9" * 40, subject="update stuff")],
    )

    with pytest.raises(MODULE.GuardrailError, match="9999999"):
        MODULE.validate_pull_request_commits(event)


def test_pull_request_commits_parses_git_log(monkeypatch) -> None:
    output = (
        "a" * 40 + "\x00" + "0" * 40 + "\x00" + "feat(ui): add export button\x1e\n"
        + "b" * 40 + "\x00" + "1" * 40 + " " + "2" * 40 + "\x00" + "Merge branch 'main'\x1e\n"
    )
    monkeypatch.setattr(MODULE.subprocess, "check_output", lambda *args, **kwargs: output)

    commits = MODULE.pull_request_commits("base", "head")

    assert commits == [
        MODULE.Commit(sha="a" * 40, subject="feat(ui): add export button", parent_count=1),
        MODULE.Commit(sha="b" * 40, subject="Merge branch 'main'", parent_count=2),
    ]
