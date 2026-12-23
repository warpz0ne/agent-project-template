# Changelog

## Unreleased

## v1.3.0

- The review settings that belong to one owner are now questions, and nothing in this repository names anyone's secret
  or vault. `review_secret_name` is the repository secret with the 1Password token (default
  `OP_REVIEW_SERVICE_ACCOUNT_TOKEN`). `review_op_xai_ref` is the optional stand-in key (default empty, which leaves the
  stand-in off). The OpenAI and Gemini references now default to `example-vault` placeholders. **A project that
  already has the review workflows must answer both new questions when it runs `copier update`**, with the secret name and
  the stand-in reference its workflow uses today; otherwise its reviews look for a secret that isn't there and fail closed.
- New projects start from the newest template. The documented `copier copy` command and the `template_ref` default
  stayed at v1.1.0 when v1.1.2 and v1.2.0 were released, so a project made with the documented command got no Spec Kit
  scaffold and no eval gate, and a project made from v1.2.0 pinned `.kit/template` to a version without
  `specs-and-evals.md`, the rule its own `AGENTS.md` points to. Both now name v1.3.0, and a new test keeps the command,
  the pin and the newest changelog entry on the same version. An existing project moves with
  `copier update --trust --vcs-ref v1.3.0 --data template_ref=v1.3.0`, because Copier keeps the earlier answer.
- New projects pin agent-harness **v0.7.0**: the `harness_ref` default moves from v0.6.1 to v0.7.0, and the
  default `review_action_ref` moves from `261e21e2a88899722d5632aa01fe4c7d106217d4` (v0.6.1) to the v0.7.0
  release commit `ca1e16b15602d0cdd7b36ae6c7e2067b9662c963`. v0.7.0 adds configurable reviewer/tester routing
  (an optional `review-routing.json` at the repository root) with an ordered per-run fallback; without a routing
  file the review behaves as in v0.6.1, and new projects do not get one. `contracts.json` is unchanged
  (harness_rules 1.1). Existing projects bump their pins when they choose to. Release notes:
  https://github.com/warpz0ne/agent-harness/releases/tag/v0.7.0
- The skeleton `independent-review.yml` wires the agent-harness v0.6.1 credit fallback lane (xAI): the action's
  `with:` block sets `op-xai-ref` from the answer to `review_op_xai_ref` (a CI-only xAI key, never a personal
  one). `xai-model` stays unset, so the action default applies
  (grok-4.7). With the lane on, review data can go to xAI as a new external model: when the reviewer or tester
  vendor runs out of credit or quota, that role moves to xAI only if xAI is neither the builder's company nor
  the other role's vendor, so cross-vendor separation still holds. Rate limits, missing keys and other errors
  still block. The key is read with the same repository secret as the other two. This changes the skeleton only:
  a project generated from the template (or updated with `copier update`) gets the lane, and it takes effect in that
  project once its workflow is on its main branch. This repository has no review workflow of its own.
- New projects pin agent-harness **v0.6.1**: the `harness_ref` default moves from v0.6.0 to v0.6.1, and the
  default `review_action_ref` moves from `3c51a6d22619548531bf42dc755c5e2ca4a02052` (v0.6.0) to the v0.6.1
  release commit `261e21e2a88899722d5632aa01fe4c7d106217d4`. v0.6.1 adds the independent-review credit
  fallback lane (xAI), which stays off unless a caller sets the optional `op-xai-ref` input; new projects do
  not set it. `contracts.json` is unchanged (harness_rules 1.1). Existing projects bump their pins when they
  choose to. Release notes: https://github.com/warpz0ne/agent-harness/releases/tag/v0.6.1
