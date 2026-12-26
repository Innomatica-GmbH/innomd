"""No commit names an AI as its co-author (.github/check_coauthors.py), and nothing is
built from a history that has one."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

GITHUB = Path(__file__).resolve().parents[1] / ".github"


class CheckCoauthors(unittest.TestCase):
    """In a throwaway repository: no such commit may ever reach the public one."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.git("init", "-q")
        self.commit("first")

    def git(self, *args):
        done = subprocess.run(
            ["git", "-c", "user.name=a", "-c", "user.email=a@example.org", *args],
            cwd=str(self.folder), check=True, stdout=subprocess.PIPE)
        return done.stdout.decode().strip()

    def commit(self, message):
        self.git("commit", "-q", "--allow-empty", "-m", message)
        return self.git("rev-parse", "--short", "HEAD")

    def check(self):
        done = subprocess.run([sys.executable, str(GITHUB / "check_coauthors.py")],
                              cwd=str(self.folder), check=False, stdout=subprocess.PIPE)
        return done.returncode, done.stdout.decode()

    def test_an_ai_as_co_author_is_red_and_named(self):
        for line in ("Co-Authored-By: Claude <noreply@anthropic.com>",
                     "co-authored-by: CLAUDE", "CO-AUTHORED-BY: copilot <1@example.org>"):
            with self.subTest(line):
                bad = self.commit("work\n\n" + line)
                self.commit("a later commit does not hide it")
                code, said = self.check()
                self.assertEqual(code, 1)
                self.assertIn("{} work: {}".format(bad, line), said)
                self.git("reset", "-q", "--hard", "HEAD~2")

    def test_no_co_author_or_a_human_one_is_green(self):
        self.commit("work\n\nCo-Authored-By: Ada Lovelace <ada@example.org>")
        self.commit("work\n\nThe trailer Co-Authored-By is forbidden for Claude")
        self.assertEqual(self.check()[0], 0)

    def test_the_workflows_ask_with_the_whole_history_before_the_build(self):
        ask = "run: python3 .github/check_coauthors.py"
        for name, later in (("tests.yml", "  test:"), ("publish.yml", "run: python -m build")):
            with self.subTest(name):
                text = (GITHUB / "workflows" / name).read_text(encoding="utf-8")
                before = text[:text.index(ask)]
                self.assertIn("fetch-depth: 0", before)
                self.assertNotIn("continue-on-error", text)
                self.assertLess(text.index(ask), text.index(later))


if __name__ == "__main__":
    unittest.main()
