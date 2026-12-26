# Decision Log

This file stores durable repository decisions.
Add entries for changes to workflow, architecture, release policy, compatibility policy, or roadmap direction.
Do not use this file for temporary notes or step-by-step task progress.

## ADM-001: Work Must Start From an Issue and Milestone

- Date: 2026-03-26
- Status: accepted

Decision:

New implementation work must start from an existing GitHub issue when possible.
If the request does not already have an issue, create one.
That issue must be assigned to an existing milestone when a suitable one exists.
If no suitable milestone exists, create a new milestone before implementation starts.

Rationale:

- Keeps requests traceable
- Lets future agents find prior context quickly
- Prevents feature work from bypassing planning and roadmap grouping

## ADM-002: All Implementation Work Uses Branches and Pull Requests

- Date: 2026-03-26
- Status: accepted

Decision:

Agents must create a dedicated branch before implementation starts.
Issue-specific work should use `issue-<number>-<short-slug>`.
Milestone-wide work may use `milestone-<short-slug>` when no single issue is sufficient.
When implementation is complete, the agent should open a pull request, link the tracked issue, and merge through the PR flow instead of committing directly to a long-lived branch.

Rationale:

- Preserves reviewability
- Makes partial work safer to resume
- Keeps issue history, code changes, and merge decisions connected

## ADM-003: Python Remains the Shipped Implementation

- Date: 2026-03-26
- Status: accepted

Decision:

The repository continues to ship the Python implementation as the production tool.
The Rust code under `rust/edge-workspace-links-rs/` remains a parity-checked prototype and benchmark baseline, not an approved replacement.

Rationale:

- The measured Rust speedup is incremental, not transformative
- A full migration would still require workbook, packaging, and release parity
- The current Python implementation is already fast enough for the evaluated corpus

Reference:

- `docs/rust-evaluation.md`

## ADM-004: Agent Memory Lives in the Repository

- Date: 2026-03-26
- Status: accepted

Decision:

Repository context, durable decisions, and rolling work state must be stored in versioned repo documents:

- `AGENTS.md`
- `docs/agent-memory/repo-overview.md`
- `docs/agent-memory/decision-log.md`
- `docs/agent-memory/work-log.md`

Rationale:

- Lets a new agent resume work without relying on chat history
- Makes process changes reviewable
- Keeps project memory close to the code it governs

## ADM-005: Cross-Platform Desktop UI Work Uses Flutter First

- Date: 2026-03-26
- Status: accepted

Decision:

Issue `#21` will proceed with Flutter as the desktop UI track for Windows, macOS, and Linux.
The extraction and reporting backend remains Python initially through a JSON-based GUI contract instead of a backend rewrite.

Rationale:

- The roadmap goal is a highly modern desktop UI that can span multiple operating systems
- Flutter gives one visual system across supported desktop targets
- Keeping the existing Python backend avoids coupling the UI decision to a premature language migration

Reference:

- `docs/flutter-ui-evaluation.md`

## ADM-006: Native Path Picking Uses Platform Channels, Not Flutter Picker Plugins

- Date: 2026-03-26
- Status: accepted

Decision:

The Flutter desktop prototype uses small native runner integrations on Windows, macOS, and Linux for file and folder selection.
Do not make native path browsing depend on Flutter picker plugins for the baseline desktop workflow.

Rationale:

- Native path navigation is mandatory for the desktop UX
- Direct platform channels avoid extra plugin and symlink/tooling friction during local desktop development
- The approach keeps manual path entry available as a fallback while preserving native dialogs

Reference:

- `gui/flutter_app/windows/runner/flutter_window.cpp`
- `gui/flutter_app/macos/Runner/MainFlutterWindow.swift`
- `gui/flutter_app/linux/runner/my_application.cc`

## ADM-007: Flutter Desktop Bundles Ship a Native GUI Backend Binary

- Date: 2026-03-27
- Status: accepted

Decision:

Flutter desktop builds for issue `#21` bundle a host-native `edge-workspace-links-gui-backend` executable next to the app runtime.
The desktop runner should prefer that packaged backend on Windows, macOS, and Linux.
The Python module path remains a development fallback only when the packaged backend is absent.
GitHub Actions should verify the packaged backend and desktop bundle layout on native Windows, Linux, and macOS hosted runners.

Rationale:

