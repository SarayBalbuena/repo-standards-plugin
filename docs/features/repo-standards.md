# Feature: repo-standards

**Status**: In progress | **Last updated**: 2026-12-17
**Scope**: route/screen: Claude Code plugin (skills, hook) + reusable GitHub workflows + `templates/` | markets/variants: repos of the `SarayBalbuena` account with Node + pnpm (today `wind-tunnel-registry-backend` and `wind-tunnel-registry-frontend`) | devices: not applicable (CLI and GitHub Actions)
**Source**: user request

## User Story
- **As the** owner of several repos
- **I want** the same PR, commit, branch, CI and Dependabot rules in all of them, from any terminal
- **So that** I don't copy files by hand and no repo drifts

## Acceptance Criteria
<!-- layer: ac = checkable on real GitHub/Claude Code · regression = automated test in the repo · manual = judged by a person -->
- [ ] **AC-01: PR title** `layer: ac` `critical`
  - **Given** a PR to `main` in a repo that calls `pr-conventions.yml@v1`
  - **When** the title is `fix: something`, `[FEAT] -  double space` or `[FEAT] - Ends with a period.`
  - **Then** the `conventions` job fails with "Title must look like '[FEAT] - Short summary'…"; `[FIX] - Import sessions` or `[CHORE][FEAT] - Setup swagger` pass. `derived`: "to have the same rules"

- [ ] **AC-02: PR branch** `layer: ac`
  - **Given** a PR to `main`
  - **When** the branch is `Fix/Foo` or `feature-x`
  - **Then** the check fails with "Branch must be <type>/<kebab-desc>"; `fix/own-accounts-same-name` passes. `derived`

- [ ] **AC-03: PR body** `layer: ac`
  - **Given** a PR to `main`
  - **When** the body has no `## Context` or `## List of changes`, contains `Fixes feature` or `Please include a short summary`, or has no `- [x]` box
  - **Then** the check fails with the error for that section. `derived`

- [ ] **AC-04: Same commit format everywhere** `layer: ac` `critical`
  - **Given** a PR with a commit `Update readme` or `Fix: Capital`
  - **When** the check runs
  - **Then** it fails and lists that commit; `feat(entries): add delete dialog`, `fix: something`, `Merge branch 'main'`, `Revert "feat: add x"`, `fixup! feat: add x` and `squash! feat: add x` pass; `Revert stuff` fails. `derived`: "the same commit format for both"
  - *Revision 2026-12-17*: CI accepts the same exemptions as the local hook (`Revert "`, `fixup! `, `squash! `), which it used to reject.

- [ ] **AC-05: Local commit hook** `layer: regression`
  - **Given** `.githooks/commit-msg` from the skeleton
  - **When** the message is `Fix: Capital`, `feat: ends with period.` or `update readme`
  - **Then** it exits with 1; with `feat(entries): add delete dialog`, `fix: something`, `Merge branch 'main'`, `Revert "feat: add x"`, `fixup! feat: add x` or `squash! feat: add x` it exits with 0; with `Revert stuff` it exits with 1. `tests/test_hooks.py` checks that the hook and CI accept and reject the same messages. `derived`
  - *Revision 2026-12-17*: `Revert` is exempt only in the `git revert` format (`Revert "…"`).

- [ ] **AC-06: Claude does not commit or push on main** `layer: regression` `critical`
  - **Given** the plugin hook `hooks/block_main.py`, which checks each sub-command in the directory it runs in (`cd <repo> &&`, `git -C <repo>`)
  - **When** Claude runs `git commit` or `git push -u origin HEAD` in a repo on `main`, or `git push origin main`, `HEAD:main`, `+main` or `--all` from any branch
  - **Then** it exits with 2 and the message "Blocked: never …"; on a feature branch, `git commit` and `git push -u origin HEAD` exit with 0, as do `git push origin v1` from `main`, `git push -u origin HEAD; gh pr create --base main`, and heredoc or quoted text that mentions `git push origin main`. `derived`
  - *Revision 2026-12-17*: it used to be bypassed with `git -C` and `cd … &&`, and blocked `gh pr create --base main` in the same command as a push.

