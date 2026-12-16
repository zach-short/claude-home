#!/bin/sh
# CI entry point. Runs the unit tests and keeps the log for the release checklist.
cd "$(dirname "$0")/.." || exit 1
mkdir -p ci
echo "== unit tests"
python3 -m unittest discover -s tests -t . -v 2>&1 | tee ci/last-run.log
echo "== done"
