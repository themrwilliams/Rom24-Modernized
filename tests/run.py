#!/usr/bin/env python3
"""Run the integration tests in parallel.

Usage: run.py [text ...]    Only run tests whose names contain some of the text.

ROM_BIN is the server to test (default: build/normal/rom). TEST_JOBS is the number of
tests to run at once.
"""

import os
import sys
import time
import unittest
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path


def flatten(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from flatten(item)
        else:
            yield item


def run_one(test):
    result = unittest.TestResult()
    started = time.monotonic()
    test.run(result)
    return test, result, time.monotonic() - started


def main():
    here = Path(__file__).resolve().parent
    tests = list(flatten(unittest.TestLoader().discover(str(here))))
    wanted = [text.lower() for text in sys.argv[1:]]
    if wanted:
        tests = [t for t in tests if any(w in t.id().lower() for w in wanted)]
    if not tests:
        sys.exit("no matching tests")

    jobs = int(os.environ.get("TEST_JOBS", min(8, os.cpu_count() or 1)))
    failed = 0
    started = time.monotonic()
    with ThreadPoolExecutor(jobs) as pool:
        for future in as_completed([pool.submit(run_one, t) for t in tests]):
            test, result, seconds = future.result()
            problems = result.failures + result.errors
            failed += bool(problems)
            status = "FAIL" if problems else "ok  "
            print(f"{status} {test.id()} ({seconds:.1f}s)", flush=True)
            for _, trace in problems:
                print(trace)
            if problems:
                print(getattr(test, "diagnostics", ""), flush=True)

    print(f"\n{len(tests) - failed} passed, {failed} failed "
          f"in {time.monotonic() - started:.1f}s")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
