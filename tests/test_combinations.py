"""Render every combination of the three optional choices, with the setup tasks, from local fixtures.

The three upstream repos are replaced by tiny local git repos, so no network is needed. Each fixture
has a `stable` branch and the release tags the template pins. Needs copier; CI installs it.
"""
import itertools
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

pytestmark = pytest.mark.skipif(
    shutil.which("copier") is None,
    reason="copier is not installed locally; CI installs copier==9.19.1 and runs these tests")

ROOT = Path(__file__).resolve().parent.parent
STORE = "example-org/example-memory"

# A minimal stand-in for the harness's scripts/kit_check.py: it only checks that paths exist.
KIT_CHECK_STUB = '''\
"""Stub kit check for fixtures: only checks that the pinned paths exist."""
import sys
from pathlib import Path

missing = [p for p in sys.argv[1:] if not Path(p).exists()]
if missing:
    print("missing: " + ", ".join(missing))
    sys.exit(1)
'''


def git(cwd, *args):
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, f"git {' '.join(args)} failed in {cwd}:\n{r.stdout}{r.stderr}"
    return r.stdout


def commit_all(repo, message="fixture"):
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "--allow-empty", "-m", message)


def make_repo(path, files, tags):
    path.mkdir(parents=True)
    for rel, text in files.items():
        target = path / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
    git(path, "init", "-q", "-b", "main")
    commit_all(path, "release")
    git(path, "branch", "stable")
    for tag in tags:
        git(path, "tag", tag)
    return f"file://{path}"


@pytest.fixture(scope="module")
def fixtures(tmp_path_factory):
    base = tmp_path_factory.mktemp("fixtures")
    env = {
        "GIT_AUTHOR_NAME": "Example Person", "GIT_AUTHOR_EMAIL": "person@example.com",
        "GIT_COMMITTER_NAME": "Example Person", "GIT_COMMITTER_EMAIL": "person@example.com",
        # git blocks file:// submodules by default; the fixtures need them.
        "GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "protocol.file.allow", "GIT_CONFIG_VALUE_0": "always",
    }
    tags = ["v0.5.0", "v1.1.0"]
    # `copier update` also re-creates the old version in a scratch folder and runs the tasks there,
    # without our --data. Rewrite the real urls to the fixtures so that step stays local too.
    real = {"harness-fixture": "agent-harness", "memory-fixture": "personal-memory-kit",
            "template-fixture": "agent-project-template"}
    env["GIT_CONFIG_COUNT"] = str(1 + len(real))
    for i, (fixture, name) in enumerate(real.items(), start=1):
        env[f"GIT_CONFIG_KEY_{i}"] = f"url.file://{base / fixture}.insteadOf"
        env[f"GIT_CONFIG_VALUE_{i}"] = f"https://github.com/warpz0ne/{name}"
    saved = {k: os.environ.get(k) for k in env}
    os.environ.update(env)
    harness = make_repo(base / "harness-fixture", {
        "AGENTS.base.md": "# Base rules\n",
        "contracts.json": json.dumps({"harness_rules": "1.0"}) + "\n",
        "scripts/kit_check.py": KIT_CHECK_STUB,
    }, tags)
    memory = make_repo(base / "memory-fixture", {
        "framework/AGENTS-BASE.md": "# Memory rules\n",
        "contracts.json": json.dumps({"memory_store": "1.0"}) + "\n",
    }, tags)
    # The template fixture is a copy of the shipped parts of this repo.
    tpl = base / "template-fixture"
    tpl.mkdir()
    shutil.copy(ROOT / "copier.yml", tpl / "copier.yml")
    shutil.copytree(ROOT / "skeleton", tpl / "skeleton")
    (tpl / "standards").mkdir()
    shutil.copy(ROOT / "standards" / "INDEX.md", tpl / "standards" / "INDEX.md")
    git(tpl, "init", "-q", "-b", "main")
    commit_all(tpl, "release")
    git(tpl, "branch", "stable")
    git(tpl, "tag", "v1.1.0")  # one tag only, so copier records an unambiguous template version
    yield {"harness_url": harness, "memory_kit_url": memory, "template_url": f"file://{tpl}", "src": tpl,
           "base": base}
    for k, v in saved.items():
        if v is None:
            os.environ.pop(k, None)
        else:
            os.environ[k] = v


def copier(*args, cwd=None):
    r = subprocess.run(["copier", *args], cwd=cwd, capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, f"copier {' '.join(args)} failed:\n{r.stdout}{r.stderr}"
    return r


def data_args(**answers):
    out = []
    for k, v in answers.items():
        out += ["--data", f"{k}={str(v).lower() if isinstance(v, bool) else v}"]
    return out


def render(fixtures, dest, harness, kit, rules, url_data=True):
    """Render with tasks. With url_data=False the real urls stay in place and git rewrites them to the
    fixtures (see the fixtures above), so .gitmodules matches what `copier update` re-creates."""
    urls = {}
    if url_data:
        urls = {k: fixtures[k] for k in ("harness_url", "memory_kit_url", "template_url")}
    copier("copy", "--trust", "--defaults",
           *data_args(project_name="Demo", owner_contact="Ops Bot", use_our_harness=harness,
                      use_our_memory_kit=kit, harness_memory_rules=rules, memory_store=STORE, **urls),
           str(fixtures["src"]), str(dest))
    commit_all(dest, "stamp")
    return dest


def tree(root, with_kit=True):
    """Relative paths of every file, without git internals and without the answers file."""
    out = {}
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root)
        if ".git" in rel.parts or rel.name == ".copier-answers.yml" or not p.is_file():
            continue
        if not with_kit and rel.parts[0] == ".kit":
            continue
        out[rel.as_posix()] = p
    return out


