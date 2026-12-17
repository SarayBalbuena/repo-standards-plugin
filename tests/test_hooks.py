"""Tests for hooks/block_main.py and templates/githooks/commit-msg.

Run with: python3 -m unittest discover -s tests
"""

import json
import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOOK = ROOT / "hooks" / "block_main.py"
COMMIT_MSG = ROOT / "templates" / "githooks" / "commit-msg"
PR_CONVENTIONS = ROOT / ".github" / "workflows" / "pr-conventions.yml"


def make_repo(path: Path, branch: str) -> None:
    path.mkdir(parents=True)
    run = lambda *a: subprocess.run(["git", "-C", str(path), *a], check=True, capture_output=True)
    run("init", "-q", "-b", "main")
    run("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "chore: init")
    if branch != "main":
        run("switch", "-q", "-c", branch)


class BlockMainHookTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        base = Path(cls.tmp.name)
        cls.on_main = base / "on-main"
        cls.on_feature = base / "on-feature"
        make_repo(cls.on_main, "main")
        make_repo(cls.on_feature, "feat/x")

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def run_hook(self, command: str, project: Path) -> int:
        env = {**os.environ, "CLAUDE_PROJECT_DIR": str(project)}
        result = subprocess.run(
            ["python3", str(HOOK)],
            input=json.dumps({"tool_input": {"command": command}}),
            capture_output=True, text=True, env=env,
        )
        return result.returncode

    def assertBlocked(self, command, project):
        self.assertEqual(self.run_hook(command, project), 2, command)

    def assertAllowed(self, command, project):
        self.assertEqual(self.run_hook(command, project), 0, command)

    # Commits
    def test_commit_on_main_is_blocked(self):
        self.assertBlocked("git commit -m x", self.on_main)

    def test_commit_on_feature_is_allowed(self):
        self.assertAllowed("git commit -m x", self.on_feature)

    def test_git_dash_c_into_a_repo_on_main_is_blocked(self):
        self.assertBlocked(f"git -C {self.on_main} commit -m x", self.on_feature)

    def test_cd_into_a_repo_on_main_is_blocked(self):
        self.assertBlocked(f"cd {self.on_main} && git add . && git commit -m x", self.on_feature)

    def test_cd_into_a_feature_repo_is_allowed_from_main(self):
        self.assertAllowed(f"cd {self.on_feature} && git commit -m x", self.on_main)

    # Pushes
    def test_push_to_main_is_blocked_from_any_branch(self):
        for command in ["git push origin main", "git push origin HEAD:main",
                        "git push origin +main", "git push origin feat/x:refs/heads/main",
                        "git push --force origin master"]:
            self.assertBlocked(command, self.on_feature)

    def test_plain_push_on_main_is_blocked(self):
        self.assertBlocked("git push", self.on_main)
        self.assertBlocked("git push -u origin HEAD", self.on_main)

    def test_push_of_the_feature_branch_is_allowed(self):
        self.assertAllowed("git push -u origin HEAD", self.on_feature)
        self.assertAllowed("git push", self.on_feature)

    def test_pushing_a_tag_from_main_is_allowed(self):
        self.assertAllowed("git push origin v1", self.on_main)
        self.assertAllowed("git push origin refs/tags/v1:refs/tags/v1 --force", self.on_main)

    def test_main_in_another_command_is_not_a_push_to_main(self):
        self.assertAllowed(
            "git push -q -u origin HEAD; gh pr create --base main --title x", self.on_feature
        )

    def test_heredoc_body_is_ignored(self):
        command = (
            "gh pr create --base main --body-file - <<'EOF'\n"
            "Run git push origin main and git commit -m x here.\n"
            "EOF\n"
            "git push -u origin HEAD"
        )
        self.assertAllowed(command, self.on_feature)

    def test_quoted_text_is_not_a_command(self):
        self.assertAllowed('echo "git push origin main"', self.on_feature)

    def test_other_commands_are_allowed(self):
        self.assertAllowed("ls -la && git status", self.on_main)

    def test_bad_input_is_allowed(self):
        result = subprocess.run(["python3", str(HOOK)], input="not json", capture_output=True, text=True)
        self.assertEqual(result.returncode, 0)


class CommitMessageTest(unittest.TestCase):
    VALID = [
        "feat(entries): add delete dialog",
        "fix: something",
        "chore(deps)!: drop node 18",
        "Merge branch 'main' into feat/x",
        "Merge remote-tracking branch 'origin/main' into chore/x",
        'Revert "feat: add x"',
        "fixup! feat: add x",
        "squash! feat: add x",
    ]
    INVALID = [
        "Fix: Capital",
        "feat: ends with period.",
        "update readme",
        "Update access instructions in README",
        "Revert stuff",
    ]

    def run_hook(self, message: str) -> int:
        with tempfile.NamedTemporaryFile("w", delete=False) as f:
            f.write(message + "\n")
        try:
            return subprocess.run(["sh", str(COMMIT_MSG), f.name], capture_output=True).returncode
        finally:
            os.unlink(f.name)

    def test_local_hook(self):
        for message in self.VALID:
            self.assertEqual(self.run_hook(message), 0, message)
        for message in self.INVALID:
            self.assertEqual(self.run_hook(message), 1, message)

    def test_ci_check_agrees_with_the_local_hook(self):
        """The PR conventions check must accept and reject the same commits."""
        workflow = PR_CONVENTIONS.read_text()
        exempt = re.search(r"grep -Ev '(\^\(Merge[^']*)'", workflow).group(1)
        rule = re.search(r'grep -Ev "(\^\(\$types\)[^"]*)"', workflow).group(1)
        rule = rule.replace("$types", "feat|fix|refactor|style|test|docs|chore|perf")
        for message in self.VALID + self.INVALID:
            accepted_by_ci = bool(re.search(exempt, message)) or bool(re.search(rule, message))
            accepted_locally = self.run_hook(message) == 0
            self.assertEqual(accepted_by_ci, accepted_locally, message)


if __name__ == "__main__":
    unittest.main()


class IssueLinkTest(unittest.TestCase):
    """A branch <type>/<N>-... must link issue #N in the PR body."""

    def run_rule(self, branch: str, body: str) -> bool:
        workflow = PR_CONVENTIONS.read_text()
        sed = re.search(r"sed -nE '([^']*)'", workflow).group(1)
        grep = re.search(r'grep -Eiq "(\(close[^"]*)"', workflow).group(1)
        script = (
            f'issue=$(printf "%s" "$BRANCH" | sed -nE \'{sed}\'); '
            f'[ -z "$issue" ] && exit 0; '
            f'printf "%s" "$BODY" | grep -Eiq "{grep}"'
        )
        result = subprocess.run(["bash", "-c", script], env={**os.environ, "BRANCH": branch, "BODY": body})
        return result.returncode == 0

    def test_branch_for_an_issue_needs_the_link(self):
        self.assertTrue(self.run_rule("fix/78-extra-surnames", "- Closes #78"))
        self.assertTrue(self.run_rule("fix/78-extra-surnames", "- Refs #78, the rest later"))
        self.assertTrue(self.run_rule("fix/78-extra-surnames", "- fixes #78"))
        self.assertFalse(self.run_rule("fix/78-extra-surnames", "- Closes #789"))
        self.assertFalse(self.run_rule("fix/78-extra-surnames", "- No link"))

    def test_branch_without_a_number_needs_nothing(self):
        self.assertTrue(self.run_rule("feat/history-scan-range", "- No link"))
