import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from oups.core import Command, get_corrections, load_rules, replace_word  # noqa: E402


def fix(script, stderr="", code=1):
    return [c.command for c in get_corrections(Command(script, "", stderr, code), load_rules())]


class Rules(unittest.TestCase):
    def test_git_suggestion(self):
        err = "git: 'flo' is not a git command. See 'git --help'.\n\nThe most similar command is\n\tflow\n"
        self.assertEqual(fix("git flo init", err)[0], "git flow init")

    def test_git_several_suggestions(self):
        err = "git: 'sta' is not a git command.\n\nThe most similar commands are\n\tstatus\n\tstash\n"
        self.assertEqual(fix("git sta", err)[:2], ["git status", "git stash"])

    def test_cargo_did_you_mean(self):
        err = "error: no such subcommand: `buidl`\n\n\tDid you mean `build`?\n"
        self.assertEqual(fix("cargo buidl --release", err)[0], "cargo build --release")

    def test_pip_maybe_you_meant(self):
        err = 'ERROR: unknown command "instal" - maybe you meant "install"\n'
        self.assertEqual(fix("pip instal requests", err)[0], "pip install requests")

    def test_push_upstream(self):
        err = ("fatal: The current branch feat has no upstream branch.\n"
               "To push the current branch and set the remote as upstream, use\n\n"
               "    git push --set-upstream origin feat\n")
        self.assertEqual(fix("git push", err)[0], "git push --set-upstream origin feat")

    def test_sudo(self):
        err = "mkdir: cannot create directory '/x': Permission denied"
        self.assertEqual(fix("mkdir /x", err)[0], "sudo mkdir /x")

    def test_sudo_with_redirect(self):
        out = fix("echo 1 > /etc/foo", "bash: /etc/foo: Permission denied")
        self.assertEqual(out[0], "sudo bash -c 'echo 1 > /etc/foo'")

    def test_command_typo_swap(self):
        self.assertEqual(fix("sl -la", "bash: sl: command not found", 127)[0], "ls -la")

    def test_command_typo_distance(self):
        self.assertIn("grep foo file", fix("grpe foo file", "bash: grpe: command not found", 127))

    def test_command_typo_keeps_sudo(self):
        self.assertEqual(fix("sudo lss /", "sudo: lss: command not found", 1)[:0], [])
        self.assertIn("sudo ls /", fix("sudo lss /", "sudo: lss: command not found", 127))

    def test_path_typo(self):
        with tempfile.TemporaryDirectory() as tmp:
            os.mkdir(os.path.join(tmp, "Documents"))
            old = os.getcwd()
            os.chdir(tmp)
            try:
                err = "bash: line 1: cd: Documets: No such file or directory"
                self.assertEqual(fix("cd Documets", err)[0], "cd Documents")
                err = "cat: documents/a.txt: No such file or directory"
                self.assertEqual(fix("cat documents/a.txt", err), [])  # a.txt n'existe pas
            finally:
                os.chdir(old)

    def test_mkdir_p(self):
        err = "mkdir: cannot create directory 'a/b': No such file or directory"
        self.assertEqual(fix("mkdir a/b", err)[0], "mkdir -p a/b")

    def test_nothing_to_fix(self):
        self.assertEqual(fix("ls", "", 0), [])

    def test_replace_word(self):
        self.assertEqual(replace_word("echo flow flo", "flo", "x"), "echo flow x")


class Auto(unittest.TestCase):
    def test_confident_swap(self):
        from oups.rules import command_typo as ct
        self.assertEqual(ct.ranked("sl")[0].name, "ls")
        self.assertTrue(ct.is_confident(ct.ranked("sl")))

    def test_confident_common(self):
        from oups.rules import command_typo as ct
        cands = ct.ranked("grpe")
        self.assertEqual(cands[0].name, "grep")
        self.assertTrue(ct.is_confident(cands))

    def test_dangerous_listed(self):
        from oups.rules import command_typo as ct
        self.assertIn("rm", ct.DANGEROUS)


if __name__ == "__main__":
    unittest.main()
