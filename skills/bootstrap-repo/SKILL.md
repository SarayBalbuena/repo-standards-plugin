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
| `templates/github/ISSUE_TEMPLATE/todo.md` | `.github/ISSUE_TEMPLATE/todo.md` | Template for pending work. Also create the labels, asking first: `gh label create todo --color FBCA04 --description "Pending work left for later"` and `gh label create "in progress" --color 0E8A16 --description "Someone is working on it"` (skip the ones that exist). |
| `templates/claude/repo-standards.md` | `.claude/repo-standards.md` | The repo's own rules that extend the shared skills (commands, scopes, PR extras, dependency notes). Create it when missing; fill it with what the repo's copies of the shared skills and its `CLAUDE.md` say that the shared skills don't. |
| `templates/claude/settings.json` | `.claude/settings.json` | Add the `deny` rules to the existing list; keep the repo's `allow` rules and hooks. |
| `templates/github/ruleset-main.json` | GitHub setting, not a file (see *Protect `main`*) | Applied with `gh api` after the PR is merged. |

Also turn on *Automatically delete head branches* (a repo setting, not a file), asking first: `gh api -X PATCH repos/{owner}/{repo} -F delete_branch_on_merge=true`. Merged branches then disappear by themselves, and stacked PRs move to `main`.

Also make sure `package.json` has `"prepare": "[ -d .git ] && git config core.hooksPath .githooks || true"`, and that the hook files are executable (`chmod +x`, `git update-index --chmod=+x`).

## Steps

1. `git switch main && git pull --ff-only`, then `git switch -c chore/repo-standards`.
2. For each row: missing → copy the template (install). Present → `diff` it against the template and classify each difference as *missing standard* or *repo-specific addition*.
3. Show the user a table: file, status (`ok` / `missing` / `drift`), what would change. In **check** mode stop here.
4. Apply the missing standards, keeping the repo-specific additions.
5. Verify: YAML parses (`ruby -ryaml -e 'YAML.load_file(ARGV[0])' <file>`), hooks are executable, the repo's lint/build/test still pass.
6. Skills that duplicate this plugin's (`.claude/skills/create-pr`, `create-pull-request`, `consolidate-dependabot`): diff each against the plugin's, move every repo-specific rule into `.claude/repo-standards.md` (nothing may be lost), then remove the copy so the shared skill is used. Ask the user first. Repo-specific skills stay.
7. Open the PR with the `create-pull-request` skill: `[CHORE] - Adopt the shared repo standards`.

## Protect `main` (after the standards PR is merged)

`templates/github/ruleset-main.json` is a repository ruleset for the default branch: no deletion, no force push, changes only through a PR merged with squash, conversations resolved, and the checks `verify / verify` and `conventions / conventions` green and up to date. It needs no approvals, so one person can merge their own PRs.

1. **Only after** `ci.yml` and `pr-conventions.yml` call the shared workflows on `main`. The required checks have those names only then; earlier, every PR would wait for a check that never comes.
2. Confirm the names on the latest PR: `gh pr checks <n>`. If a repo keeps extra jobs, add their names to `required_status_checks`.
3. Look for an existing ruleset: `gh api repos/{owner}/{repo}/rulesets`. If one is called `main`, show it and replace it (`--method PUT .../rulesets/<id>`); otherwise create it (`--method POST .../rulesets`). Always with `--input templates/github/ruleset-main.json`.
4. **Ask the user before applying.** It changes a GitHub setting, not a file.
5. Check it: `gh api repos/{owner}/{repo}/rules/branches/main` lists the rules in force.

The same JSON can be imported by hand in *Settings → Rules → Rulesets → New ruleset → Import a ruleset*.

## Report

The table from step 3, whether the `main` ruleset is applied, what changed, what was kept as repo-specific, the secrets the user still has to add, and the PR URL.
