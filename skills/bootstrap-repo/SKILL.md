---
name: bootstrap-repo
description: Install or check the shared repo standards in the current repo - PR template, dependabot.yml, CI / PR-conventions / Dependabot-consolidation workflows that call the reusable ones, git hooks (no commits on main, Conventional Commits, checks before push) and Claude deny rules. Use when asked to "set up the repo standards", "bootstrap this repo", "aplica las normas", "check the repo against the standards", "sync standards", or "/bootstrap-repo". Reports drift; never overwrites repo-specific additions without asking.
---

# Bootstrap or sync the repo standards

The templates live in this plugin under `${CLAUDE_PLUGIN_ROOT}/templates/`. Two modes:

- **install**: the repo lacks some standard file → add it.
- **check** (default when every file exists): compare and report drift. Change nothing unless the user asks.

## Hard rules

- Work on a branch (`chore/repo-standards`), never on `main`. Open the result with the `create-pull-request` skill. Never merge.
- **Never drop repo-specific additions.** Many repos extend the base on purpose (extra Dependabot groups, a formatter in `pre-commit`, extra CI steps, more PR template sections). Merge the base into them; when unsure, show the diff and ask.
- Only for repos of the user's own GitHub account. Don't touch anything else.

## Files

| Template | Goes to | How to merge |
| --- | --- | --- |
| `templates/github/pull_request_template.md` | `.github/pull_request_template.md` | Must keep `## Context`, `## List of changes`, `# Type of change` (the CI check needs them). Extra sections are fine. |
| `templates/github/dependabot.yml` | `.github/dependabot.yml` | Keep the `minor-and-patch` group, weekly schedule and `not merge` label. Keep the repo's extra groups (and their `exclude-patterns`). |
| `templates/github/workflows/ci.yml` | `.github/workflows/ci.yml` | Calls `ci-node-pnpm.yml@v1`. Carry over what the repo's CI did as `with:` inputs (`test-command`, `coverage-report`…). Steps it cannot express stay as an extra job. |
| `templates/github/workflows/pr-conventions.yml` | `.github/workflows/pr-conventions.yml` | Replace any local copy of the check. |
| `templates/github/workflows/dependabot-consolidate.yml` | `.github/workflows/dependabot-consolidate.yml` | Replace a local copy. Tell the user the repo needs the secret `CLAUDE_CODE_OAUTH_TOKEN` (and optionally `DEPENDABOT_PR_TOKEN`); check with `gh secret list`. |
| `templates/githooks/{pre-commit,commit-msg,pre-push}` | `.githooks/` | Keep repo-specific steps in `pre-commit` (formatter, styleguide) below the main-branch check. `pre-push` should run the repo's own lint/build/test commands. |
| `templates/claude/settings.json` | `.claude/settings.json` | Add the `deny` rules to the existing list; keep the repo's `allow` rules and hooks. |

Also make sure `package.json` has `"prepare": "[ -d .git ] && git config core.hooksPath .githooks || true"`, and that the hook files are executable (`chmod +x`, `git update-index --chmod=+x`).

## Steps

1. `git switch main && git pull --ff-only`, then `git switch -c chore/repo-standards`.
2. For each row: missing → copy the template (install). Present → `diff` it against the template and classify each difference as *missing standard* or *repo-specific addition*.
3. Show the user a table: file, status (`ok` / `missing` / `drift`), what would change. In **check** mode stop here.
4. Apply the missing standards, keeping the repo-specific additions.
5. Verify: YAML parses (`ruby -ryaml -e 'YAML.load_file(ARGV[0])' <file>`), hooks are executable, the repo's lint/build/test still pass.
6. Remove skills that duplicate this plugin's (`.claude/skills/create-pr`, `create-pull-request`, `consolidate-dependabot`) only if the user agrees; repo-specific skills stay.
7. Open the PR with the `create-pull-request` skill: `[CHORE] - Adopt the shared repo standards`.

## Report

The table from step 3, what changed, what was kept as repo-specific, the secrets the user still has to add, and the PR URL.
