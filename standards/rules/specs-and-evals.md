# Rules: specs and evals

How a feature goes from request to done. The owner approves the spec and the evals; agents build
against them. Questions for the owner go through the orchestrator.

## 1. A feature starts from an approved spec

No feature code is written before the owner has approved its spec. When the project uses Spec Kit
(the repository has `.specify/`), the spec is the feature's `spec.md` under `specs/`. A
project without Spec Kit keeps the spec wherever it already keeps its decisions, but the order of
work is the same.

## 2. The Spec Kit workflow

Run the constitution step once per project, then for each feature run `specify`, `plan`, `tasks`
and `implement` in that order. The commands are written `/speckit.specify` or `/speckit-specify`,
depending on the agent. Run `clarify` when the spec has open questions and `analyze` before
`implement`. The project principles are `.specify/memory/constitution.md`, feature files go in
`specs/`, and `.specify/` holds Spec Kit's own templates and scripts, which the Spec Kit commands
may refresh, so the constitution is the one file in it you edit by hand.

## 3. The spec carries its evals

A spec's success criteria name the eval cases that decide "done", and the owner approves them
together with the spec. Take a cheap baseline score first (quality-and-review.md rule 1) so the
pass bar is informed. The analyze step also checks that every spec, plan and task list agree and
that each AI eval scores the code path the product ships (quality-and-review.md rule 2).

## 4. The evals contract

A project keeps its eval suite behind `evals/run.sh`, which exits non-zero when any case misses
its bar. CI runs `scripts/eval-gate.sh` on every pull request. The script runs `evals/run.sh` when
it exists and fails the build if the suite fails. When it does not exist, the script fails only
if the file `evals/REQUIRED.txt` exists, and otherwise warns and passes.

## 5. Turn the gate on with the first spec-built feature

A new project starts without `evals/REQUIRED.txt`, because there is nothing to evaluate
yet. The pull request that ships the first feature built from a spec adds `evals/run.sh` and
the file `evals/REQUIRED.txt` (`copier update --data require_evals=true` creates it). From then on, a pull
request that removes or skips the eval suite is rejected in review, and CI fails on a missing one.

## 6. Spec changes during a build are scope changes

If the work shows the spec is wrong, stop and send the owner a card (working-rules.md rule 2, on scope
changes). Do not edit an approved spec or its evals to make the build pass.

## 7. Fixtures are synthetic

Eval cases and spec examples use synthetic data and no secrets, like every other fixture.
