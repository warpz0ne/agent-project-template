"""The apps-and-screens rule and the CI-cost rules in cost-and-models.md (stdlib + pytest)."""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent


def flat(rel):
    return " ".join((ROOT / rel).read_text(encoding="utf-8").split())


def test_apps_and_screens_rule():
    s = flat("standards/rules/apps-and-screens.md")
    for x in ("AppleAuthenticationButton", "Sign in with Google", "light or dark variant", "Never restyle them",
              "strips the entitlement", "beyond the safe-area inset", "Full-bleed screens", "No duplicate buttons",
              "anchor the header at the top", "the light theme included", "smallest supported size"):
        assert x in s, x
    assert "`.kit/template/standards/rules/apps-and-screens.md`" in flat("standards/INDEX.md")


def test_ci_cost_and_ruleset_rules():
    s = flat("standards/rules/cost-and-models.md")
    for x in ("Every push starts a CI run", "\"Re-run failed jobs\"", "never a re-run of the whole workflow",
              "require branches to be up to date before merging", "merge queue", "turning the setting off",
              "the owner's choice", "## 10. Model tiers"):
        assert x in s, x


def test_merge_on_green_is_on_by_default_from_harness_v0_6_0():
    # The owner chose: new projects opt in. An older harness_ref (or a sha) keeps it a comment,
    # because older readers reject the unknown key.
    s = (ROOT / "skeleton" / "agents.yml.jinja").read_text(encoding="utf-8")
    assert "\n  agents_merge_on_green: true\n" in s
    assert "  # agents_merge_on_green: true" in s
    assert "^v0[.][0-5][.]" in s
