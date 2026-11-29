# agent-project-template

A thin Copier skeleton plus shared standards (rules, skills, small tools) for agent-run projects.
A new project is stamped once. Everything shared is read from a pinned git submodule, so later
additions reach every project through one version bump, not by re-stamping.

Part of a three-repo set: [agent-harness](https://github.com/warpz0ne/agent-harness),
[agent-project-template](https://github.com/warpz0ne/agent-project-template),
[personal-memory-kit](https://github.com/warpz0ne/personal-memory-kit).

## Start a project

```bash
copier copy --trust --vcs-ref v1.0.0 gh:warpz0ne/agent-project-template my-project
```

`--trust` lets Copier run the setup tasks in `copier.yml` (git init, then add and pin the two
submodules). Questions: `project_name`, `owner_contact` (what the main agent is called,
default Hub), `harness_ref` (default v0.4.0), `template_ref` (default v1.0.0).

## What lands in the project

- Thin root files: `AGENTS.md`, `CLAUDE.md`, `.gemini/settings.json`, `docs/STATUS.md`.
  They point at the kit and hold only project-specific text.
- Two submodules, pinned by tag: `.kit/harness` (agent-harness) and `.kit/template` (this repo).
- `.github/workflows/ci.yml`: a short caller of the reusable `project-ci.yml` in agent-harness.
  Set its `test_cmd` input to your own test command.
- `.github/dependabot.yml`: weekly, one grouped pull request for submodule and workflow-tag bumps.

Agents read `.kit/harness/AGENTS.base.md`, then `.kit/template/standards/INDEX.md` and every file
it lists. If a submodule is missing they stop and run `git submodule update --init`.

## How updates reach projects

Add a rule: put a file in `standards/rules/` and one line in `standards/INDEX.md`, then tag a
release. Each project gets one grouped Dependabot pull request that moves the `.kit/` pins. Review
it and merge. No project file changes.

Use `copier update` only when a root file of the skeleton changes (see the CHANGELOG). It is safe
to run again: a submodule path that already exists is left alone.

## Layout

| Path | What it is | Reaches projects by |
| --- | --- | --- |
| `skeleton/` | Root files stamped once | `copier copy`, rare `copier update` |
| `standards/INDEX.md` | Ordered reading list | submodule bump |
| `standards/rules/` | Standing rules | submodule bump |
| `standards/skills/` | Skills (kickoff interview, card rules) | submodule bump |
| `tools/` | browser, deploy gate, model-guard; run as `python3 .kit/template/tools/...` | submodule bump |
| `tests/` | This repo's tests | not shipped |
| `scripts/`, `.gitleaks.toml` | Scrub and secret checks for this repo | not shipped |

Tools use the current folder, so run them from the project root.

## Tests

```bash
pip install pytest jinja2 copier==9.19.1
python -m pytest -q -p no:cacheprovider
```

The render test is skipped when `copier` is not installed; CI always runs it.