def parse_agents_yml(path):
    """The restricted YAML subset from the interface: nested two-space mappings, scalar values."""
    result, stack = {}, [(-1, {})]
    stack[0] = (-1, result)
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.split("#", 1)[0].rstrip()
        if not line.strip():
            continue
        indent = len(line) - len(line.lstrip())
        key, _, value = line.strip().partition(":")
        value = value.strip()
        while stack[-1][0] >= indent:
            stack.pop()
        parent = stack[-1][1]
        if value == "":
            parent[key] = {}
            stack.append((indent, parent[key]))
            continue
        if value in ("true", "false"):
            parent[key] = value == "true"
        elif value.lstrip("-").isdigit():
            parent[key] = int(value)
        else:
            parent[key] = value.strip('"')
    return result


CASES = list(itertools.product([True, False], repeat=3))


def case_id(case):
    h, k, r = case
    return f"harness={int(h)}-kit={int(k)}-rules={int(r)}"


@pytest.mark.parametrize("case", CASES, ids=case_id)
def test_combination_renders_only_what_was_chosen(fixtures, tmp_path, case):
    harness, kit, rules = case
    out = render(fixtures, tmp_path / "proj", harness, kit, rules)
    memory_rules = harness and rules

    agents = parse_agents_yml(out / "agents.yml")
    assert agents["schema"] == 1
    assert agents["harness"] == {"use_ours": harness, "contract": 1, "memory_rules": memory_rules}
    assert agents["template"] == {"use_ours": True}
    assert agents["memory"] == {"use_our_kit": kit, "store": STORE if memory_rules else "", "contract": 1}

    gitmodules = (out / ".gitmodules").read_text(encoding="utf-8")
    expected = {".kit/template"} | ({".kit/harness"} if harness else set()) | ({".kit/memory"} if kit else set())
    found = set(line.split('"')[1] for line in gitmodules.splitlines() if line.startswith("[submodule"))
    assert found == expected
    assert gitmodules.count("branch = stable") == len(expected)
    for path in expected:
        assert (out / path).is_dir() and any((out / path).iterdir()), path
    assert (out / ".kit/harness").exists() == harness
    assert (out / ".kit/memory").exists() == kit

    rendered = tree(out, with_kit=False)
    for name, path in rendered.items():
        text = path.read_text(encoding="utf-8")
        assert "{{" not in text and "{%" not in text, name
        if not harness:
            assert "agent-harness" not in text and ".kit/harness" not in text, name
        if not kit:
            assert "personal-memory-kit" not in text and ".kit/memory" not in text, name
        if not memory_rules:
            assert STORE not in text and "memory store" not in text and "write-through" not in text.lower(), name

    ci = (out / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    if harness:
        assert "\n  ci:\n" in ci and "project-ci.yml@v0.5.0" in ci
    else:
        assert "\n  ci-ok:\n" in ci and "gitleaks" in ci and "agent-harness" not in ci

    claude = (out / "CLAUDE.md").read_text(encoding="utf-8")
    assert ("@.kit/harness/AGENTS.base.md" in claude) == harness
    assert ("@.kit/memory/framework/AGENTS-BASE.md" in claude) == kit
    gemini = json.loads((out / ".gemini/settings.json").read_text(encoding="utf-8"))
    assert (".kit/harness/AGENTS.base.md" in gemini["contextFileName"]) == harness
    assert (".kit/memory/framework/AGENTS-BASE.md" in gemini["contextFileName"]) == kit

    agents_md = (out / "AGENTS.md").read_text(encoding="utf-8")
    assert agents_md.index("`agents.yml`") < agents_md.index("`.kit/template/standards/INDEX.md`")
    assert ("`.kit/harness/AGENTS.base.md`" in agents_md) == harness
    assert ("flush" in agents_md) == memory_rules
    assert ("`.kit/memory`" in agents_md) == kit


@pytest.mark.parametrize("kit", [True, False])
def test_memory_rules_choice_is_ignored_without_the_harness(fixtures, tmp_path, kit):
    on = render(fixtures, tmp_path / "on", False, kit, True)
    off = render(fixtures, tmp_path / "off", False, kit, False)
    a, b = tree(on), tree(off)
    assert sorted(a) == sorted(b)
    for name in a:
        assert a[name].read_bytes() == b[name].read_bytes(), name


def test_flipping_choices_off_with_copier_update(fixtures, tmp_path):
    flipped = render(fixtures, tmp_path / "flipped", True, True, True, url_data=False)
    assert (flipped / ".kit/harness").exists() and (flipped / ".kit/memory").exists()
    copier("update", "--trust", "--defaults", "--data", "use_our_harness=false",
           "--data", "use_our_memory_kit=false", cwd=flipped)
    fresh = render(fixtures, tmp_path / "fresh", False, False, False, url_data=False)

    a, b = tree(flipped), tree(fresh)
    assert sorted(a) == sorted(b)
    assert not (flipped / ".kit/harness").exists() and not (flipped / ".kit/memory").exists()
    for name in a:
        if not name.startswith(".kit/"):
            assert a[name].read_bytes() == b[name].read_bytes(), (
                f"{name} differs.\nafter update:\n{a[name].read_text()}\nfresh:\n{b[name].read_text()}")
    gitmodules = (flipped / ".gitmodules").read_text(encoding="utf-8")
    assert ".kit/template" in gitmodules and ".kit/harness" not in gitmodules and ".kit/memory" not in gitmodules
