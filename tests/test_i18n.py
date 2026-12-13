import unittest

from gto.i18n import normalize_language, t
from gto.plan import parse_plan, render_markdown
from gto.cli import build_parser


class I18nTests(unittest.TestCase):
    def test_chinese_locale_normalization(self):
        self.assertEqual(normalize_language("zh_CN.UTF-8"), "zh")

    def test_chinese_plan_output(self):
        report = parse_plan("", "zh")
        self.assertIn("Gentoo 更新计划", render_markdown(report, "zh"))
        self.assertIn("没有识别到软件包操作", render_markdown(report, "zh"))

    def test_translated_iuse_prompt(self):
        self.assertIn("逐个添加 USE 标记", t("iuse_intro", "zh"))

    def test_new_commands_are_parseable(self):
        parser = build_parser("zh")
        manifest = parser.parse_args(["ebuild", "manifest", "/tmp/demo.ebuild"])
        self.assertEqual(manifest.ebuild_command, "manifest")
        qa = parser.parse_args(["qa", "--repo", "my-overlay", "--target", "app-misc/demo"])
        self.assertEqual(qa.repo, "my-overlay")
        self.assertEqual(qa.target, ["app-misc/demo"])


if __name__ == "__main__":
    unittest.main()
