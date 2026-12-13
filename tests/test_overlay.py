import tempfile
import unittest
from pathlib import Path

from gto.overlay import check_overlay


class OverlayTests(unittest.TestCase):
    def test_missing_metadata_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            findings = check_overlay(tmp)
        messages = " ".join(item.message for item in findings)
        self.assertIn("layout configuration", messages)
        self.assertIn("repository name file", messages)

    def test_valid_minimal_overlay(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "metadata").mkdir()
            (root / "profiles").mkdir()
            (root / "metadata/layout.conf").write_text("masters = gentoo\n")
            (root / "profiles/repo_name").write_text("local-overlay\n")
            pkg = root / "app-misc/demo"
            pkg.mkdir(parents=True)
            (pkg / "demo-1.ebuild").write_text('EAPI=8\n')
            (pkg / "Manifest").write_text("")
            self.assertEqual(check_overlay(root), [])


if __name__ == "__main__":
    unittest.main()
