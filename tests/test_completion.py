import unittest
from unittest.mock import patch
from gto.cli import build_parser
from gto.completion import candidates, shell_script
from gto.doctor import inspect_environment


class CompletionTests(unittest.TestCase):
    def test_completion(self):
        self.assertIn("ebuild", candidates(build_parser("en"), [""]))
        self.assertEqual(candidates(build_parser("en"), ["--lang", "z"]), ["zh"])
        self.assertIn("create", candidates(build_parser("en"), ["ebuild", ""]))
        self.assertIn("--metadata", candidates(build_parser("en"), ["ebuild", "create", "--m"]))
        self.assertEqual(candidates(build_parser("en"), ["completion", "f"]), ["fish"])
        with patch("gto.completion._repos", return_value=["gentoo", "my-overlay"]):
            self.assertEqual(candidates(build_parser("en"), ["qa", "--repo", "my"]), ["my-overlay"])
        self.assertIn("_complete", shell_script("fish"))
        self.assertIn("#compdef gto", shell_script("zsh"))
        self.assertNotIn("repoman", inspect_environment()["tools"])
