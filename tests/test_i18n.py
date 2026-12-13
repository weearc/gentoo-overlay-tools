import unittest

from gto.i18n import normalize_language, t
from gto.plan import parse_plan, render_markdown


class I18nTests(unittest.TestCase):
    def test_chinese_locale_normalization(self):
        self.assertEqual(normalize_language("zh_CN.UTF-8"), "zh")

    def test_chinese_plan_output(self):
        report = parse_plan("", "zh")
        self.assertIn("Gentoo 更新计划", render_markdown(report, "zh"))
        self.assertIn("没有识别到软件包操作", render_markdown(report, "zh"))

    def test_translated_iuse_prompt(self):
        self.assertIn("逐个添加 USE 标记", t("iuse_intro", "zh"))


if __name__ == "__main__":
    unittest.main()
