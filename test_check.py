import copy
import unittest

from check import check_baseline


class BaselineTests(unittest.TestCase):
    def setUp(self):
        self.baseline = {
            "server": {"name": "mesh"}, "protocol": "2024-11-05",
            "tools": {"list": {"type": "object", "properties": {}}},
        }

    def test_additional_tool_is_allowed(self):
        current = copy.deepcopy(self.baseline)
        current["tools"]["read"] = {"type": "object"}
        self.assertEqual(check_baseline(current, self.baseline), [])

    def test_removed_tool_is_detected(self):
        current = copy.deepcopy(self.baseline)
        del current["tools"]["list"]
        self.assertEqual(check_baseline(current, self.baseline), ["removed tool: list"])

    def test_schema_change_is_detected(self):
        current = copy.deepcopy(self.baseline)
        current["tools"]["list"]["required"] = ["channel"]
        self.assertEqual(check_baseline(current, self.baseline), ["changed input schema: list"])
