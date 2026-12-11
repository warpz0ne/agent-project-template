# AGENTS.md (this repo)

This repo is the template kit: `skeleton/` is stamped once; `standards/` and `tools/` are read by projects from a pinned submodule.
- Never edit a project's copy of the kit. Change it here and release a tag.
- Keep `skeleton/` thin: no rule text that must stay in sync with `standards/rules/`.
- Adding a rule = a file in `standards/rules/` plus a line in `standards/INDEX.md`. The tests also expect its
  name in the "Files:" list of `standards/rules/README.md` and an entry in `SAFEGUARDS` in `tests/test_rules_generic.py`.
- No personal data, secrets or private repo names. Stdlib Python only. Pin actions by full SHA.
- Run `python -m pytest -q -p no:cacheprovider` before every PR. Only the owner merges and tags.
