import unittest

from gto.cli import main


class CliTests(unittest.TestCase):
    def test_doctor_json(self):
        self.assertEqual(main(["doctor", "--format", "json"]), 0)

    def test_plan_empty_returns_nonzero(self):
        self.assertEqual(main(["plan", "-"]), 1)


if __name__ == "__main__":
    unittest.main()
