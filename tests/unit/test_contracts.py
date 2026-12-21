import json
import unittest

from contracts import validate
from support import ROOT


class Contracts(unittest.TestCase):
    def test_hook_schema(self):
        schema = json.loads((ROOT / "schemas/agent-plugins-1.1.0/hooks.schema.json").read_text())
        for handler in ({}, {"command": "x", "args": [1]}, {"command": "x", "matcher": "x"}, {"command": ""}):
            with self.assertRaises(ValueError):
                validate({"$schema": schema["$id"], "hooks": {"PreToolUse": [handler]}}, schema)

    def test_manifest_schema(self):
        schema = json.loads((ROOT / "schemas/agent-plugins-1.1.0/plugin.schema.json").read_text())
        for data in (
            {"name": "a--b"},
            {"name": "ok", "author": {"other": 1}},
            {"name": "ok", "extensions": {"a": 1}},
        ):
            with self.assertRaises(ValueError):
                validate(dict(data, **{"$schema": schema["$id"]}), schema)
