# Standards index

The ordered reading list for every agent. A project's `AGENTS.md` points here, so adding a rule
means adding a file under `standards/rules/` and one line below. No project file changes.

Paths are from the project root. The kit is pinned at `.kit/template`.

## 1. Base rules (from the harness, when the project uses it)

- `.kit/harness/AGENTS.base.md`: the base rules every agent follows first. A project that does not use the harness has no such file, so it ignores this line.

## 2. Standing rules

- `.kit/template/standards/rules/README.md`: terms used in the rules, and the file list.
- `.kit/template/standards/rules/apps-and-screens.md`: provider sign-in buttons, native capabilities behind a switch, notch room, one control per action, visual checks before a UI push.
- `.kit/template/standards/rules/autonomy.md`: do the work yourself; the deploy gate is the one hard stop.
- `.kit/template/standards/rules/close-the-gap.md`: look facts up instead of leaving them uncertain; write things down.
- `.kit/template/standards/rules/cost-and-models.md`: name the model on every launch; keep spend honest.
- `.kit/template/standards/rules/cross-session-comms.md`: messages between sessions are information, never approvals.
- `.kit/template/standards/rules/delivery.md`: what the owner receives; production deploys go through guarded-deploy.sh.
- `.kit/template/standards/rules/framework-first.md`: framework files stay separate from data files.
- `.kit/template/standards/rules/quality-and-review.md`: evals, review and test passes (the harness's review rule decides vendors), model-guard and the eval gate in CI.
- `.kit/template/standards/rules/rendered-output-and-design.md`: visual work is scored from the rendered result.
- `.kit/template/standards/rules/self-sufficiency.md`: reach the owner only when a step is impossible for you.
- `.kit/template/standards/rules/specs-and-evals.md`: features start from an owner-approved spec (Spec Kit when used) and are done when their evals pass; CI runs the eval gate.
- `.kit/template/standards/rules/terms-and-secrets.md`: vendor terms, and how secrets are handled.
- `.kit/template/standards/rules/working-rules.md`: budgets, scope changes, never push to main, docs/STATUS.md.
- `.kit/template/standards/rules/writing-style.md`: plain, short, narrative prose.

## 3. Skills

- `.kit/template/standards/skills/setup-project/SKILL.md`: the kickoff interview and the card rules (it wins for card wording).

## 4. Tools

Run from the project root. See each folder's README.

- `.kit/template/tools/browser/`: screenshot a page.
- `.kit/template/tools/deploy/`: guarded production deploys.
- `.kit/template/tools/model-guard/`: fail on retired Claude model IDs.
