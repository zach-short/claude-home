"""Run one unittest file and write per-test results as JSON.

Usage: python3 pyunit_json.py TEST_FILE OUT_JSON
The test file's directory is not put on sys.path; the working directory is.
"""
import importlib.util
import json
import os
import sys
import traceback
import unittest


def main():
    test_file, out = sys.argv[1], sys.argv[2]
    sys.path.insert(0, os.getcwd())
    results = {}
    try:
        spec = importlib.util.spec_from_file_location("hidden_tests", test_file)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        suite = unittest.defaultTestLoader.loadTestsFromModule(mod)
    except BaseException:
        with open(out, "w") as f:
            json.dump({}, f)
        traceback.print_exc()
        sys.exit(2)

    class Collector(unittest.TestResult):
        def _name(self, test):
            return f"{type(test).__name__}.{test._testMethodName}"

        def addSuccess(self, test):
            results[self._name(test)] = {"status": "pass"}

        def addFailure(self, test, err):
            results[self._name(test)] = {"status": "fail", "detail": self._exc_info_to_string(err, test)[-300:]}

        def addError(self, test, err):
            name = self._name(test) if hasattr(test, "_testMethodName") else str(test)
            results[name] = {"status": "error", "detail": self._exc_info_to_string(err, test)[-300:]}

        def addSkip(self, test, reason):
            results[self._name(test)] = {"status": "skip", "detail": reason}

        def addExpectedFailure(self, test, err):
            results[self._name(test)] = {"status": "fail", "detail": "expected failure marker"}

        def addUnexpectedSuccess(self, test):
            results[self._name(test)] = {"status": "fail", "detail": "unexpected success marker"}

    suite.run(Collector())
    with open(out, "w") as f:
        json.dump(results, f, indent=1)


if __name__ == "__main__":
    main()
