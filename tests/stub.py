#!/usr/bin/env python3
"""Offline transport endpoints. Reject any unrecognised operation."""

import json
import os
import sys


def fixture(key):
    with open(os.path.join(os.environ["HOME"], key + ".json")) as f:
        return json.load(f)


def endpoint(name, args):
    home = os.environ["HOME"]
    with open(os.path.join(home, "calls"), "a") as log:
        log.write(json.dumps([name, *args]) + "\n")

    if name == "agy" and args == ["usage", "--json"]:
        print(json.dumps(fixture("usage")))
    elif name == "gh":
        if args == ["api", "user"] and os.path.isfile(os.path.join(home, "user.json")):
            print(json.dumps(fixture("user")))
        elif args[:2] == ["pr", "list"]:
            print(json.dumps(fixture("prs")[: int(args[args.index("--limit") + 1])]))
        elif args[:2] == ["pr", "view"]:
            print(json.dumps(fixture("view" + args[2])))
        elif args[0] == "api" and "/branches/" in args[1]:
            print('{"protected":true}')
        elif args[:2] == ["pr", "create"] and "--draft" in args:
            assert (
                "--auto" not in args and "--body-file" in args and args[args.index("--body-file") + 1] == "-"
            )
            assert sys.stdin.read()
            print("https://github.com/garden/sample/pull/42")
        else:
            sys.exit(2)
    elif name == "agentapi" and args[0] in ("new-conversation", "send-message"):
        print(json.dumps({"conversation_id": "chat-1"}))
    elif name == "with-secrets" and args[:3] == ["--keys", "GH_TOKEN", "--"]:
        os.execvp(args[3], args[3:])
    else:
        sys.exit(2)


if __name__ == "__main__":
    endpoint(os.path.basename(sys.argv[0]), sys.argv[1:])
