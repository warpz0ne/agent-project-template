import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOL = ROOT / "tools" / "model-guard"
GUARD = TOOL / "model_guard.py"
LIST = TOOL / "retired-claude-models.txt"
README = TOOL / "README.md"
REPO_CI = ROOT / ".github" / "workflows" / "model-guard.yml"
QUALITY = ROOT / "standards" / "rules" / "quality-and-review.md"

# Built at runtime so this file never holds a retired ID and the repo scan stays clean.
RETIRED = "claude-opus-" + "4-1"


def run(*args, cwd=ROOT):
    return subprocess.run([sys.executable, "-B", str(GUARD), *args], cwd=cwd,
                          capture_output=True, text=True, timeout=60)


def test_scan_uses_the_current_folder_and_skips_the_kit_submodules(tmp_path):
    # Run from the project root, the guard scans that folder (not the script's own folder)
    # and never reads the pinned .kit/ submodules.
    (tmp_path / "app.py").write_text('MODEL = "' + RETIRED + '"\n', encoding="utf-8")
    kit = tmp_path / ".kit" / "template"
    kit.mkdir(parents=True)
    (kit / "notes.md").write_text(RETIRED + "\n", encoding="utf-8")
    r = run(cwd=tmp_path)
    assert r.returncode == 1
    assert r.stdout.splitlines() == [f"app.py:1: {RETIRED}"] or r.stdout.splitlines() == [f"./app.py:1: {RETIRED}"]


def test_repo_has_no_retired_ids():
    r = run(str(ROOT))
    assert r.returncode == 0, r.stdout + r.stderr
    assert "no retired or deprecated Claude model IDs found" in r.stdout


def test_retired_id_fails_with_path_line_only(tmp_path):
    f = tmp_path / "call.py"
    f.write_text('import x\nMODEL = "' + RETIRED + '"\n', encoding="utf-8")
    r = run(str(tmp_path))
    assert r.returncode == 1
    assert r.stdout.splitlines() == [f"{f}:2: {RETIRED}"]
    assert r.stderr == ""


def test_allow_marker_skips_line(tmp_path):
    f = tmp_path / "notes.md"
    f.write_text("We moved off " + RETIRED + ".  <!-- model-guard: allow -->\n", encoding="utf-8")
    r = run(str(tmp_path))
    assert r.returncode == 0, r.stdout
    f.write_text("We moved off " + RETIRED + ".\n", encoding="utf-8")
    assert run(str(tmp_path)).returncode == 1


def readme():
    return re.sub(r"\s+", " ", README.read_text(encoding="utf-8").replace("> ", " "))


def test_readme_explains_purpose():
    s = readme()
    assert "retired or deprecated Claude model IDs" in s
    assert "`not_found_error`" in s
    assert "every project made from this template runs this guard in CI" in s


def test_readme_usage_and_escape():
    s = readme()
    assert "`python3 .kit/template/tools/model-guard/model_guard.py [PATH ...]` exits 1 on a match" in s
    assert "prints only `path:line: model-id`" in s
    assert "`python3 .kit/template/tools/model-guard/model_guard.py --check-source`" in s
    assert "exits 2 when the list is out of date" in s
    assert "`model-guard: allow` on a line skips it." in s


def test_readme_says_tests_and_ci_exist():
    s = readme()
    assert "Tests: `tests/test_model_guard.py` (offline)." in s
    assert "CI: `.github/workflows/model-guard.yml` runs the tests and the scan on every pull request" in s
    assert "`--check-source` weekly (Mondays 13:17 UTC)" in s
    assert "a later PR adds" not in s and "nothing runs the guard" not in s


def test_readme_short_and_plain():
    t = README.read_text(encoding="utf-8")
    assert len(t.splitlines()) <= 30
    assert "throwaway" not in t.lower()
    assert "{{" not in t and "{%" not in t


def check_workflow(path, prefix):
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    assert "permissions:" in lines and "  contents: read" in lines
    assert "secrets." not in text and "${{" not in text
    assert '    - cron: "17 13 * * 1"  # Mondays 13:17 UTC' in lines
    for trigger in ("  pull_request:", "  push:", "    branches: [main]", "  workflow_dispatch:"):
        assert trigger in lines, trigger
    assert "      - uses: actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683 # v4.2.2" in lines  # full commit SHA
    assert not [l for l in lines if "uses:" in l and not re.search(r"@[0-9a-f]{40}( |$)", l)], "every action pinned to a SHA"
    assert f"      - run: python3 -m unittest discover -s {prefix}tools/model-guard/tests -v" in lines
    assert f"      - run: python3 {prefix}tools/model-guard/model_guard.py ." in lines
    # --check-source appears once, only in the step guarded by the schedule/workflow_dispatch condition.
    hits = [i for i, line in enumerate(lines) if "--check-source" in line]
    assert len(hits) == 1, path
    assert lines[hits[0]] == f"        run: python3 {prefix}tools/model-guard/model_guard.py --check-source"
    assert lines[hits[0] - 1] == (
        "      - if: github.event_name == 'schedule' || github.event_name == 'workflow_dispatch'")


def test_repo_workflow():
    check_workflow(REPO_CI, "")


def test_unit_tests_pass_under_unittest():
    r = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", str(TOOL / "tests")],
                       cwd=ROOT, capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "Ran 19 tests" in r.stderr


def test_quality_rules_require_model_guard_in_ci():
    lines = QUALITY.read_text(encoding="utf-8").splitlines()
    assert ("Every project runs tools/model-guard in CI: a retired or deprecated Claude model ID "
            "fails the build.") in lines