- [ ] **AC-07: Skeleton with bootstrap-repo** `layer: ac`
  - **Given** a repo missing some skeleton file
  - **When** `/repo-standards:bootstrap-repo` runs
  - **Then** the branch `chore/repo-standards` is created, the missing files are added keeping what is specific to the repo, and a PR `[CHORE] - Adopt the shared repo standards` is opened without merging. `derived`: "the skeleton etc."

- [ ] **AC-08: Reusable Dependabot consolidation** `layer: ac`
  - **Given** a repo that calls `dependabot-consolidate.yml@v1` with `secrets: inherit` and has `CLAUDE_CODE_OAUTH_TOKEN`
  - **When** there are open Dependabot PRs on Wednesday at 08:00 UTC
  - **Then** a single PR `[CHORE] - Consolidate dependency updates (YYYY-MM-DD)` is opened, the included PRs are closed and the consolidated PR is not merged. With 0 Dependabot PRs the `consolidate` job does not run. `derived`: "the Dependabot consolidation topic"
  - *Revision 2026-12-17*: if no `chore/dependabot-updates-*` PR is open at the end, the job fails with "No open chore/dependabot-updates-* PR after the run…"; without `DEPENDABOT_PR_TOKEN` it warns that CI will not run on the PR. It used to end green without a PR (backend, run 50069519293).

- [ ] **AC-09: Shared CI** `layer: ac`
  - **Given** a repo that calls `ci-node-pnpm.yml@v1`
  - **When** a PR is opened
  - **Then** on Node 24 (or the given `node-version`) it runs `pnpm audit --prod --audit-level=high`, lint, build and `pnpm exec vitest run` (or the given `test-command`), in that order, with actions that run on Node 24 (`actions/checkout@v5`, `actions/setup-node@v5`, `pnpm/action-setup@v5`), without the Node 20 warning. `derived`
  - *Revision 2026-12-17*: default Node 22 → 24. "Node has to be upgraded, it is on 20 and that is vulnerable"

- [ ] **AC-15: Merged branches delete themselves** `layer: ac`
  - **Given** a repo with *Automatically delete head branches* on (`delete_branch_on_merge: true`), as `bootstrap-repo` sets after asking
  - **When** a PR is squash-merged
  - **Then** its branch disappears from the remote without `--delete-branch`; if another PR was stacked on it, GitHub moves it to `main` instead of closing it. `derived`: "branches have to delete themselves when squash and merge is done"

- [ ] **AC-16: The plugin's own CI** `layer: ac`
  - **Given** a PR to `main` in `repo-standards-plugin`
  - **When** `Plugin CI` runs
  - **Then** it runs `python3 -m unittest discover -s tests`, checks that every JSON and YAML file parses and runs `claude plugin validate .`; if anything fails, the `verify` job fails. `derived`

- [ ] **AC-17: Repo-specific rules** `layer: ac`
  - **Given** a repo with `.claude/repo-standards.md` that asks, for example, for `pnpm lint:fix` before lint and the `verify-code` skill before every commit
  - **When** `repo-standards:create-pull-request` or `consolidate-dependabot` runs
  - **Then** the skill reads that file before acting and runs those steps and commands on top of the shared ones; if the file asked to relax a hard rule (commit on `main`, force-push, merge without being asked), it applies the hard rule and says so. `derived`: "add some file where each repo's own extended rules go"

- [ ] **AC-18: No copies of the shared skills** `layer: ac`
  - **Given** a repo with its own copies of `create-pull-request` or `consolidate-dependabot` in `.claude/skills/`
  - **When** `bootstrap-repo` runs and the user agrees
  - **Then** everything specific in those copies moves to `.claude/repo-standards.md` and the copies are deleted, so the plugin's skills are used. `derived`: "the repeated skills must use the new ones"

