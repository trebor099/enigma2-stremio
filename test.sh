#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONPATH="$PWD"
python3 -B tests/check_release_docs.py
for suite in check test35 test40 test50; do
    python3 -B "tests/$suite.py"
done
sh tests/check-release.sh
