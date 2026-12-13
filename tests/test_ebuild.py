import tempfile
import unittest
from pathlib import Path

from gto.ebuild import create_ebuild, render_ebuild, validate_spec


BASE_SPEC = {
    "category": "app-misc",
    "package": "demo",
    "version": "1.2.3",
    "eapi": "8",
    "source": "distfile",
    "build_system": "cmake",
    "description": "A demo package",
    "homepage": "https://example.org",
    "src_uri": "https://example.org/demo-1.2.3.tar.xz",
    "license": "MIT",
    "slot": "0",
    "keywords": "~amd64",
    "iuse": "+gui wayland",
    "required_use": "gui? ( wayland )",
    "bdepend": "dev-build/cmake",
    "depend": "dev-libs/example",
    "rdepend": chr(36) + "{DEPEND}",
}


class EbuildTests(unittest.TestCase):
    def test_distfile_cmake_scaffold(self):
        rendered = render_ebuild(BASE_SPEC)
        self.assertIn("EAPI=8", rendered)
        self.assertIn("inherit cmake", rendered)
        self.assertIn('IUSE="+gui wayland"', rendered)
        self.assertIn('REQUIRED_USE="gui? ( wayland )"', rendered)
        self.assertIn("SRC_URI=", rendered)

    def test_live_git_scaffold(self):
        spec = {
            **BASE_SPEC,
            "version": "9999",
            "source": "git",
            "build_system": "meson",
            "egit_repo_uri": "https://github.com/example/demo.git",
            "egit_branch": "main",
            "keywords": "",
        }
        rendered = render_ebuild(spec)
        self.assertIn("inherit git-r3 meson", rendered)
        self.assertIn("EGIT_REPO_URI=", rendered)
        self.assertNotIn("SRC_URI=", rendered)

    def test_git_requires_live_version(self):
        spec = {
            **BASE_SPEC,
            "source": "git",
            "egit_repo_uri": "https://github.com/example/demo.git",
        }
        with self.assertRaisesRegex(ValueError, "version 9999"):
            validate_spec(spec)

    def test_path_traversal_is_rejected(self):
        spec = {**BASE_SPEC, "category": "../outside"}
        with self.assertRaisesRegex(ValueError, "category"):
            render_ebuild(spec)

    def test_creation_does_not_overwrite_by_default(self):
        with tempfile.TemporaryDirectory() as tmp:
            target, _ = create_ebuild(tmp, BASE_SPEC)
            self.assertTrue(target.is_file())
            with self.assertRaises(FileExistsError):
                create_ebuild(tmp, BASE_SPEC)
            create_ebuild(tmp, BASE_SPEC, force=True)
            self.assertTrue(target.is_file())

    def test_output_cannot_escape_overlay(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, "inside the overlay"):
                create_ebuild(tmp, BASE_SPEC, output="../outside.ebuild", dry_run=True)


if __name__ == "__main__":
    unittest.main()
