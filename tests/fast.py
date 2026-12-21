"""Give each suite a fresh process. Measure hook latency without competing Git fixtures."""

import os
import sys
import unittest
from pathlib import Path


def run(tests):
    result = unittest.TextTestRunner(verbosity=2 if e2e else 0).run(tests)
    if not result.wasSuccessful() or not result.testsRun:
        raise SystemExit(1)


if __name__ == "__main__":
    e2e = sys.argv[1:] == ["e2e"]
    folders = ["e2e"] if e2e else ["unit", "security"]
    batches = []
    count = 0
    for folder in folders:
        for path in sorted((Path("tests") / folder).glob("test_*.py")):
            suite = unittest.TestLoader().discover(str(path.parent), pattern=path.name)
            count += suite.countTestCases()
            if path.stem == "test_hooks_contract":
                run(suite)
            elif e2e:
                batches.extend(test for module in suite for case in module for test in case)
            else:
                batches.append(suite)
    children = []
    for batch in batches:
        pid = os.fork()
        if not pid:
            run(batch)
            os._exit(0)
        children.append(pid)
    statuses = [os.waitpid(pid, 0)[1] for pid in children]
    if not children or any(statuses):
        raise SystemExit(1)
    print("E2E" if e2e else "Unit and security", count, "passed")
