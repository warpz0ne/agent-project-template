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
    claude = (SKELETON / "CLAUDE.md.jinja").read_text(encoding="utf-8")
    assert "@AGENTS.md" in claude
    assert "{% if use_our_harness %}@.kit/harness/AGENTS.base.md" in claude
    assert "@.kit/template/standards/INDEX.md" in claude
    assert "{% if use_our_memory_kit %}@.kit/memory/framework/AGENTS-BASE.md" in claude
    gemini = (SKELETON / ".gemini" / "settings.json.jinja").read_text(encoding="utf-8")
    assert '"AGENTS.md"{% if use_our_harness %}, ".kit/harness/AGENTS.base.md"{% endif %}' in gemini
    assert '".kit/template/standards/INDEX.md"{% if use_our_memory_kit %}, ".kit/memory/framework/AGENTS-BASE.md"' in gemini
    assert not (SKELETON / "CLAUDE.md").exists(), "CLAUDE.md is now CLAUDE.md.jinja"
    assert not (SKELETON / ".gemini" / "settings.json").exists(), "settings.json is now settings.json.jinja"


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
    caller, local = text.split("{%- else -%}")
    assert "uses: warpz0ne/agent-harness/.github/workflows/project-ci.yml@{{ harness_ref }}" in caller
    assert "test_cmd: 'bash scripts/eval-gate.sh'" in caller  # the eval gate rides in the harness's test slot
    assert "run:" not in caller and "steps:" not in caller
    # without the harness there is still one required gate, with pinned actions and gitleaks
    assert "ci-ok:" in local and "TEST_CMD" in local and "GITLEAKS_VERSION: 8.21.2" in local
    # the archive is downloaded on its own, checked against a pinned SHA-256, and only then unpacked
    assert not re.search(r"\|\s*(tar|sh|bash)\b", local), "never pipe a download into tar or a shell"
    assert "sha256sum --check" in local
    assert local.index("sha256sum --check") < local.index("tar -xzf") < local.index("gitleaks git")
    digest = re.search(r"GITLEAKS_SHA256: (\S+)", local).group(1)
    assert re.fullmatch(r"[0-9a-f]{64}", digest), digest
    assert "agent-harness" not in local
    assert "actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683 # v4.2.2" in local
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
    for q in ("project_name:", "owner_contact:", "use_our_harness:", "harness_ref:", "use_our_memory_kit:",
              "memory_kit_ref:", "harness_memory_rules:", "use_spec_kit:", "require_evals:", "memory_store:", "template_ref:",
              "harness_url:", "memory_kit_url:", "template_url:"):
        assert re.search(rf"^{q}", text, re.M), q
    assert "default: v0.7.0" in text and "default: v1.3.0" in text
    assert text.count("when: false") == 3  # the three hidden url questions
    assert "git init -b main" in text
    for path in (".kit/harness", ".kit/template", ".kit/memory"):
        assert path in text
    for url in ("https://github.com/warpz0ne/agent-harness", "https://github.com/warpz0ne/agent-project-template",
                "https://github.com/warpz0ne/personal-memory-kit"):
        assert url in text
    # idempotent for `copier update`: each submodule add is skipped when the path exists
    assert text.count("[ -e .kit/") == 3
    assert text.count("git submodule add -b stable") == 3
    # a switched-off choice removes its submodule
    assert text.count("git submodule deinit -f") == 2 and text.count("git rm -f") == 2


