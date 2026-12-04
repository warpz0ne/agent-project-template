"""The Spec Kit scaffold and the eval gate that every new project is stamped with.

The eval gate script is exercised directly in scratch folders. The scaffold is checked through real
Copier renders (setup tasks skipped, so no network and no submodules) for every combination of
`use_spec_kit`, `require_evals` and `use_our_harness`.
"""
import itertools
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SKELETON = ROOT / "skeleton"
GATE = SKELETON / "scripts" / "eval-gate.sh"
need_copier = pytest.mark.skipif(shutil.which("copier") is None,
                                 reason="copier is not installed locally; CI installs it")


# --- the gate script ----------------------------------------------------------------------------

def gate(tmp_path, run_sh=None, required=False):
    """Run the real eval-gate.sh inside a scratch project and return the finished process."""
    (tmp_path / "scripts").mkdir()
    shutil.copy(GATE, tmp_path / "scripts" / "eval-gate.sh")
    if run_sh is not None:
        (tmp_path / "evals").mkdir(exist_ok=True)
        (tmp_path / "evals" / "run.sh").write_text(run_sh, encoding="utf-8")
    if required:
        (tmp_path / "evals").mkdir(exist_ok=True)
        (tmp_path / "evals" / "REQUIRED.txt").write_text("on\n", encoding="utf-8")
    return subprocess.run(["bash", "scripts/eval-gate.sh"], cwd=tmp_path, capture_output=True, text=True, timeout=60)


def test_gate_warns_and_passes_when_there_are_no_evals_yet(tmp_path):
    r = gate(tmp_path)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "::warning::eval-gate: no evals/run.sh yet" in r.stdout


def test_gate_fails_without_evals_once_they_are_required(tmp_path):
    r = gate(tmp_path, required=True)
    assert r.returncode == 1
    assert "::error::eval-gate: evals/REQUIRED.txt exists but evals/run.sh does not" in r.stderr


def test_gate_runs_the_suite_and_passes_when_it_passes(tmp_path):
    r = gate(tmp_path, run_sh="echo case-1 score=1.0\nexit 0\n")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "case-1 score=1.0" in r.stdout and "evals passed" in r.stdout


@pytest.mark.parametrize("required", [False, True])
def test_gate_fails_when_the_suite_fails(tmp_path, required):
    r = gate(tmp_path, run_sh="echo case-1 score=0.2\nexit 3\n", required=required)
    assert r.returncode == 3 and "evals passed" not in r.stdout


def test_gate_runs_from_the_project_root_whatever_the_caller_directory(tmp_path):
    (tmp_path / "scripts").mkdir()
    shutil.copy(GATE, tmp_path / "scripts" / "eval-gate.sh")
    (tmp_path / "evals").mkdir()
    (tmp_path / "evals" / "run.sh").write_text('test -f evals/run.sh && echo ran-from-root\n', encoding="utf-8")
    elsewhere = tmp_path / "somewhere"
    elsewhere.mkdir()
    r = subprocess.run(["bash", str(tmp_path / "scripts" / "eval-gate.sh")], cwd=elsewhere,
                       capture_output=True, text=True, timeout=60)
    assert r.returncode == 0 and "ran-from-root" in r.stdout


# --- the scaffold, rendered for every combination -----------------------------------------------

CASES = list(itertools.product([True, False], repeat=3))


def case_id(case):
    s, e, h = case
    return f"spec_kit={int(s)}-require_evals={int(e)}-harness={int(h)}"


