"""Layout checks for the split kit.

skeleton/ is stamped once into a project. standards/ and tools/ are read from the pinned
submodule at .kit/template. So the skeleton must stay thin: it points at the kit and never
copies rule text that has to stay in sync.
"""
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SKELETON = ROOT / "skeleton"
STANDARDS = ROOT / "standards"
RULES = STANDARDS / "rules"
INDEX = STANDARDS / "INDEX.md"
KIT_PREFIX = ".kit/template/standards/"


def skeleton_files():
    return [p for p in sorted(SKELETON.rglob("*")) if p.is_file()]


def lines_of(path):
    return [l.strip() for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


# --- the index ----------------------------------------------------------------------------------

def test_index_lists_every_rule_file():
    text = INDEX.read_text(encoding="utf-8")
    missing = [p.name for p in sorted(RULES.glob("*.md")) if f"`{KIT_PREFIX}rules/{p.name}`" not in text]
    assert not missing, f"standards/INDEX.md has no line for: {missing}"


def test_index_lists_no_missing_file():
    text = INDEX.read_text(encoding="utf-8")
    for path in re.findall(r"`(\.kit/template/[^`]+)`", text):
        assert (ROOT / path.removeprefix(".kit/template/")).exists(), path


def test_index_lists_the_skill_and_reads_the_harness_first():
    text = INDEX.read_text(encoding="utf-8")
    assert f"`{KIT_PREFIX}skills/setup-project/SKILL.md`" in text
    first = text.index("`.kit/harness/AGENTS.base.md`")
    assert first < text.index(f"`{KIT_PREFIX}rules/")


# --- the skeleton stays thin ----------------------------------------------------------------------

def test_skeleton_agents_reaches_rules_only_through_the_kit():
    text = (SKELETON / "AGENTS.md.jinja").read_text(encoding="utf-8")
    bare = [m.group(0) for m in re.finditer(r"[\w./-]*\b(?:rules|skills)/", text)
            if not m.group(0).startswith(KIT_PREFIX)]
    assert not bare, f"paths that skip .kit/template/standards/: {bare}"
    assert "`.kit/harness/AGENTS.base.md`" in text
    assert "`.kit/template/standards/INDEX.md`" in text
    assert "git submodule update --init" in text


def test_skeleton_imports_the_kit_for_each_agent():
    claude = (SKELETON / "CLAUDE.md").read_text(encoding="utf-8").split()
    assert claude == ["@AGENTS.md", "@.kit/harness/AGENTS.base.md", "@.kit/template/standards/INDEX.md"]
    gemini = (SKELETON / ".gemini" / "settings.json").read_text(encoding="utf-8")
    assert '["AGENTS.md", ".kit/harness/AGENTS.base.md", ".kit/template/standards/INDEX.md"]' in gemini


def test_skeleton_holds_no_copy_of_rule_text():
    """No skeleton file shares more than 3 consecutive non-blank lines with a file in standards/rules."""
    window = 4
    rule_windows = {}
    for rule in sorted(RULES.glob("*.md")):
        ls = lines_of(rule)
        for i in range(len(ls) - window + 1):
            rule_windows.setdefault(tuple(ls[i:i + window]), rule.name)
    shared = []
    for f in skeleton_files():
        ls = lines_of(f)
        for i in range(len(ls) - window + 1):
            hit = rule_windows.get(tuple(ls[i:i + window]))
            if hit:
                shared.append(f"{f.relative_to(ROOT)}:{ls[i][:40]!r} also in {hit}")
    assert not shared, "\n".join(shared)


def test_ci_stub_is_a_thin_caller():
    text = (SKELETON / ".github" / "workflows" / "ci.yml.jinja").read_text(encoding="utf-8")
    assert "uses: warpz0ne/agent-harness/.github/workflows/project-ci.yml@{{ harness_ref }}" in text
    assert "test_cmd:" in text
    assert "run:" not in text and "steps:" not in text
    assert not (SKELETON / ".github" / "workflows" / "model-guard.yml").exists()


def test_dependabot_groups_both_ecosystems():
    text = (SKELETON / ".github" / "dependabot.yml").read_text(encoding="utf-8")
    for eco in ("gitsubmodule", "github-actions"):
        assert f"package-ecosystem: {eco}" in text
    assert text.count("interval: weekly") == 2
    assert text.count('prefix: "kit:"') == 2
    assert text.count("      kit:") == 2


def test_copier_questions_and_tasks():
    text = (ROOT / "copier.yml").read_text(encoding="utf-8")
    assert "_subdirectory: skeleton" in text
    assert '_min_copier_version: "9.0.0"' in text
    for q in ("project_name:", "owner_contact:", "harness_ref:", "template_ref:"):
        assert q in text, q
    assert "default: v0.4.0" in text and "default: v1.0.0" in text
    assert "git init -b main" in text
    assert ".kit/harness" in text and ".kit/template" in text
    assert "https://github.com/warpz0ne/agent-harness" in text
    assert "https://github.com/warpz0ne/agent-project-template" in text
    # idempotent for `copier update`: each submodule add is skipped when the path exists
    assert text.count("[ -e .kit/") == 2


# --- a real render (needs copier; CI installs it) -------------------------------------------------

@pytest.mark.skipif(shutil.which("copier") is None,
                    reason="copier is not installed locally; CI installs copier==9.19.1 and runs this test")
def test_copier_render_with_tasks_skipped(tmp_path):
    src = tmp_path / "tpl"
    shutil.copytree(ROOT, src, ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc"))
    out = tmp_path / "proj"
    r = subprocess.run(
        ["copier", "copy", "--defaults", "--skip-tasks", "--data", "project_name=Demo",
         "--data", "owner_contact=Ops Bot", str(src), str(out)],
        capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stdout + r.stderr
    for name in ("AGENTS.md", "CLAUDE.md", ".gemini/settings.json", ".github/workflows/ci.yml",
                 ".github/dependabot.yml", "docs/STATUS.md", ".copier-answers.yml"):
        assert (out / name).is_file(), name
    assert not (out / ".github" / "workflows" / "model-guard.yml").exists()
    assert not (out / ".kit").exists()  # tasks skipped: the submodules are not added here
    ci = (out / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    assert "agent-harness/.github/workflows/project-ci.yml@v0.4.0" in ci
    agents = (out / "AGENTS.md").read_text(encoding="utf-8")
    assert "Ops Bot" in agents and "Demo" in agents
    for f in out.rglob("*"):
        if f.is_file() and ".git" not in f.parts:
            t = f.read_text(encoding="utf-8")
            assert "{{" not in t and "{%" not in t, f
    answers = (out / ".copier-answers.yml").read_text(encoding="utf-8")
    assert "harness_ref: v0.4.0" in answers and "template_ref: v1.0.0" in answers
