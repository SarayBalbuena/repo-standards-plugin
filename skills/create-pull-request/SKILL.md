---
name: create-pull-request
description: Commit pending work and open a GitHub pull request following the shared repo standards - creates a <type>/<kebab> branch if on main, writes Conventional Commits, runs the repo's lint/build/test, pushes, and opens the PR with the "[TYPE] - Summary" title and the repo's PR template. Use when asked to "create a PR", "open a pull request", "commit and push", "ship this", "sube esto", "abre un PR", or "/create-pull-request". Never merges.
---

# Create pull request

The same rules hold in every repo. The `pr-conventions` CI check enforces them, so a PR that skips them fails.

## Repo extensions

Read `.claude/repo-standards.md` first if the repo has it. Its rules extend these: follow them where they add steps, commands, scopes, sections or are stricter. They never relax the hard rules below; if one seems to, follow the hard rule and tell the user.

## Hard rules

- **Never commit or push on `main`.** Never force-push. Never merge, and never enable auto-merge, unless the user asks for that specific merge.
- **Never stage** `.env*` (except `.env.example`), `coverage/`, `dist/`, `.idea/` or anything that looks like a secret. Stage explicit paths, never `git add -A`.
- Report real verification results. Never claim a check passed if it failed or did not run.
- **Write everything in English**: commit messages, PR titles and bodies, issues and comments, docs and acceptance criteria, code comments. Do this even when the user writes to you in another language; only your replies to the user follow their language. Quote the user's words in English too.

## 0. Inspect

```bash
git status --short
git branch --show-current
git diff --stat && git diff --cached --stat
git log --oneline main..HEAD
```

- No changes and no commits ahead of `main` → stop: nothing to open.
- Changes the current task did not make → ask which to include.
- Find the issue the work belongs to: the user names it, the branch is `<type>/<N>-…`, or `gh issue list --state open` has one that matches. Use it in steps 2 and 6 (see *Issues*).

## 1. Classify the change

| type | Use for | PR tag |
| --- | --- | --- |
| `feat` | new user-facing functionality | `[FEAT]` |
| `fix` | bug fix | `[FIX]` |
| `refactor` | code change with no behaviour change | `[REFACTOR]` |
| `style` | visual/CSS-only changes | `[STYLE]` |
| `test` | tests only | `[TEST]` |
| `docs` | documentation, CLAUDE.md, skills, agents | `[DOCS]` |
| `chore` | tooling, deps, config, CI, build | `[CHORE]` |
| `perf` | performance | `[PERF]` |

Optional **scope**: the main area touched, lowercase (`entries`, `auth`, `deps`, `ci`…). Reuse the scopes the repo already has in `git log --oneline -30`.

## 2. Branch

On `main`: `git switch -c <type>/<short-kebab-description>` (2–5 words, lowercase), or `<type>/<N>-<short-kebab-description>` when it works on issue #N. On a feature branch: stay. If the name exists, add `-2`.

**Keep PRs small.** Run `git diff --stat main...HEAD`. If it mixes unrelated concerns or passes ~500 changed lines (lockfiles excluded), propose a split before opening.

## 3. Verify

Use the commands in `.claude/repo-standards.md` (*Commands*), else the repo's `CLAUDE.md` (section *Commands*). If it names none, use the `package.json` scripts in CI order:

```bash
pnpm run lint
pnpm run build
pnpm exec vitest run     # never a watch-mode `pnpm test`
```

If the repo has a `verify-code` skill, run it first. A failure caused by this change → fix it. A failure that also happens on `main` → stop and report it with the output.

## 3b. Review

Before committing, review the change: run the repo's reviewer agent (`code-reviewer` or the one `.claude/repo-standards.md` names), or `/code-review` when the repo has none. Fix what it finds in the same branch and run step 3 again if you changed code. In the PR body (step 6) say that the review ran and what it found. If it could not run, say that instead.

## 4. Commit (Conventional Commits)

`<type>(<scope>): <imperative summary>`: lowercase start, no trailing period, ≤ 72 chars, scope optional. The `commit-msg` hook and the CI check enforce it.

```
feat(entries): add delete confirmation dialog
fix: show 0 min when there are no flights
chore(deps): bump vitest to 4.1.4
```

Body optional (the *why*, wrapped at ~72). Breaking change: `feat(api)!: …` plus a `BREAKING CHANGE:` footer. One logical change per commit. Add the attribution trailer the session requires. Use a heredoc (`git commit -F -`) for multi-line messages.

## 5. Push

```bash
git push -u origin HEAD
```

## 6. Open the PR

**Title**: `[TYPE] - <Short description in sentence case>`, one space each side of `-`, no trailing period, ≤ ~60 chars. Mixed PRs stack tags: `[CHORE][FEAT] - …`. It becomes the squash commit on `main`.

**Body**: the repo's `.github/pull_request_template.md`, filled in:
- **Delete** the `# Description` placeholder text (`Fixes feature`, `Please include a short summary…`): the CI check fails on it.
- Always keep `## Context` and `## List of changes`.
- Link the issue as the first bullet of `## Context`: `Closes #N` when the PR finishes it (GitHub closes it on merge), `Refs #N` when it does only part. The CI check requires it when the branch is `<type>/<N>-…`.
- Keep `## Testing` and `## Risk and how to revert` when the template has them.
- Keep the whole `# Type of change` list and tick exactly the matching boxes.
- `# UI/UX`: describe visual changes, or write "No UI changes."

Pass the body with `gh pr create --base main --title "[FEAT] - …" --body-file -` and a heredoc.

- A PR already exists for the branch (`gh pr view --json url`) → push and report its URL.
- No reviewers, labels or `--draft` unless asked. Never a bare `@name` in PR text.
- Append the PR attribution line the session requires.

### Issues

Pending work lives in GitHub issues (label `todo`, template `.github/ISSUE_TEMPLATE/todo.md`). Keep their state true:

| When | Do |
| --- | --- |
| Something is left for later ("déjalo como TODO") | `gh issue create --label todo` in the repo where the work belongs, with context, why, what to decide, workaround and done-when. Give the user the link. |
| Work on it starts | `gh issue edit <N> --add-assignee "@me" --add-label "in progress"`; branch `<type>/<N>-…`. |
| The PR finishes it | `Closes #N` in the body; the merge closes it. GitHub keeps the labels, so after the merge run `gh issue edit <N> --remove-label "in progress"`. |
| The PR does only part | `Refs #N` in the body, and after the merge `gh issue comment <N>` with what is done and what is left; keep `in progress` only while someone works on it, otherwise remove it. |
| Work stops without finishing | `gh issue edit <N> --remove-label "in progress"` and a comment with where it was left. |
| Done another way, or dropped | `gh issue close <N> --reason completed` or `--reason "not planned"`, with a comment that says why and links the commit or PR; remove `in progress` if it has it. |

### Stacked PRs

A PR whose base is another PR's branch. Merge bottom first with `--squash`. Repos have *Automatically delete head branches* on: GitHub deletes the merged branch and moves the child PR to `main` by itself. Never pass `gh pr merge --delete-branch`: that deletion closes the child instead. If the child still targets the old branch, run `gh pr edit <child> --base main`. Fix the conflicts the squash leaves with `git merge origin/main`. Never rebase or force-push.

## 7. Report

Branch, commits (`git log --oneline main..HEAD`), verification results and PR URL.
