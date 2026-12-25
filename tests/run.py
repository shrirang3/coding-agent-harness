"""Stage runner. With no argument, runs stages in order and stops at your next one."""

import importlib
import pathlib
import re
import sys
import unittest


def load_stages():
    stages = {}
    for path in sorted(pathlib.Path(__file__).parent.glob("test_*.py")):
        module = importlib.import_module(f"tests.{path.stem}")
        for name, case in vars(module).items():
            if match := re.match(r"Stage(\d+)$", name):
                stages[int(match[1])] = case
    return dict(sorted(stages.items()))


def main():
    stages = load_stages()
    selected = list(stages)
    if len(sys.argv) > 1:
        match = re.fullmatch(r"(\d+)(?:-(\d+))?", sys.argv[1])
        if not match:
            sys.exit("usage: ./check [STAGE | FIRST-LAST]")
        first, last = int(match[1]), int(match[2] or match[1])
        selected = [n for n in stages if first <= n <= last]
        if not selected:
            sys.exit(f"no such stage: {sys.argv[1]} (stages are 1-{max(stages)})")

    for number in selected:
        case = stages[number]
        result = unittest.TestResult()
        unittest.defaultTestLoader.loadTestsFromTestCase(case).run(result)
        problems = result.failures + result.errors
        print(f"{'FAIL' if problems else 'ok  '}  {number:>2}  {case.__doc__}", flush=True)
        if problems:
            for test, trace in problems:
                print(f"\n--- {test.id().split('.')[-1]}\n{trace}")
            sys.exit(f"Stage {number} is next. Its instructions are in roadmap/ (search for 'Stage {number}').")
    print(f"\nAll {len(selected)} selected stages pass.")


if __name__ == "__main__":
    main()
