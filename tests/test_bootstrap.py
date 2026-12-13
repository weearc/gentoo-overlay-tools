import tempfile
import unittest
from gto.ebuild import create_ebuild, render_ebuild


SPEC = {
    "category": "app-portage", "package": "demo", "version": "9999",
    "description": "Demo", "homepage": "https://github.com/example/demo",
    "source": "git", "egit_repo_uri": "https://github.com/example/demo.git",
    "license": "MIT", "build_system": "python", "metadata": True,
    "python": {"backend": "setuptools", "compat": ["python3_14"], "tests": "unittest", "test_dir": "tests"},
}


class BootstrapTests(unittest.TestCase):
    def test_python_ebuild(self):
        text = render_ebuild(SPEC)
        self.assertLess(text.index("PYTHON_COMPAT"), text.index("inherit"))
        self.assertIn("inherit git-r3 distutils-r1", text)
        self.assertIn("DISTUTILS_SINGLE_IMPL=1", text)
        self.assertIn("distutils_enable_tests unittest", text)
        self.assertIn("\teunittest discover -s tests -v", text)
        self.assertNotIn('DEPEND=""', text)
        self.assertFalse(text.endswith("\n\n"))

    def test_metadata_preserved_and_dry_run(self):
        with tempfile.TemporaryDirectory() as directory:
            target, _ = create_ebuild(directory, SPEC, dry_run=True)
            self.assertFalse(target.parent.exists())
            target, _ = create_ebuild(directory, SPEC)
            metadata = target.parent / "metadata.xml"
            self.assertIn('<remote-id type="github">example/demo</remote-id>', metadata.read_text())
            metadata.write_text("custom")
            create_ebuild(directory, SPEC, force=True)
            self.assertEqual(metadata.read_text(), "custom")

    def test_unconditional_dependencies(self):
        with tempfile.TemporaryDirectory() as directory:
            _, text = create_ebuild(directory, {**SPEC, "dependencies": {"RDEPEND": ["dev-libs/example"]}})
            self.assertIn("\tdev-libs/example", text)

    def test_unsafe_substitution(self):
        with self.assertRaises(ValueError):
            render_ebuild({**SPEC, "description": "$(touch /tmp/unsafe)"})
