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


def test_merge_opt_in_is_only_a_comment_in_agents_yml():
    s = (ROOT / "skeleton" / "agents.yml.jinja").read_text(encoding="utf-8")
    assert "  # agents_merge_on_green: false" in s
    assert "\n  agents_merge_on_green" not in s
