# repo-standards

Claude Code plugin and GitHub workflows with the shared rules of my repos: pull requests, commits, branches, Dependabot consolidation and the `.github` skeleton.

## Rules

- **Branches**: `<type>/<kebab-description>`. Never commit or push on `main`.
- **Commits**: Conventional Commits, `type(scope): lowercase summary`, scope optional, no trailing period.
- **PR titles**: `[TYPE] - Summary`. It becomes the commit on `main` after the squash.
- **PR body**: the repo's template, with `Context`, `List of changes` and `Type of change` ticked.
- **Types**: `feat`, `fix`, `refactor`, `style`, `test`, `docs`, `chore` and `perf`.
- **Merge**: always done by a person. Neither the skills nor the workflows merge.
- **Merged branches**: deleted automatically (*Automatically delete head branches*). In stacked PRs, GitHub moves the child PR to `main`.
- **Language**: commits, PRs, issues, docs, acceptance criteria and code comments are written in English.

## What it includes

| Piece | Where | What it does |
| --- | --- | --- |
| `create-pull-request` | skill | Branch, commits, verification, review, push and PR following the rules |
| `consolidate-dependabot` | skill | Combines the Dependabot PRs into one, fixes what they break and closes the originals |
| `bootstrap-repo` | skill | Installs the skeleton in a repo, or compares an existing one with it |
| `block_main.py` | hook | Stops Claude from committing on `main` and pushing to `main`. Checks each sub-command on its own (`cd`, `git -C`, heredocs), with tests in `tests/` |
| `pr-conventions.yml` | reusable workflow | Checks the PR title, branch, body, commits and issue link |
| `ci-node-pnpm.yml` | reusable workflow | lint → build → test, with `pnpm audit` and optional coverage |
| `dependabot-consolidate.yml` | reusable workflow | Runs `consolidate-dependabot` with `claude-code-action` |
| `templates/` | files | PR template, TODO issue template, `dependabot.yml`, workflows that call the reusable ones, git hooks, `deny` rules, the repo extensions file and the ruleset that protects `main` |

## Issues

Pending work lives in GitHub issues, never in loose notes.

| When | What to do |
| --- | --- |
| Something is left for later ("leave it as a TODO") | An issue labelled `todo` in the repo where the work belongs, from the template `.github/ISSUE_TEMPLATE/todo.md`: context, cause, what to decide, workaround meanwhile and when it is done. |
| Work on it starts | Assign it, label it `in progress`, and name the branch `<type>/<number>-<description>`, for example `fix/78-extra-surnames`. |
| The PR finishes it | `Closes #<number>` in the body: GitHub closes it on merge. GitHub keeps the labels, so remove `in progress` after the merge. |
| The PR does only part | `Refs #<number>` and, after the merge, a comment on the issue with what is done and what is left. |
| Work stops unfinished | Remove `in progress` and comment where it was left. |
| Done another way, or dropped | Close it as `completed` or `not planned`, with a comment that explains why. |

`pr-conventions` checks it: if the branch starts with a number, the PR must link that issue with `Closes`, `Fixes`, `Resolves` or `Refs`.

## Repo-specific rules

Each repo can have `.claude/repo-standards.md` (template in `templates/claude/repo-standards.md`) with what applies only to it: commands, steps before committing, scopes, extra PR sections, care when upgrading dependencies and code conventions. The skills read it before acting.

- It adds rules or makes them stricter; it never relaxes the shared ones (nothing on `main`, no force-push, no merge unless asked, the format checked in CI).
- It replaces copies of the skills inside the repo: `bootstrap-repo` moves what is specific in those copies into this file and removes them, so the plugin's version is always used.

## Installation

```bash
claude plugin marketplace add SarayBalbuena/saray-plugins
claude plugin install repo-standards@saray-plugins --scope user
```

In each repo, run `/repo-standards:bootstrap-repo`. It adds what is missing, keeps what is specific to the repo and opens a PR.

## Reusable workflows

Each repo only has a short file that calls the pinned version:

```yaml
jobs:
  conventions:
    uses: SarayBalbuena/repo-standards-plugin/.github/workflows/pr-conventions.yml@v1
```

Dependabot consolidation needs, in each repo, the secret `CLAUDE_CODE_OAUTH_TOKEN` (`claude setup-token`) and the secret `DEPENDABOT_PR_TOKEN` (a PAT): without it the consolidated PR cannot be opened, or CI does not run on it and the `main` ruleset blocks its merge.

## Protecting `main`

`templates/github/ruleset-main.json` is a GitHub ruleset for the default branch:

- The branch cannot be deleted or force-pushed.
- Every change goes through a PR, merged with squash and with conversations resolved.
- The checks `verify / verify` and `conventions / conventions` must be green and up to date with `main`.
- It requires no approvals, so you can merge your own PRs.

`bootstrap-repo` applies it after migrating the repo, because those checks do not exist before. By hand, import it in *Settings → Rules → Rulesets → New ruleset → Import a ruleset*, or apply it with:

```bash
gh api --method POST repos/<owner>/<repo>/rulesets --input templates/github/ruleset-main.json
```

## Versions

Repos use the `v1` tag. A compatible change moves `v1`; a breaking change creates `v2`. Bump `version` in `.claude-plugin/plugin.json` on every change, so `claude plugin update` picks it up.
