# evals/

This folder is the project's evals contract. CI runs `scripts/eval-gate.sh` on every pull request,
and that script runs `evals/run.sh` whenever the file exists.

- `evals/run.sh` runs every eval case and exits with a non-zero status if any case misses its
  pass bar. It prints one line per case with its score, so a failure can be read from the CI log.
- Eval cases use synthetic data only, and the pass bars are the ones the owner approved on a card
  after a cheap baseline run.
- Prove each grader on canned good and bad outputs before you trust a score. The good outputs
  must pass and the bad ones must fail.
- While the project is new there may be no `evals/run.sh` yet, and CI then prints a warning and
  passes. Once the first feature built from a spec ships, add the file `evals/REQUIRED.txt` (run
  `copier update --data require_evals=true`, or create the file yourself), and CI then fails
  whenever `evals/run.sh` is missing.

The full rule is in `.kit/template/standards/rules/specs-and-evals.md`.
