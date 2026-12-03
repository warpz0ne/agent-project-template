# Rules: quality and review

Quality bars, evals, tests and review. Questions for the owner go through the orchestrator.

## 1. Baseline score before approving a quality bar

Run one cheap baseline eval and show its score on the card before the owner approves any pass
bar, so the bar is informed, not aspirational.

## 2. Scores test the end-to-end product output, not one component

Every AI eval must score the code path the product actually ships. At the analyze step, check:
"does each [ai] eval score the shipped code path?" For example, an eval that scores a drafting
component the product never calls says nothing about the product.

## 3. Prove the graders first

Before anyone trusts a score, feed the graders canned good and bad outputs. The good ones must
pass and the bad ones must fail.

## 4. Harness items get their own drift check

Harness items get their own drift check, just like acceptance criteria. A harness item (for
example "live data only") must not be quietly swapped for something else (synthetic data).

## 5. Write invariant tests early; reviewers re-check invariants

Write invariant tests early, for example: money adds up, units are applied, status is set only
by code rules. Reviewers re-check the invariants every round, not just the latest diff, because
fix code can introduce new defects.

## 6. Code, not the model, decides "valid"

Only code rules decide whether an output is valid. The model may draft, but it never sets the
status. An unsupported drafted claim downgrades the output to a draft.
Every project runs tools/model-guard in CI: a retired or deprecated Claude model ID fails the build.

## 7. Review of the spec before any code

- Have a reviewer review the spec before any code is written.
- Reuse one reviewer agent across rounds (send the reply and fresh attachments).
- Set an explicit model per role, so each role is a known model.
- The tester is a separate pass from the reviewer.
- Which vendor may review and test is the harness's review rule, not this template's. When the
  project uses the harness (`agents.yml` says `harness.use_ours: true`), follow the review rule in
  `.kit/harness/AGENTS.base.md`. Without the harness this template sets no vendor requirement for
  reviewers or testers; the project's own rules decide.

## 8. Log usage completely

Log real and notional spend for every step, including the product's own model calls.
Notional means what the same tokens would cost on a metered API.

## 9. The orchestrator checks cheap facts itself, within data rules

The orchestrator verifies cheap, checkable facts itself instead of asking or delegating, but
only where data-residency rules allow it to touch the data.

## 10. Evals gate CI

Every project runs `scripts/eval-gate.sh` in CI. It runs the project's `evals/run.sh` when the file
exists, and once the file `evals/REQUIRED.txt` exists a missing or failing eval suite fails the
build. The full contract, and how it fits the spec workflow, is in specs-and-evals.md.
