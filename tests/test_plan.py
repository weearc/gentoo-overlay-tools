import unittest

from gto.plan import parse_plan, render_markdown


SAMPLE = """These are the packages that would be merged, in order:
[binary  N g   ] dev-libs/uthash-2.3.0-r1-1::gentoo 90 KiB
[ebuild     U  ] app-doc/info-manual-31.1::gentoo [30.2::gentoo] 33 KiB
Total: 2 packages
!!! The following update has been skipped due to unsatisfied dependencies:
- app-i18n/librime-lua (masked by: ~amd64 keyword)
!!! The following binary packages have been ignored due to non matching USE:
"""


class PlanTests(unittest.TestCase):
    def test_package_summary(self):
        report = parse_plan(SAMPLE)
        self.assertEqual(report.summary["packages"], 2)
        self.assertEqual(report.summary["new"], 1)
        self.assertEqual(report.summary["upgrades"], 1)
        self.assertEqual(report.summary["download_mib"], round(123 / 1024, 2))

    def test_warning_detection(self):
        report = parse_plan(SAMPLE)
        self.assertTrue(report.skipped)
        self.assertTrue(report.masked)
        self.assertTrue(report.use_mismatches)

    def test_markdown(self):
        report = parse_plan(SAMPLE)
        self.assertIn("# Gentoo update plan", render_markdown(report))


if __name__ == "__main__":
    unittest.main()
