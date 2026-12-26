# AGENTS

Read `CONTRIBUTING.md` first. It is the canonical workflow contract for this
repository.

## Repo Map

- `README.md`: user-facing product and usage guide
- `docs/agent-memory/repo-overview.md`: repo map and stable context
- `docs/agent-memory/decision-log.md`: durable architecture and workflow decisions
- `docs/agent-memory/work-log.md`: rolling handoff log

## Live Source of Truth

GitHub is the live source of truth for:

- issues and milestones
- CI, release, and smoke-test runs
- releases and branch protection

If a number or milestone in markdown does not match GitHub, GitHub wins.

## Before You Edit

1. follow the issue rule at the end of this file
2. ensure the issue has a milestone; use `Backlog` when no thematic milestone fits
3. create a branch before editing
4. follow the canonical branch format from `CONTRIBUTING.md`

Do not implement non-trivial work directly on `main`.

## Working Rules

- Check `git status --short` before editing anything.
- Do not overwrite or revert unrelated user changes.
- Keep user-facing behavior, tests, and docs aligned in the same branch.
- Use the quality gates in `README.md` and `.github/workflows/ci.yml` for the
  area you touched.

## Mandatory CI and Contribution Rules

### CI failure triage

When any CI check fails on a pull request:

1. pull the failed step logs first with `gh run view <run_id> --log-failed`
2. diagnose the root cause from those logs before changing anything
3. fix, run the relevant local quality gates, and push the fix

Do not guess at CI failures from check names or status icons alone.

### Pre-flight contribution guardrails

Before opening or updating a pull request, validate the contribution
guardrails locally:

1. branch name matches `<actor>/<type>/<scope>/<task>-<id>` using only the
   allowed segment values from `CONTRIBUTING.md`
2. PR title uses `<type>(<scope>): <description>` with the same `type` and
   `scope` as the branch
3. PR body links the issue as the issue rule at the end of this file asks
4. every commit subject on the branch uses `<type>(<scope>): <description>`
   with the allowed values, and the branch has no merge commits (PRs land by
   rebase merge, so each commit reaches `main` as written)

Verify with the guardrail script against a synthetic PR event payload:

```powershell
python .github\scripts\validate_contribution_guardrails.py --event-path .\guardrails-event.json
```

```json
{
  "pull_request": {
    "head": { "ref": "local/docs/docs/ci-triage-guardrails-33" },
    "title": "docs(docs): add action failure triage and contribution guardrail rules",
    "body": "Closes #33"
  }
}
```

Adjust the payload to the current branch, PR title, and body. To check the
commit subjects too, add `"sha"` to `head` (the branch tip) and a
`"base": { "sha": "..." }` entry (the output of `git merge-base origin/main HEAD`);
the CI payload always carries both.

## Durable Memory

Keep these files current when the workflow or repo posture changes:

- `docs/agent-memory/repo-overview.md`
- `docs/agent-memory/decision-log.md`
- `docs/agent-memory/work-log.md`

## Agent execution protocol

Agent-managed issues on the owner-scope GitHub Project #3 ("Portfolio Workspace and
Site Readiness") follow the shared **agent execution protocol**: the `Agent State`
lifecycle (`Agent Todo → Agent Working → Agent Needs Input | Agent Review | Agent Done`),
idempotent receipt comments (`AGENT CLAIMED` / `AGENT BLOCKED` / `AGENT DONE`), and the
`needs-input` hard stop. Drive state with the receipt scripts, not ad-hoc project edits.

Canonical spec and tooling live in `koletsos-portfolio`:
- Protocol: https://github.com/pcoletsos/koletsos-portfolio/blob/main/docs/agent-execution-protocol.md
- Scripts: https://github.com/pcoletsos/koletsos-portfolio/tree/main/scripts
  (`github-agent-receipt.ps1`, `github-agent-needs-input.ps1`, `github-agent-queue.ps1`)

<!-- issue-rule:start -->
## Issue rule: no work without an issue

This block is a pinned copy from `github-agent-execution-protocol` (`docs/issue-rule.md`). Change it there, not here.

1. **Before the first edit**, find the open GitHub issue whose scope covers the work. This applies to every feature, fix, refactor, review finding and problem noticed along the way.
2. **If none covers it, create one first**, with the outcome, the scope and how it will be checked. Creating this issue needs no further approval. Never write the issue after the work to satisfy the rule.
3. **If the work belongs to a parent issue**, create a sub-issue for this task and use that one.
4. **Every pull request links its issue** in the description: `Closes #123` when it finishes the issue, `Part of #123` when more pull requests follow. A plain mention is not a link.
5. **The only exceptions** are dependency-update bots, and small docs fixes or paths listed in `.github/issue-rule.json`; those pull requests say `No issue: <reason>`. Agent rules and workflows always need an issue.
6. **A red `issue-rule` check is a stop**, even where GitHub allows the merge. Fix the link; never weaken the check to pass it.

`close_issue_at` in `.github/issue-rule.json` says when the issue closes: `merge`, or `done` when the board closes it after the last step.

This rule approves creating issues only. Pushing, merging, publishing and deleting still follow this repository's other rules.
<!-- issue-rule:end -->