def test_start_command_and_template_pin_name_the_newest_release():
    """The documented command, the template pin and the changelog move together, so a new project never starts from an
    older release than the one being shipped (v1.1.2 and v1.2.0 still told people to start from v1.1.0)."""
    tag = r"v[0-9]+[.][0-9]+[.][0-9]+"
    newest = re.search(rf"^## ({tag})$", (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"), re.M).group(1)
    copier_yml = (ROOT / "copier.yml").read_text(encoding="utf-8")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    pin = re.search(rf"^template_ref:\n(?:  .*\n)*?  default: ({tag})$", copier_yml, re.M).group(1)
    commands = re.findall(rf"--vcs-ref ({tag})", copier_yml + readme)
    assert len(commands) == 3, commands
    assert {pin, *commands} == {newest}
    assert f"`template_ref` default {newest}" in readme


# --- a real render (needs copier; CI installs it) -------------------------------------------------

@pytest.mark.skipif(shutil.which("copier") is None,
                    reason="copier is not installed locally; CI installs copier==9.19.1 and runs this test")
def test_copier_render_with_tasks_skipped(tmp_path):
    src = tmp_path / "tpl"
    src.mkdir()
    shutil.copy(ROOT / "copier.yml", src / "copier.yml")
    shutil.copytree(SKELETON, src / "skeleton")
    out = tmp_path / "proj"
    r = subprocess.run(
        ["copier", "copy", "--defaults", "--skip-tasks", "--data", "project_name=Demo",
         "--data", "owner_contact=Ops Bot", str(src), str(out)],
        capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stdout + r.stderr
    for name in ("AGENTS.md", "CLAUDE.md", ".gemini/settings.json", ".github/workflows/ci.yml",
                 ".github/dependabot.yml", "docs/STATUS.md", ".copier-answers.yml", "agents.yml"):
        assert (out / name).is_file(), name
    assert not (out / ".github" / "workflows" / "model-guard.yml").exists()
    assert not (out / ".kit").exists()  # tasks skipped: the submodules are not added here
    ci = (out / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    assert "agent-harness/.github/workflows/project-ci.yml@v0.7.0" in ci
    agents = (out / "AGENTS.md").read_text(encoding="utf-8")
    assert "Ops Bot" in agents and "Demo" in agents
    for f in out.rglob("*"):
        if f.is_file() and ".git" not in f.parts:
            t = f.read_text(encoding="utf-8")
            if ".github" in f.parts:  # GitHub Actions expressions (${{ ... }}) belong in workflow files
                t = re.sub(r"\$\{\{.*?\}\}", "", t)
            assert "{{" not in t and "{%" not in t, f
    answers = (out / ".copier-answers.yml").read_text(encoding="utf-8")
    assert "harness_ref: v0.7.0" in answers and "template_ref: v1.3.0" in answers
    assert "use_our_harness: true" in answers and "use_our_memory_kit: false" in answers
    agents_yml = (out / "agents.yml").read_text(encoding="utf-8")
    assert "use_ours: true" in agents_yml and "use_our_kit: false" in agents_yml


def _render_review(tmp_path, *data):
    if shutil.which("copier") is None:
        pytest.skip("copier is not installed locally; CI installs it")
    src = tmp_path / "tpl"
    src.mkdir()
    shutil.copy(ROOT / "copier.yml", src / "copier.yml")
    shutil.copytree(SKELETON, src / "skeleton")
    out = tmp_path / "proj"
    args = ["copier", "copy", "--defaults", "--skip-tasks", "--data", "project_name=Demo"]
    for d in data:
        args += ["--data", d]
    r = subprocess.run([*args, str(src), str(out)], capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stdout + r.stderr
    return out / ".github" / "workflows"


def test_review_opt_out_with_the_harness_renders_no_review_files(tmp_path):
    wf = _render_review(tmp_path, "use_independent_review=false")
    assert (wf / "ci.yml").is_file()
    assert not (wf / "independent-review.yml").exists()
    assert not (wf / "ci-review-credential-check.yml").exists()


def test_review_custom_pin_and_references_reach_both_files(tmp_path):
    sha = "0123456789abcdef0123456789abcdef01234567"
    wf = _render_review(tmp_path, f"review_action_ref={sha}", "review_op_openai_ref=op://v1/oa/credential",
                        "review_op_gemini_ref=op://v1/ge/credential")
    review = (wf / "independent-review.yml").read_text(encoding="utf-8")
    check = (wf / "ci-review-credential-check.yml").read_text(encoding="utf-8")
    assert f"independent-review@{sha}" in review
    for text in (review, check):
        assert "op://v1/oa/credential" in text and "op://v1/ge/credential" in text
    assert "builder-vendor: ${{ steps.builder.outputs.vendor }}" in review
    assert "unknown builder for branch" in review  # attribution fails closed


def test_review_secret_name_and_stand_in_key_are_the_owners_answers(tmp_path):
    wf = _render_review(tmp_path, "review_secret_name=MY_REVIEW_TOKEN", "review_op_xai_ref=op://v1/xa/credential")
    review = (wf / "independent-review.yml").read_text(encoding="utf-8")
    check = (wf / "ci-review-credential-check.yml").read_text(encoding="utf-8")
    assert "          op-gemini-ref: op://example-vault/gemini-review-key/credential\n" in review
    assert "          op-xai-ref: op://v1/xa/credential\n" in review
    for text in (review, check):
        assert "secrets.MY_REVIEW_TOKEN }}" in text and "OP_REVIEW_SERVICE_ACCOUNT_TOKEN" not in text


def test_review_without_a_stand_in_key_leaves_the_fallback_off(tmp_path):
    review = (_render_review(tmp_path) / "independent-review.yml").read_text(encoding="utf-8")
    assert "op-xai-ref:" not in review
    assert review.endswith("          op-gemini-ref: op://example-vault/gemini-review-key/credential\n")
    assert "op-service-account-token: ${{ secrets.OP_REVIEW_SERVICE_ACCOUNT_TOKEN }}" in review


@pytest.mark.parametrize("answer", ["review_secret_name=GITHUB_TOKEN", "review_secret_name=my token",
                                    "review_secret_name=", "review_op_xai_ref=not-a-reference"])
def test_review_answers_that_cannot_work_are_refused(tmp_path, answer):
    if shutil.which("copier") is None:
        pytest.skip("copier is not installed locally; CI installs it")
    src = tmp_path / "tpl"
    src.mkdir()
    shutil.copy(ROOT / "copier.yml", src / "copier.yml")
    shutil.copytree(SKELETON, src / "skeleton")
    r = subprocess.run(["copier", "copy", "--defaults", "--skip-tasks", "--data", "project_name=Demo",
                        "--data", answer, str(src), str(tmp_path / "proj")], capture_output=True, text=True, timeout=300)
    assert r.returncode != 0


def test_review_pin_must_be_a_full_sha(tmp_path):
    if shutil.which("copier") is None:
        pytest.skip("copier is not installed locally; CI installs it")
    src = tmp_path / "tpl"
    src.mkdir()
    shutil.copy(ROOT / "copier.yml", src / "copier.yml")
    shutil.copytree(SKELETON, src / "skeleton")
    r = subprocess.run(["copier", "copy", "--defaults", "--skip-tasks", "--data", "project_name=Demo",
                        "--data", "review_action_ref=v0.5.0", str(src), str(tmp_path / "proj")],
                       capture_output=True, text=True, timeout=300)
    assert r.returncode != 0
