#!/usr/bin/env python3
"""PreToolUse hook (Bash): never commit on main, never push to main.

Reads the hook JSON on stdin. Each sub-command of the Bash command is checked
on its own, in the directory it really runs in (`cd`, `git -C`). Heredoc
bodies and quoted text are ignored, so a PR body that mentions `main` is not a
push to main. Exit 2 blocks the call and sends stderr to Claude.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
import sys

PROTECTED = {"main", "master"}
SEPARATORS = {";", "&&", "||", "|", "&", "\n"}
HEREDOC = re.compile(r"<<-?\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1")
# git options that take a value as the next argument
GIT_OPTS_WITH_VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path"}


def strip_heredocs(command: str) -> str:
    """Drop the body of every heredoc, keeping the line that opens it."""
    out, lines, i = [], command.split("\n"), 0
    while i < len(lines):
        line = lines[i]
        out.append(line)
        markers = [m.group(2) for m in HEREDOC.finditer(line)]
        i += 1
        for marker in markers:
            while i < len(lines) and lines[i].strip() != marker:
                i += 1
            i += 1  # the terminator line
    return "\n".join(out)


def tokenize(command: str) -> list[str]:
    lexer = shlex.shlex(command.replace("\n", " ; "), posix=True, punctuation_chars=";&|")
    lexer.whitespace_split = True
    lexer.commenters = ""
    try:
        return list(lexer)
    except ValueError:  # unbalanced quotes: fall back to a plain split
        return command.split()


def segments(tokens: list[str]) -> list[list[str]]:
    result, current = [], []
    for token in tokens:
        if token in SEPARATORS:
            if current:
                result.append(current)
            current = []
        else:
            current.append(token)
    if current:
        result.append(current)
    return result


def branch_of(directory: str) -> str:
    try:
        return subprocess.run(
            ["git", "-C", directory, "branch", "--show-current"],
            capture_output=True, text=True, timeout=5,
        ).stdout.strip()
    except Exception:
        return ""


def resolve(base: str, path: str) -> str:
    path = os.path.expanduser(path)
    return os.path.normpath(path if os.path.isabs(path) else os.path.join(base, path))


def push_targets_protected(args: list[str], current_branch: str) -> bool:
    """True when a `git push` (args after `push`) would update main/master."""
    positional = [a for a in args if not a.startswith("-")]
    if "--all" in args or "--mirror" in args:
        return True
    refspecs = positional[1:]  # the first positional is the remote
    if not refspecs:
        # `git push` / `git push origin` push the current branch
        return current_branch in PROTECTED
    for spec in refspecs:
        spec = spec.lstrip("+")
        destination = spec.split(":", 1)[1] if ":" in spec else spec
        destination = destination.removeprefix("refs/heads/")
        if destination == "HEAD":
            destination = current_branch
        if destination in PROTECTED:
            return True
    return False


def check(command: str, project_dir: str) -> str | None:
    """Returns the reason to block, or None."""
    cwd = project_dir
    for seg in segments(tokenize(strip_heredocs(command))):
        # Leading VAR=value assignments do not change the command
        while seg and re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", seg[0]):
            seg = seg[1:]
        if not seg:
            continue
        if seg[0] == "cd":
            cwd = resolve(cwd, seg[1]) if len(seg) > 1 else os.path.expanduser("~")
            continue
        if seg[0] != "git":
            continue

        directory, i = cwd, 1
        while i < len(seg) and seg[i].startswith("-"):
            option = seg[i]
            if option == "-C" and i + 1 < len(seg):
                directory = resolve(directory, seg[i + 1])
            if option in GIT_OPTS_WITH_VALUE and "=" not in option:
                i += 2
            else:
                i += 1
        if i >= len(seg):
            continue
        subcommand, args = seg[i], seg[i + 1:]

        if subcommand == "commit":
            branch = branch_of(directory)
            if branch in PROTECTED:
                return f"never commit on {branch}. Create a branch first (git switch -c <type>/<kebab-desc>) or use repo-standards:create-pull-request."
        elif subcommand == "push":
            if push_targets_protected(args, branch_of(directory)):
                return "never push to main. Open a pull request (repo-standards:create-pull-request)."
    return None


def main() -> int:
    try:
        command = json.load(sys.stdin).get("tool_input", {}).get("command", "")
    except Exception:
        return 0
    reason = check(command, os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd())
    if reason:
        print(f"Blocked: {reason}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