def render(tmp_path, spec_kit, require_evals, harness):
    src = tmp_path / "tpl"
    src.mkdir()
    shutil.copy(ROOT / "copier.yml", src / "copier.yml")
    shutil.copytree(SKELETON, src / "skeleton")
    out = tmp_path / "proj"
    args = ["copier", "copy", "--defaults", "--skip-tasks", "--data", "project_name=Demo"]
    for k, v in (("use_spec_kit", spec_kit), ("require_evals", require_evals), ("use_our_harness", harness)):
        args += ["--data", f"{k}={str(v).lower()}"]
    r = subprocess.run([*args, str(src), str(out)], capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stdout + r.stderr
    return out


@need_copier
@pytest.mark.parametrize("case", CASES, ids=case_id)
def test_render_has_exactly_the_chosen_scaffold(tmp_path, case):
    spec_kit, require_evals, harness = case
    out = render(tmp_path, *case)

    # the spec scaffold appears only when it was chosen, and never leaves an empty folder behind
    assert (out / ".specify" / "memory" / "constitution.md").is_file() == spec_kit
    assert (out / "specs" / "README.md").is_file() == spec_kit
    assert (out / ".specify").exists() == spec_kit and (out / "specs").exists() == spec_kit

    # the evals contract is always there; the marker file appears only when evals are required
    assert (out / "evals" / "README.md").is_file()
    assert (out / "evals" / "REQUIRED.txt").is_file() == require_evals
    assert os.access(out / "scripts" / "eval-gate.sh", os.X_OK)

    # CI runs the gate in either shape of ci.yml
    ci = (out / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    assert "bash scripts/eval-gate.sh" in ci
    if harness:
        assert "test_cmd: 'bash scripts/eval-gate.sh'" in ci
    else:
        assert "- name: Eval gate\n        run: bash scripts/eval-gate.sh" in ci
        assert ci.index("TEST_CMD\"") < ci.index("bash scripts/eval-gate.sh")

    # AGENTS.md always names the eval contract, and names the Spec Kit workflow only when it is on
    agents = " ".join((out / "AGENTS.md").read_text(encoding="utf-8").split())
    assert "`evals/README.md`" in agents and "`scripts/eval-gate.sh`" in agents
    assert ".kit/template/standards/rules/specs-and-evals.md" in agents
    assert ("Spec Kit" in agents) == spec_kit
    assert (".specify/memory/constitution.md" in agents) == spec_kit
    if spec_kit:
        assert "`specify`, then `plan`, then `tasks`, then `implement`" in agents

    # nothing unrendered, no placeholder, and no mention of the harness when it is off
    for f in out.rglob("*"):
        if not f.is_file():
            continue
        text = f.read_text(encoding="utf-8")
        if ".github" in f.parts:
            text = re.sub(r"\$\{\{.*?\}\}", "", text)
        assert "{{" not in text and "{%" not in text and "REPLACE_" not in text, f
        if not harness and f.name not in (".copier-answers.yml", "agents.yml"):
            assert "harness" not in text.lower(), f

    # the stamped project's own gate behaves as the contract says
    r = subprocess.run(["bash", "scripts/eval-gate.sh"], cwd=out, capture_output=True, text=True, timeout=60)
    assert r.returncode == (1 if require_evals else 0), r.stdout + r.stderr


@need_copier
def test_constitution_names_the_project_and_the_workflow(tmp_path):
    out = render(tmp_path, True, False, True)
    constitution = (out / ".specify" / "memory" / "constitution.md").read_text(encoding="utf-8")
    assert constitution.startswith("# Demo Constitution")
    assert "`evals/run.sh`" in constitution and "scripts/eval-gate.sh" in constitution
    specs = " ".join((out / "specs" / "README.md").read_text(encoding="utf-8").split())
    for step in ("`specify`", "`plan`", "`tasks`", "`implement`"):
        assert step in specs
    assert specs.index("`specify` turns") < specs.index("`plan` writes") < specs.index("`implement` builds")


def test_spec_kit_scaffold_lives_in_conditional_folders():
    """A folder whose name renders empty is skipped by Copier, so no stray empty folder is stamped."""
    names = {p.name for p in SKELETON.iterdir()}
    assert "{% if use_spec_kit %}.specify{% endif %}" in names
    assert "{% if use_spec_kit %}specs{% endif %}" in names
    assert not (SKELETON / "specs").exists() and not (SKELETON / ".specify").exists()