- Default `review_action_ref` (the independent-review action pin) moves from agent-harness
  `dc0b78a98920ee2162583be40cfe4ef263be3ab2` (main, 2026-12-02, #14) to the v0.6.0 release commit
  `3c51a6d22619548531bf42dc755c5e2ca4a02052` (#19). The action itself is the same as at v0.5.4 (`8bfa458`, #18): the reviewer also checks scoped
  repositories for an undocumented architecture change, minor findings no longer block, and an owner override
  works on bot-opened pull requests. New projects get that pin; existing projects bump their workflow when they
  choose to.

## v1.2.0

- New projects pin agent-harness **v0.6.0** (`harness_ref` default) and start with
  `harness.agents_merge_on_green: true` and `harness.contract_minor_seen: 1` in `agents.yml` (owner default,
  2026-12-08). A project that picks an older `harness_ref` or a commit sha keeps the key as a comment, because
  older readers reject it. Rulesets keep "require branches to be up to date" (owner, 2026-12-08).
- App and CI-cost practices from a consuming project (2026-12-08), for new and existing projects (they
  reach a project through the kit pin, with no project file change):
  - New rule `standards/rules/apps-and-screens.md` (listed in `standards/INDEX.md`): provider-styled sign-in
    buttons in the theme's light or dark variant, native capabilities behind an app-config switch with a
    config plugin that strips the entitlement when off, room beyond the safe-area inset on list and form
    screens, one control per action, top-anchored screens on large windows, and local screenshots at phone,
    smallest and desktop sizes in every theme before a UI push.
  - `cost-and-models.md`: new rule 8 (push once, reproduce only the failed check and "Re-run failed jobs",
    shard expensive suites, docs-only PRs skip them) and rule 9 ("require branches to be up to date" re-runs
    CI on every open PR after each merge; a merge queue or turning it off is cheaper; the owner chooses).
    Model tiers is now rule 10.
  - `agents.yml` in new projects carries the harness's new owner opt-in `harness.agents_merge_on_green` as a
    comment (it needs agent-harness v0.6.0 or later, whose reader accepts the key).

- New projects start with GitHub Spec Kit and an eval gate. Two new choices in `copier.yml`:
  `use_spec_kit` (default yes) stamps `.specify/memory/constitution.md` and `specs/README.md`, and
  `require_evals` (default no) stamps `evals/REQUIRED.txt`. Every project gets `evals/README.md` (the
  evals contract) and `scripts/eval-gate.sh`, which `ci.yml` runs inside the one required gate: as
  `test_cmd` for the harness caller, and as an extra step in the local `ci-ok` job. The gate runs
  `evals/run.sh` when it exists, fails when the suite fails, and fails on a missing suite only when
  `evals/REQUIRED.txt` exists; otherwise it warns and passes. `agents.yml` is unchanged, because the
  harness checker rejects unknown keys.
- New rule `standards/rules/specs-and-evals.md` (listed in `standards/INDEX.md`): features start from an
  owner-approved spec, the Spec Kit workflow is `specify`, `plan`, `tasks`, `implement`, a spec names the
  evals that define "done", and the first spec-built feature turns the gate on. `quality-and-review.md`
  gains rule 10 (evals gate CI). `AGENTS.md` in new projects gets a short "Specs and evals" section.
- Adoption: only projects stamped from this version onward get this. Existing projects are not
  retrofitted and nothing changes for them until they choose to run `copier update`.
- Tests: `tests/test_spec_kit_and_evals.py` runs the real gate script in every state and renders all eight
  combinations of `use_spec_kit`, `require_evals` and `use_our_harness`. `deploy_gate_allowlist.txt` lists
  the reviewed sentences of the new text.

- Default `review_action_ref` (the independent-review action pin) moves from agent-harness v0.5.0
  (`735663805325022bfcc6e21e5edf2a67b86adc74`) to `dc0b78a98920ee2162583be40cfe4ef263be3ab2` (main, 2026-12-02, agent-harness #14):
  `review-override` works on bot-opened PRs from a trusted person's unedited comment, and default
  review models are `gpt-6.2-sol` / `gemini-4-carbon`. `harness_ref` stays at v0.5.0.

- New choice `use_independent_review` (default follows `use_our_harness`): a new project starts with the
  harness cross-vendor review (`.github/workflows/independent-review.yml`, OpenAI reviewer and Gemini tester on
  `pull_request_target`, fail closed, pinned to the full commit sha asked as `review_action_ref`, default now `dc0b78a` (agent-harness #14); the builder's company must be known, from one `builder:<vendor>` label or a known branch prefix, and is refused for either role) and a daily `ci-review-credential-check.yml` that
  confirms the review credential can read both keys without printing them, warns 14 days before the date in the
  repository variable `CI_REVIEW_TOKEN_EXPIRES` (unset or `never` means a token that does not expire, a clean pass), and opens or updates one issue on failure. Both read one
  repository secret (set it as an Actions and a Dependabot secret) and the 1Password references
  asked as `review_op_openai_ref` and `review_op_gemini_ref`. Make `independent-review` a required check next to
  the CI gate once the secret is set.

## v1.1.1

- `tools/deploy`: the guard accepts the kit's own submodules (only `.kit/<name>`, only from agent-harness,
  personal-memory-kit and agent-project-template, only at exactly the pinned commit); every other submodule
  is still refused.

## v1.1.0

- Three optional choices in `copier.yml`: `use_our_harness` (default yes), `use_our_memory_kit`
  (default no, always asked) and `harness_memory_rules` (default follows the memory kit; asks for
  `memory_store` as owner/name). New refs: `harness_ref` default v0.5.0, `memory_kit_ref` default v1.1.1,
  `template_ref` default v1.1.0. Hidden `harness_url`, `memory_kit_url` and `template_url` let tests use fixtures.
- Tasks add each chosen submodule with `git submodule add -b stable` and check out the pinned tag, so
  `.gitmodules` records `branch = stable`. Turning a choice off with `copier update` runs
  `git submodule deinit -f` and `git rm -f` for that submodule. The tasks stay safe to run again.
- New `agents.yml` in each project records the choices for the kit tools.
- `AGENTS.md`, `CLAUDE.md` and `.gemini/settings.json` are templated and list only the parts the
  project uses. Memory lines appear only when the harness memory rules are on.
- `ci.yml` is the harness caller (job `ci`) when the harness is used. Otherwise it is a local job
  `ci-ok` with gitleaks secret scanning and an optional test command, so every project has one required gate.
- Tests: `tests/test_combinations.py` renders all eight combinations from local fixtures and tests
  a flip with `copier update`. `tests/test_kit_layout.py` follows the new questions.
- The required status is stated exactly per combination: `ci / ci-ok` when the harness is on, `ci-ok`
  when it is off. The README and a comment at the top of the rendered `ci.yml` say so, and the tests assert it.
- The tests run the real checkers. The harness and the memory kit are `file://` clones of the real
  repos at their current HEAD (the stub `kit_check.py` and `store_contract.py` are gone). With the harness
  on, the real `kit_check.py` runs in every case. With the harness off, the render's own `ci-ok` gate is
  checked and nothing may name the harness. When you bring your own store, the real `store_contract.py`
  accepts a valid `memory-store.yml` and rejects a wrong contract major, a write mode other than
  `pull_request`, a missing required check, a bad merge policy and a missing gate path. A clone that fails
  fails the tests. `tests/test_combinations.py` also rejects any `REPLACE_` placeholder in rendered files.
- The standards stay vendor-neutral when the harness is off. The cross-vendor review rule moved out of
  `quality-and-review.md`, `working-rules.md`, `cost-and-models.md`, `delivery.md`,
  `rendered-output-and-design.md`, the setup skill and `INDEX.md`. They now say to follow the harness's review
  rule (`.kit/harness/AGENTS.base.md`) when the harness is on and impose no vendor requirement otherwise.
  A test fails if any standards file imposes cross-vendor review again.
- Contract change: none. This release does not change any `contracts.json`.
- Migration from v1.0.0: see the README. Run `copier update`, commit `agents.yml`, and re-add the
  submodules with `-b stable`.

## v1.0.0

- Split from personal-agent-harness v0.3.5, with its public history.
- New layout: `skeleton/` (stamped once, thin), `standards/` (rules, skills, `INDEX.md`) and
  `tools/` (browser, deploy, model-guard), read by projects from the pinned submodule `.kit/template`.
- `copier.yml`: new questions `project_name`, `harness_ref`, `template_ref`; tasks add and pin the
  `.kit/harness` and `.kit/template` submodules (run with `--trust`).
- Skeleton `AGENTS.md`, `CLAUDE.md` and `.gemini/settings.json` load the rules from `.kit/`.
- Skeleton adds a thin `ci.yml` caller of agent-harness's reusable workflow and a grouped
  `dependabot.yml`. The per-project `model-guard.yml` is gone; the reusable workflow runs that check.
- model-guard never scans `.kit/`.
- Repo CI: required jobs `scrub` and `tests`.
