"""Evaluate the schema vocabulary used by the pinned manifests and payloads."""

import json
import re
from pathlib import Path

TYPES = {str: "string", list: "array", dict: "object", bool: "boolean", type(None): "null", int: "integer"}


def validate(value, schema, root=None, path="$"):
    def require(ok):
        if not ok:
            raise ValueError("schema mismatch at " + path)

    if root is None:
        root = schema
    if "$ref" in schema:
        ref = schema["$ref"]
        require(ref.startswith("#/$defs/"))
        validate(value, root["$defs"][ref.split("/")[-1]], root, path)
    if "type" in schema:
        types = schema["type"]
        require(TYPES.get(type(value)) in (types if isinstance(types, list) else [types]))
    if "const" in schema:
        require(type(value) is type(schema["const"]) and value == schema["const"])
    if "enum" in schema:
        require(value in schema["enum"])
    if "not" in schema:
        try:
            validate(value, schema["not"], root, path)
        except ValueError:
            pass
        else:
            require(False)
    if isinstance(value, dict):
        require(set(schema.get("required", [])) <= value.keys())
        for key, child in value.items():
            rule = schema.get("properties", {}).get(key, schema.get("additionalProperties", True))
            require(rule is not False)
            if rule is not True:
                validate(child, rule, root, path + "." + key)
    if isinstance(value, list):
        require(len(value) >= schema.get("minItems", 0))
        for i, child in enumerate(value):
            validate(child, schema.get("items", {}), root, f"{path}[{i}]")
    if isinstance(value, str):
        require(schema.get("minLength", 0) <= len(value) <= schema.get("maxLength", len(value)))
        if "pattern" in schema:
            require(re.search(schema["pattern"], value))
    if type(value) is int:
        require(schema.get("minimum", value) <= value <= schema.get("maximum", value))


if __name__ == "__main__":
    for name in ("hooks", "plugin"):
        path = Path("plugin") / (name + ".json")
        if name == "plugin" and not path.exists():
            continue
        manifest = json.loads(path.read_bytes())
        validate(manifest, json.loads(Path(f"schemas/agent-plugins-1.1.0/{name}.schema.json").read_bytes()))
        if name == "hooks" and (
            set(manifest["hooks"]) != {"PreToolUse"}
            or any(set(h) != {"command", "args"} for h in manifest["hooks"]["PreToolUse"])
        ):
            raise ValueError("expected portable PreToolUse only")
        print(f"{path} validated")