- [ ] **AC-19: Issue lifecycle** `layer: ac`
  - **Given** pending work in one of the repos
  - **When** it is left for later, started, finished with a PR, done only in part or dropped
  - **Then** there is an issue labelled `todo` (template `.github/ISSUE_TEMPLATE/todo.md`); when work starts it is assigned and labelled `in progress` and the branch is `<type>/<number>-…`; the PR that finishes it says `Closes #<number>`, the merge closes it and `in progress` is removed after the merge, so no closed issue keeps it; a partial one says `Refs #<number>` and leaves a comment with what is left; if dropped it is closed as `not planned` with the reason. `derived`: "for issues that are done or in progress, put rules where they belong"
  - *Revision 2026-12-17*: `in progress` is removed after the merge; GitHub kept it on #10 once closed.

- [ ] **AC-20: CI requires the issue link** `layer: regression`
  - **Given** a PR from `fix/78-extra-surnames`
  - **When** `pr-conventions` runs
  - **Then** it fails with "Branch is for issue #78: add 'Closes #78' (or 'Refs #78' …)" if the body has no `Closes|Fixes|Resolves|Refs #78`; `Closes #789` does not count; a branch that does not start with a number does not require it. `derived`

- [ ] **AC-21: Review before the PR** `layer: ac`
  - **Given** a change ready to commit in any of the repos
  - **When** Claude opens the PR with `create-pull-request`
  - **Then** before the commit the repo's reviewer agent runs (or `/code-review` if the repo has none), its findings are fixed in the same branch, and the PR body says the review ran and what it found. `derived`: "this should go in the plugins so the backend does it too"

- [ ] **AC-22: Everything written in English** `layer: ac`
  - **Given** a user who asks in Spanish or any other language
  - **When** Claude writes commits, PR titles and bodies, issues, docs, acceptance criteria or code comments through these skills
  - **Then** all of it is in English; only Claude's replies to the user follow the user's language. This plugin's README and this file are in English too. `derived`: "it has to always write it in English, even if I ask in Spanish"
  - *Revision 2026-12-17*: README and AC-01 to AC-20 translated (issue #10).

## Edge Cases and Validations
- [ ] **AC-10: Bot PRs** `layer: ac`
  - **Given** a PR opened by `dependabot[bot]` or another `*[bot]`
  - **When** `pr-conventions` runs
  - **Then** it succeeds with "Bot PR, skipped.". `derived`

- [ ] **AC-11: Plugin version in the consolidation** `layer: ac`
  - **Given** `plugin-ref: v1`
  - **When** the consolidation runs
  - **Then** the plugin is installed from a local checkout of `SarayBalbuena/repo-standards-plugin` at `v1` (`plugin_marketplaces: ./.repo-standards-plugin`), because `claude-code-action` only accepts URLs that end in `.git`. `derived`

- [ ] **AC-12: Only own repos, nothing from others** `layer: manual`
  - **Given** the plugin's content
  - **When** it is reviewed
  - **Then** it contains no Bluebox skills or references, nor anything from another organization. `derived`: "only my repos from here … nothing from SEAT:CODE"

- [ ] **AC-13: Protecting main** `layer: ac` `critical`
  - **Given** a migrated repo with `templates/github/ruleset-main.json` applied
  - **When** someone tries to delete `main`, force-push to `main`, push straight to `main`, or merge a PR with `verify / verify` or `conventions / conventions` red, out of date or without squash
  - **Then** GitHub refuses it; a PR with both checks green, up to date and squashed merges without approvals. `gh api repos/<owner>/<repo>/rules/branches/main` lists `deletion`, `non_fast_forward`, `pull_request` and `required_status_checks`. `derived`: "it should also protect the branches, can you make me a configuration .json?"

- [ ] **AC-14: Not applied before migrating** `layer: manual`
  - **Given** a repo whose checks are still called `test` or `conventions`
  - **When** `bootstrap-repo` runs
  - **Then** it does not apply the ruleset until `ci.yml` and `pr-conventions.yml` call the shared workflows on `main`, and asks before applying it. `derived`

## Manual checks
- [ ] `claude plugin validate .` passes (today: only the missing icon warning).
- [ ] `delete_branch_on_merge` is `true` in the backend, the frontend and the plugin repos.
- [ ] The `main` ruleset is active in every migrated repo (backend and frontend since 2026-12-17).
