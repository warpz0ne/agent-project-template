# agent-project-template

A thin Copier skeleton plus shared standards (rules, skills, small tools) for agent-run projects.
A new project is stamped once. Everything shared is read from a pinned git submodule, so later
additions reach every project through one version bump, not by re-stamping.

Part of a three-repo set: [agent-harness](https://github.com/warpz0ne/agent-harness),
[agent-project-template](https://github.com/warpz0ne/agent-project-template),
[personal-memory-kit](https://github.com/warpz0ne/personal-memory-kit).

## Start a project

You need git and Copier 9.0.0 or later (`copier.yml` sets `_min_copier_version: "9.0.0"`), plus
network access to GitHub, because the setup tasks clone the submodules from there.

```bash
copier copy --trust --vcs-ref v1.3.0 gh:warpz0ne/agent-project-template my-project
```

`--trust` lets Copier run the setup tasks in `copier.yml` (git init, then add and pin the
submodules you chose).

## The choices

Copier asks `project_name` and `owner_contact` (what the main agent is called, default Hub). It
then asks five independent choices. Each one can be answered on its own, and the first three are
described first.

1. `use_our_harness` (default yes) pins agent-harness at `.kit/harness` and asks for `harness_ref`
   (default v0.7.0). The project then gets the harness rules, the review lanes and the shared CI gate.
   With the harness on, Copier also asks `use_independent_review` (default yes) and, when that is
   yes, `review_action_ref` (a full agent-harness commit sha), `review_op_openai_ref` and
   `review_op_gemini_ref` (1Password secret references; the defaults are placeholders, so give your own),
   `review_op_xai_ref` (an optional stand-in key, empty by default) and `review_secret_name` (the
   repository secret with the 1Password token, default `OP_REVIEW_SERVICE_ACCOUNT_TOKEN`). See "What lands in the project" below.
2. `use_our_memory_kit` (default no) pins personal-memory-kit at `.kit/memory` and asks for
   `memory_kit_ref` (default v1.1.1). The project then gets the kit's tools for a memory store.
   This question is always asked, even when the harness is not used.
3. `harness_memory_rules` (default follows `use_our_memory_kit`) turns on the harness memory rules:
   write each lasting fact through to a memory store, and flush at handoff. It is asked only when the
   harness is used, and it then asks for `memory_store` in the form owner/name. A store you bring
   yourself (without the memory kit) must pass the memory-store contract test in its own repo.

Two more choices cover how features are specified and checked. Neither depends on the harness or the
memory kit.

4. `use_spec_kit` (default yes) scaffolds GitHub Spec Kit: a short `.specify/memory/constitution.md` for
   the project principles and a `specs/` folder (with a README) where each feature gets its own
   folder. `AGENTS.md` and the `specs-and-evals.md` rule describe the order of work, which is
   `specify`, `plan`, `tasks`, `implement`, with the owner approving the spec first.
5. `require_evals` (default no) decides whether CI fails when the project has no `evals/run.sh`. A new
   project has nothing to evaluate yet, so the gate starts out as a warning. The pull request that
   ships the first feature built from a spec turns it on with
   `copier update --data require_evals=true`, which adds `evals/REQUIRED.txt`.

This template (`.kit/template`, `template_ref` default v1.3.0) is always pinned. It holds the
standards and tools that every project reads. The standards stay vendor-neutral: the rule about
which vendor may review and test belongs to the harness (`.kit/harness/AGENTS.base.md`), so the
standards only say to follow the harness's review rule when the harness is on, and they impose no
vendor requirement when it is off.

## What lands in the project

- Thin root files: `AGENTS.md`, `CLAUDE.md`, `.gemini/settings.json`, `docs/STATUS.md`. They point at
  the kit and hold only project-specific text. They list only the rule files of the parts you chose,
  and never mention a part you did not choose.
- `agents.yml`: records the choices (harness, memory rules, memory kit, memory store, contract
  majors) in a small YAML subset that the kit tools read. Agents read it first.
- The submodules you chose, each added with `git submodule add -b stable`, so `.gitmodules` records
  `branch = stable`, and each checked out at the release tag you named.
- `.github/workflows/ci.yml`: with the harness, a short caller of the reusable `project-ci.yml` in
  agent-harness (job `ci`). Without the harness, a local job `ci-ok` that runs secret scanning
  (gitleaks) and an optional test command, so every project has one required gate. Set `test_cmd`
  (or `TEST_CMD`) to your own test command.
- The one required status check, which the branch ruleset must name exactly. When the harness is
  on, the required status is exactly `ci / ci-ok`: the caller job is `ci`, the reusable workflow's
  job is `ci-ok`, and GitHub joins them. When the harness is off, the required status is exactly
  `ci-ok`. A rule written for one form never matches the other. The rendered `ci.yml` states the
  one that applies, in a comment at the top.
- With independent review on (the default with the harness), a second required status check,
  exactly `independent-review`, next to the CI gate: `.github/workflows/independent-review.yml` runs the
  harness review action (OpenAI reviewer, Gemini tester) on `pull_request_target`, pinned to a full
  agent-harness sha, and `.github/workflows/ci-review-credential-check.yml` checks its credential every
  day. Set the secret named in `review_secret_name` as both an Actions and a Dependabot secret
  first, then add `independent-review` to the ruleset. Opted out (`use_independent_review=false`), the
  CI gate stays the one required check.
- `scripts/eval-gate.sh` and `evals/README.md`: the evals contract. The script runs `evals/run.sh`
  whenever it exists and fails the build when the suite fails. It is part of the one required gate
  (the harness caller passes it as `test_cmd`, the local gate has its own step), so it adds no
  second required check. Without `evals/run.sh` it warns and passes, unless `evals/REQUIRED.txt`
  exists, and then it fails. Put your own test command in front of it, joined with `&&`, when the
  harness caller is used.
- With `use_spec_kit`, `.specify/memory/constitution.md` and `specs/README.md`. Run `specify init --here`
  once to add Spec Kit's own commands and templates for your agent, and keep the constitution.
- `.github/dependabot.yml`: weekly, one grouped pull request for submodule and workflow-tag bumps.

## Stable branch pins

Each of the three repos has a `stable` branch that moves only to release tags. Because the
submodules are added with `-b stable`, Dependabot's `gitsubmodule` updater opens a bump pull request
only when a release lands, and not for every commit on `main`.

## Change a choice later

Edit nothing by hand. Run `copier update` with the new answer, for example:

```bash
copier update --trust --data use_our_harness=false --data use_our_memory_kit=false
```

Copier re-renders the root files, and the tasks add the submodule for a choice you turned on, or
run `git submodule deinit -f` and `git rm -f` for a choice you turned off. The update needs a clean
git tree, so commit first. Turning a choice on works the same way, and `agents.yml` follows the answers.

## How updates reach projects

Add a rule: put a file in `standards/rules/` and one line in `standards/INDEX.md`, then tag a
release. Each project gets one grouped Dependabot pull request that moves the `.kit/` pins. Review
it and merge. No project file changes.

Use `copier update` only when a root file of the skeleton changes (see the CHANGELOG). It is safe
to run again: a submodule path that already exists is left alone.

## Migrating a v1.0.0 project

A v1.0.0 project has no `agents.yml`, and its submodules were added without `-b stable`. Both still
work, because a missing `agents.yml` means the old behaviour. To move to v1.3.0, run
`copier update --trust --vcs-ref v1.3.0`, answer the choices, and commit the new `agents.yml`.
Then re-add each submodule so it follows the stable branch: remove it with
`git submodule deinit -f .kit/harness && git rm -f .kit/harness`, then add it again with
`git submodule add -b stable https://github.com/warpz0ne/agent-harness .kit/harness` and check out
the release tag. Do the same for `.kit/template`. Alternatively, run
`git config -f .gitmodules submodule.<path>.branch stable` for each submodule and commit
`.gitmodules`.

## Layout

| Path | What it is | Reaches projects by |
| --- | --- | --- |
| `copier.yml` | The Copier questions, defaults and setup tasks | `copier copy`, `copier update` |
| `skeleton/` | Root files stamped once (including the Spec Kit scaffold and the eval gate) | `copier copy`, rare `copier update` |
| `standards/INDEX.md` | Ordered reading list | submodule bump |
| `standards/rules/` | Standing rules | submodule bump |
| `standards/skills/` | Skills (kickoff interview, card rules) | submodule bump |
| `tools/` | browser (Node), deploy gate (bash and Python), model-guard (Python); run from `.kit/template/tools/...`, see each folder's README | submodule bump |
| `tests/` | This repo's tests | not shipped |
| `scripts/`, `.gitleaks.toml` | Scrub and secret checks for this repo | not shipped |

Tools use the current folder, so run them from the project root.

## Tests

```bash
pip install pytest jinja2 copier==9.19.1
python -m pytest -q -p no:cacheprovider
python3 scripts/scrub_check.py
```

`scripts/scrub_check.py` scans every tracked file for hidden Unicode characters, email addresses
outside example domains and phone-number shapes. It prints `scrub_check: clean` and exits 0 when
nothing is found.

The render tests are skipped when `copier` is not installed; CI always runs them. They render all
eight combinations of the three choices with the setup tasks, plus a test that turns choices off
with `copier update`. The harness and the memory kit in those fixtures are real: each is a
`file://` clone of the real repo at its current HEAD, taken from `HARNESS_SRC` or `MEMORY_KIT_SRC`
if set, else from a sibling folder, else from GitHub. A clone that fails fails the tests.

In every combination the tests check what applies. With the harness on, the real
`scripts/kit_check.py` runs against the render. With the harness off, the render's own `ci-ok` gate
is checked and nothing in the render may name the harness. When you bring your own store, the real
`framework/tools/store_contract.py` runs against a fixture store with a valid `memory-store.yml`,
and against stores with a wrong contract major, a write mode other than `pull_request`, a missing
required check, a bad merge policy and a missing gate path, which it must reject. No rendered
file may contain a `REPLACE_` placeholder.
