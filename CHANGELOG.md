# Changelog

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