- Release-style desktop bundles should not depend on a source checkout or an ambient Python environment
- One packaged-backend contract keeps desktop runtime behavior aligned across Windows, macOS, and Linux
- OS-native CI catches packaging regressions that cannot be validated honestly from a single host machine

Reference:

- `edge-workspace-links-gui-backend.spec`
- `gui/flutter_app/lib/services/backend_runner.dart`
- `.github/workflows/ci.yml`

## ADM-008: Official Releases Are Built and Published from GitHub Actions

- Date: 2026-03-28
- Status: accepted

Decision:

Official release assets must be built and published from GitHub-hosted Actions, not from a maintainer workstation.
The release workflow reruns the required quality gates before publishing any GitHub Release assets.
Release versions advance from the latest existing release tag with an explicit `patch`, `minor`, or `major` bump choice.
Legacy tags without a patch component, such as `v0.3`, are treated as `.0` patch releases when computing the next version.

Rationale:

- Removes workstation-specific release drift
- Ensures the published assets come from the same audited automation path as the quality gates
- Makes release numbering predictable and repeatable

Reference:

- `.github/workflows/release.yml`
- `scripts/release_version.py`

## ADM-009: `CONTRIBUTING.md` Is the Canonical Workflow Contract

- Date: 2026-04-01
- Status: accepted

Decision:

`CONTRIBUTING.md` is the canonical repository workflow contract.
Agent adapters (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, and
`.github/copilot-instructions.md`) point to it instead of restating the
process.
Canonical branch names use the `<actor>/<type>/<scope>/<task>-<id>` pattern,
with repo scopes limited to `cli`, `ui`, `parser`, `release`, `docs`, and
`shared`.
`Backlog` remains the fallback milestone when no thematic milestone fits.
Branch protection and required checks should mirror the live GitHub settings.

Rationale:

- Keeps the contribution operating system in one place
- Makes branch, PR, and review expectations machine-checkable
- Prevents the repo docs from drifting away from the live GitHub workflow

## ADM-010: PRs Land by Rebase Merge and Every Commit Uses Conventional Commits

- Date: 2026-12-02
- Status: accepted
- Supersedes: the squash-first merge policy in `CONTRIBUTING.md` that came with ADM-009 (#36)

Decision:

Rebase merge is the normal merge path, so each commit on a PR branch lands on
`main` as written. Squash merge stays available only as a maintainer exception.
Merge commits stay disabled.
Every commit subject on a PR branch uses the Conventional Commit format
`<type>(<scope>): <description>` with the canonical type and scope sets, the
same rule as the PR title, and the branch contains no merge commits (rebase onto
`main` instead of merging it in).
`.github/scripts/validate_contribution_guardrails.py` lists the commits between
the PR base and head and fails the `Contribution guardrails` check on any
non-conforming subject or merge commit. The workflow already checks out with
full history (`fetch-depth: 0`).
The repository setting `allow_rebase_merge` was `false` when this was decided;
the owner enables it before the first rebase-merged PR.

Rationale:

- Owner ruling on 2026-12-02: PRs in all his repositories land with rebase merge
- Under squash only the PR title and the squash commit were checked; under
  rebase every branch commit reaches `main`, so the rule must cover every commit
- `main` keeps each logical commit, so `git bisect` and `git revert` work per commit

Reference:

- `.github/scripts/validate_contribution_guardrails.py`
- `tests/test_contribution_guardrails.py`

## ADM-011: The Issue Rule Is the Shared One

- Date: 2026-12-26
- Status: accepted
- Supersedes: the issue-link check that came with ADM-009 (#28)

Decision:

This repository uses the issue rule shared by all of the owner's repositories:
no work and no pull request without an open GitHub issue that has a milestone.
The rule is a pinned block in `AGENTS.md`, and the `issue-rule` check enforces it.
The issue link is removed from
`.github/scripts/validate_contribution_guardrails.py`, together with the match
between the linked issue and the number in the branch name.
A small docs fix (`.md` files only, at most 20 lines) may say
`No issue: <reason>` instead.

Rationale:

- Several versions of the same rule had drifted apart between repositories
- One pinned copy that fails when it is edited by hand cannot drift again

Reference:

- `.github/workflows/issue-rule.yml`, `.github/actions/issue-rule/`
- `.github/issue-rule.json`
