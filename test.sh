#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONPATH="$PWD"
for suite in check test35 test40 test43; do
    python3 -B "tests/$suite.py"
done
