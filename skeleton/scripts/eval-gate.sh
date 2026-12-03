#!/usr/bin/env bash
# The project's eval gate. CI runs it on every pull request; see evals/README.md for the contract.
#   evals/run.sh present                        -> run it; a non-zero exit fails the gate
#   missing and evals/REQUIRED.txt exists           -> fail
#   missing and no evals/REQUIRED.txt               -> print a warning and pass
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."

if [ -f evals/run.sh ]; then
  echo "eval-gate: running evals/run.sh"
  bash evals/run.sh
  echo "eval-gate: evals passed"
elif [ -f evals/REQUIRED.txt ]; then
  echo "::error::eval-gate: evals/REQUIRED.txt exists but evals/run.sh does not" >&2
  exit 1
else
  echo "::warning::eval-gate: no evals/run.sh yet; passing because evals/REQUIRED.txt does not exist"
fi
