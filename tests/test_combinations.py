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

# A minimal stand-in for the memory kit's framework/tools/store_contract.py: a store passes when it has a
# MEMORY.md index and every memory file the index links to exists.
STORE_CONTRACT_STUB = '''\
"""Stub store contract check for fixtures: MEMORY.md exists and every file it links to exists."""
import re
import sys
from pathlib import Path

store = Path(sys.argv[1])
index = store / "MEMORY.md"
if not index.is_file():
    print("missing MEMORY.md")
    sys.exit(1)
links = re.findall(r"\\]\\(([^)]+)\\)", index.read_text(encoding="utf-8"))
missing = [name for name in links if not (store / name).is_file()]
if missing:
    print("dangling index links: " + ", ".join(missing))
    sys.exit(1)
print(f"store ok: {len(links)} memories")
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
        "framework/tools/store_contract.py": STORE_CONTRACT_STUB,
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
           "base": base, "memory_kit_dir": base / "memory-fixture"}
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


def run_python(cwd, *args):
    return subprocess.run(["python3", "-I", *args], cwd=cwd, capture_output=True, text=True, timeout=120)


def make_store(path, memories=("one.md", "two.md"), dangling=False):
    """A fixture memory store: an index plus the memory files it links to."""
    path.mkdir(parents=True)
    lines = [f"- [{m}]({m}) - a fixture memory" for m in memories]
    for m in memories:
        (path / m).write_text(f"---\nname: {m}\n---\nA fixture memory.\n", encoding="utf-8")
    if dangling:
        lines.append("- [gone](gone.md) - points at a missing file")
    (path / "MEMORY.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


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

    if harness:
        # the pinned harness's own check runs against what was rendered
        check = [".kit/harness/scripts/kit_check.py", "agents.yml", "AGENTS.md", ".gitmodules", *sorted(expected)]
        r = run_python(out, *check)
        assert r.returncode == 0, r.stdout + r.stderr
        r = run_python(out, check[0], "no-such-path")
        assert r.returncode == 1 and "no-such-path" in r.stdout
    else:
        assert not (out / ".kit/harness/scripts/kit_check.py").exists()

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


def test_bring_your_own_store_passes_the_kit_store_contract(fixtures, tmp_path):
    """Harness memory rules on, our memory kit off: the project has no .kit/memory, and the store is
    checked with the kit's contract tool, run from a separate checkout of the kit."""
    out = render(fixtures, tmp_path / "proj", True, False, True)
    agents = parse_agents_yml(out / "agents.yml")
    assert agents["harness"]["memory_rules"] is True and agents["memory"]["use_our_kit"] is False
    assert agents["memory"]["store"] == STORE and not (out / ".kit/memory").exists()

    tool = fixtures["memory_kit_dir"] / "framework/tools/store_contract.py"
    assert tool.is_file()
    good = make_store(tmp_path / "store-good")
    r = run_python(out, str(tool), str(good))
    assert r.returncode == 0 and "store ok: 2 memories" in r.stdout, r.stdout + r.stderr
    bad = make_store(tmp_path / "store-bad", dangling=True)
    r = run_python(out, str(tool), str(bad))
    assert r.returncode == 1 and "gone.md" in r.stdout
    empty = tmp_path / "store-empty"
    empty.mkdir()
    assert run_python(out, str(tool), str(empty)).returncode == 1


UNSAFE_ANSWERS = [
    "harness_url=https://example.com/x; touch pwned",
    "harness_url=file:///tmp/x$(touch pwned)",
    "harness_url=https://example.com/x`touch pwned`",
    "harness_url=https://example.com/x'y",
    "harness_url=https://example.com/x y",
    "harness_url=https://example.com/x|y",
    "harness_url=https://example.com/x&y",
    "harness_url=ssh://example.com/x",
    "harness_url=-oProxyCommand=x",
    "memory_kit_url=https://example.com/x;y",
    "template_url=https://example.com/x\ntouch pwned",
    "harness_ref=v0.5.0; touch pwned",
    "harness_ref=main",
    "harness_ref=v1.2",
    "harness_ref=$(touch pwned)",
    'memory_kit_ref=v1.1.0"x',
    "memory_kit_ref=ABCDEF0123456789ABCDEF0123456789ABCDEF01",
    "template_ref=v1.1.0 --foo",
]


@pytest.mark.parametrize("answer", UNSAFE_ANSWERS)
def test_unsafe_url_and_ref_answers_are_rejected(fixtures, tmp_path, answer):
    dest = tmp_path / "proj"
    r = subprocess.run(
        ["copier", "copy", "--trust", "--defaults", "--data", "project_name=Demo", "--data", "use_our_harness=true",
         "--data", "use_our_memory_kit=true", "--data", "harness_memory_rules=true", "--data", f"memory_store={STORE}",
         "--data", answer, str(fixtures["src"]), str(dest)],
        capture_output=True, text=True, timeout=600)
    assert r.returncode != 0, "copier accepted " + repr(answer)
    assert not (dest / "pwned").exists() and not (tmp_path / "pwned").exists() and not Path("pwned").exists()
    assert not (dest / ".kit").exists()


@pytest.mark.parametrize("kit", [True, False])
def test_memory_rules_choice_is_ignored_without_the_harness(fixtures, tmp_path, kit):
    on = render(fixtures, tmp_path / "on", False, kit, True)
    off = render(fixtures, tmp_path / "off", False, kit, False)
    a, b = tree(on), tree(off)
    assert sorted(a) == sorted(b)
    for name in a:
        assert a[name].read_bytes() == b[name].read_bytes(), name


def submodule_pins(repo):
    """The commit each submodule is pinned to, as recorded in the index."""
    out = {}
    for line in git(repo, "ls-files", "-s", ".kit").splitlines():
        mode, sha, _, path = line.split(None, 3)
        if mode == "160000":
            out[path] = sha
    return out


def assert_same_project(actual, expected):
    """Same files and bytes (submodule contents included), same .gitmodules, same submodule pins."""
    a, b = tree(actual), tree(expected)
    assert sorted(a) == sorted(b)
    for name in a:
        assert a[name].read_bytes() == b[name].read_bytes(), (
            f"{name} differs.\nactual:\n{a[name].read_text()}\nexpected:\n{b[name].read_text()}")
    assert (actual / ".gitmodules").read_text(encoding="utf-8") == (expected / ".gitmodules").read_text(encoding="utf-8")
    assert submodule_pins(actual) == submodule_pins(expected)


def test_flipping_choices_off_and_back_on_with_copier_update(fixtures, tmp_path):
    flipped = render(fixtures, tmp_path / "flipped", True, True, True, url_data=False)
    assert (flipped / ".kit/harness").exists() and (flipped / ".kit/memory").exists()

    copier("update", "--trust", "--defaults", "--data", "use_our_harness=false",
           "--data", "use_our_memory_kit=false", cwd=flipped)
    fresh_off = render(fixtures, tmp_path / "fresh-off", False, False, False, url_data=False)
    assert not (flipped / ".kit/harness").exists() and not (flipped / ".kit/memory").exists()
    assert_same_project(flipped, fresh_off)
    gitmodules = (flipped / ".gitmodules").read_text(encoding="utf-8")
    assert ".kit/template" in gitmodules and ".kit/harness" not in gitmodules and ".kit/memory" not in gitmodules

    commit_all(flipped, "all off")
    copier("update", "--trust", "--defaults", "--data", "use_our_harness=true",
           "--data", "use_our_memory_kit=true", "--data", "harness_memory_rules=true",
           "--data", f"memory_store={STORE}", cwd=flipped)
    fresh_on = render(fixtures, tmp_path / "fresh-on", True, True, True, url_data=False)
    assert (flipped / ".kit/harness").is_dir() and (flipped / ".kit/memory").is_dir()
    assert_same_project(flipped, fresh_on)
    assert set(submodule_pins(flipped)) == {".kit/template", ".kit/harness", ".kit/memory"}
