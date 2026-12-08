# Rules: cost and models

How agents pick models and lanes, and how they check spending limits and cost estimates.
Questions for the owner go through the orchestrator.

## 1. Name the model on every agent launch

Name the model explicitly on every agent launch. Never rely on a platform's default model,
because a default can silently move work onto a paid tier. A model that is billed per request
needs a reason, and new spend needs a card first (working-rules.md rule 1).

## 2. Read limits back from the vendor; never type them by hand

Never write a spending cap, limit or "verified" label by hand. Read it back from the vendor's
own interface or API and record where and when you read it. If you cannot, label it
"not machine-verified".

## 3. Lanes are written down per project

Write down each project's lanes: which model or tool plays builder, reviewer and tester.
Prefer lanes already paid for by an existing plan over metered ones. When the project uses
the harness, its review rule in `.kit/harness/AGENTS.base.md` decides which vendor may review and
test. A review-only lane is never asked to make fixes. Any new paid service or spend still needs a card.

## 4. A data rule decides which tester may see which code

Write the project's data rule next to its lanes. The data rule can rule out a vendor.
For example, if a project's data must not go to one vendor, that vendor's model cannot be its
tester or reviewer.

## 5. Check lane sign-in state live

Check whether a lane is signed in right before relying on it. Never go from memory or an old
card.

## 6. Calibrate cost estimates

Give a cost range before a metered run. Record the actual next to it in the spend log. Correct
the next estimate from it. Say on the card when the actual is well over the range.

## 7. Efficiency, never at the cost of quality or security

Spend the fewest tokens, dollars and CI minutes that still give the full result. Never skip or
weaken a review, test or security check to save money. Bundle small related changes into one
PR. Review once local tests pass, then re-send only changed files; on a vendor error re-run
only the failed part, and on a spend-cap error stop and tell the orchestrator. Don't send bulk
data that tests already pin (generated, vendored, lockfiles, media); always send code, config,
migrations, workflows and anything security-relevant. Keep prompt prefixes fixed so caching
applies. Use as few agents as the job needs. Log the cost per run.

## 8. CI minutes: push once, re-run only the failure

Every push starts a CI run: know that before pushing, run the tests locally first, and batch
related changes into one PR rather than several that each need a run. Say what a step will cost
before taking it. When a check fails, reproduce only that check locally, then use "Re-run failed
jobs", never a re-run of the whole workflow. Split a long browser or e2e suite into parallel
shares, retry a failed test once and flag it as flaky, and let a docs-only PR skip it; pushes to
the default branch and deploys always run everything. With the harness, its `project-ci.yml`
inputs `e2e_cmd`, `e2e_shards` and `e2e_skip_paths` do this (`.kit/harness/docs/ci-and-merge.md`).

## 9. The ruleset's "require branches to be up to date" costs CI

With "require branches to be up to date before merging" on, every merge makes every other open PR
out of date, and each must update and run CI again. A merge queue (the workflow then also runs on
`merge_group`) or turning the setting off is cheaper. Which one to use is the owner's choice, on a
card; agents do not change the ruleset.

## 10. Model tiers

Leads and the orchestrator may run on the strongest model tier. Builders, reviewers and testers
run on a mid tier by default. Escalate ONE agent to the top tier only for hard design work,
security-critical work, or after two failures on the same task, and say which reason applies.
Each vendor's agents follow that vendor's own model settings.
