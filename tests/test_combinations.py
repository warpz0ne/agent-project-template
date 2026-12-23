"""Render every combination of the three optional choices, with the setup tasks, from local fixtures.

The template is copied into a local git repo. The harness and the memory kit are real: each is a file://
clone of the real repo at its current HEAD (with a `stable` branch and the release tags the template pins),
so the real `scripts/kit_check.py` and the real `framework/tools/store_contract.py` run, not stand-ins.
Where the clone comes from, in order: the env var HARNESS_SRC or MEMORY_KIT_SRC, a sibling folder
(../agent-harness, ../personal-memory-kit), then GitHub. A source that cannot be cloned fails the tests;
nothing is skipped quietly. Needs copier; CI installs it.
"""
import itertools
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

pytestmark = pytest.mark.skipif(
    shutil.which("copier") is None,
    reason="copier is not installed locally; CI installs copier==9.19.1 and runs these tests")

ROOT = Path(__file__).resolve().parent.parent
STORE = "example-org/example-memory"
SOURCES = {
    "harness": ("HARNESS_SRC", "agent-harness"),
    "memory": ("MEMORY_KIT_SRC", "personal-memory-kit"),
}


def source_of(kind):
    """Where the real repo is cloned from: env var, then a sibling folder, then GitHub."""
    var, name = SOURCES[kind]
    if os.environ.get(var):
        return os.environ[var]
    sibling = ROOT.parent / name
    return str(sibling) if sibling.is_dir() else f"https://github.com/warpz0ne/{name}"


def git(cwd, *args):
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, f"git {' '.join(args)} failed in {cwd}:\n{r.stdout}{r.stderr}"
    return r.stdout


def commit_all(repo, message="fixture"):
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "--allow-empty", "-m", message)


def clone_real(source, path, tags):
    """A file:// fixture clone of a real repo at its current HEAD, with `stable` and the release tags on HEAD."""
    url = f"file://{Path(source).resolve()}" if Path(source).is_dir() else source
    r = subprocess.run(["git", "clone", "-q", url, str(path)], capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, f"cannot clone {source} (fixtures are never skipped):\n{r.stdout}{r.stderr}"
    head = git(path, "rev-parse", "HEAD").strip()
    git(path, "checkout", "-q", "--detach")
    git(path, "branch", "-f", "stable", head)
    for tag in tags:
        git(path, "tag", "-f", tag, head)
    return f"file://{path}", head


@pytest.fixture(scope="module")
def fixtures(tmp_path_factory):
    base = tmp_path_factory.mktemp("fixtures")
    env = {
        "GIT_AUTHOR_NAME": "Example Person", "GIT_AUTHOR_EMAIL": "person@example.com",
        "GIT_COMMITTER_NAME": "Example Person", "GIT_COMMITTER_EMAIL": "person@example.com",
        # git blocks file:// submodules by default; the fixtures need them.
        "GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "protocol.file.allow", "GIT_CONFIG_VALUE_0": "always",
    }
    tags = ["v0.5.0", "v0.6.0", "v0.6.1", "v0.7.0", "v1.1.0", "v1.1.1"]
    # Clone first: the url rewrites below would also catch a GitHub fallback source.
    harness_dir, memory_dir = base / "harness-fixture", base / "memory-fixture"
    harness, harness_head = clone_real(source_of("harness"), harness_dir, tags)
    memory, memory_head = clone_real(source_of("memory"), memory_dir, tags)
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
    git(tpl, "tag", "v1.3.0")  # one tag only, so copier records an unambiguous template version
    yield {"harness_url": harness, "memory_kit_url": memory, "template_url": f"file://{tpl}", "src": tpl,
           "base": base, "memory_kit_dir": memory_dir, "harness_dir": harness_dir,
           "harness_head": harness_head, "memory_head": memory_head}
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


STORE_YML = {
    "contract": "1", "search": "python3 -c pass", "write": "pull_request",
    "required_checks": "[ci, privacy-review]", "merge": "auto_on_green",
    "gate_paths": "[.kit/**, .github/**, memory-store.yml]",
}


def make_store(path, **overrides):
    """A fixture memory store holding a memory-store.yml. A None override leaves that key out."""
    path.mkdir(parents=True)
    values = {**STORE_YML, **overrides}
    lines = ["# fixture store, same shape as the kit starter", *(f"{k}: {v}" for k, v in values.items() if v is not None)]
    (path / "memory-store.yml").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def jobs_of(workflow_text):
    """The job ids of a workflow file, in order."""
    jobs = workflow_text.split("\njobs:\n", 1)[1]
    return re.findall(r"^  ([A-Za-z0-9_-]+):\s*$", jobs, re.M)


def required_status(out):
    """The status name a branch ruleset must require, worked out from the rendered workflow. A job that calls
    a reusable workflow shows as `<caller job> / <called job>`; a plain job shows as its own name."""
    text = (out / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    (caller,) = jobs_of(text)
    if "uses: warpz0ne/agent-harness/.github/workflows/project-ci.yml@" not in text:
        return caller
    reusable = (out / ".kit/harness/.github/workflows/project-ci.yml").read_text(encoding="utf-8")
    called = jobs_of(reusable)
    # From harness v0.6.0 the reusable workflow has several jobs; the gate the ruleset requires is `ci-ok`.
    gate = "ci-ok" if "ci-ok" in called else called[0] if len(called) == 1 else None
    assert gate, f"no single gate job in project-ci.yml: {called}"
    return f"{caller} / {gate}"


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
    # From harness v0.6.0 (the default ref is v0.7.0) new projects merge on green and have seen contract minor 1.
    merge_on_green = {"agents_merge_on_green": True, "contract_minor_seen": 1} if harness else {}
    assert agents["harness"] == {"use_ours": harness, "contract": 1, "memory_rules": memory_rules, **merge_on_green}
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
        # the real kit_check.py, from the pinned fixture clone of the real harness, runs against what was rendered
        assert (out / ".kit/harness/scripts/kit_check.py").read_bytes() == (
            fixtures["harness_dir"] / "scripts/kit_check.py").read_bytes()
        r = run_python(out, ".kit/harness/scripts/kit_check.py")
        assert r.returncode == 0 and "kit_check: ok" in r.stdout, r.stdout + r.stderr
        assert "rules: memory rules " + ("on" if memory_rules else "off") in r.stdout
        assert STORE not in r.stdout + r.stderr  # the checker never prints the store name
        r = run_python(out, ".kit/harness/scripts/kit_check.py", "--paths", "no-such-path")
        assert r.returncode == 1 and "missing: no-such-path" in r.stderr and "kit_check: FAILED" in r.stderr
    else:
        assert not (out / ".kit/harness").exists()

    # The cross-vendor review and its daily credential check come with the harness (use_independent_review
    # defaults to it), pinned to a full agent-harness commit sha, and never run pull-request code.
    review = out / ".github/workflows/independent-review.yml"
    check = out / ".github/workflows/ci-review-credential-check.yml"
    assert review.exists() == harness and check.exists() == harness
    if harness:
        text = review.read_text(encoding="utf-8")
        assert "uses: warpz0ne/agent-harness/.github/actions/independent-review@ca1e16b15602d0cdd7b36ae6c7e2067b9662c963" in text
        assert "pull_request_target:" in text and "\n  pull_request:" not in text
        assert "actions/checkout" not in text and "secrets.OP_REVIEW_SERVICE_ACCOUNT_TOKEN" in text
        assert "op://example-vault/openai-review-key/credential" in text
        assert "op://example-vault/gemini-review-key/credential" in check.read_text(encoding="utf-8")

    # every new project gets the Spec Kit scaffold and the eval gate; the real kit_check above accepts agents.yml
    assert (out / ".specify/memory/constitution.md").is_file() and (out / "specs/README.md").is_file()
    assert (out / "evals/README.md").is_file() and (out / "scripts/eval-gate.sh").is_file()
    assert not (out / "evals/REQUIRED.txt").exists()  # off by default; turned on with the first spec-built feature
    gate = run_python(out, "-c", "import subprocess,sys; sys.exit(subprocess.call(['bash','scripts/eval-gate.sh']))")
    assert gate.returncode == 0 and "no evals/run.sh yet" in gate.stdout, gate.stdout + gate.stderr

    rendered = tree(out, with_kit=False)
    for name, path in rendered.items():
        text = path.read_text(encoding="utf-8")
        # GitHub Actions expressions (${{ ... }}) are meant to survive into workflow files; nothing else may.
        bare = re.sub(r"\$\{\{.*?\}\}", "", text) if name.startswith(".github/workflows/") else text
        assert "{{" not in bare and "{%" not in bare, name
        assert "REPLACE_" not in text, name + " still has a REPLACE_ placeholder"
        if not harness and name != "agents.yml":  # agents.yml names the choice itself: `harness: use_ours: false`
            assert "harness" not in text.lower(), name + " names the harness although it is off"
        if not kit:
            assert "personal-memory-kit" not in text and ".kit/memory" not in text, name
        if not memory_rules:
            assert STORE not in text and "memory store" not in text and "write-through" not in text.lower(), name

    ci = (out / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    status = "ci / ci-ok" if harness else "ci-ok"
    assert required_status(out) == status
    assert "is exactly `" + status + "`" in ci  # the rendered comment states the required status for this combination
    if harness:
        assert jobs_of(ci) == ["ci"] and "project-ci.yml@v0.7.0" in ci
        assert "gitleaks" not in ci  # the secret scan lives in the harness's reusable gate
    else:
        # no harness: the render's own gate is the single `ci-ok` job, with a checksum-verified secret scan
        assert jobs_of(ci) == ["ci-ok"] and "ci / ci-ok" not in ci
        assert "actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683" in ci
        digest = re.search(r"GITLEAKS_SHA256: (\S+)", ci).group(1)
        assert re.fullmatch(r"[0-9a-f]{64}", digest), digest
        assert ci.index("sha256sum --check --strict") < ci.index("tar -xzf") < ci.index("gitleaks git")
        assert 'if [ -n "$TEST_CMD" ]' in ci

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


def store_check(cwd, tool, store, *extra):
    return run_python(cwd, str(tool), "check", "--root", str(store), *extra)


def test_bring_your_own_store_passes_the_real_store_contract(fixtures, tmp_path):
    """Harness memory rules on, our memory kit off: the project has no .kit/memory, and the store is checked
    with the real store_contract.py from a fixture clone of the real memory kit at its current HEAD."""
    out = render(fixtures, tmp_path / "proj", True, False, True)
    agents = parse_agents_yml(out / "agents.yml")
    assert agents["harness"]["memory_rules"] is True and agents["memory"]["use_our_kit"] is False
    assert agents["memory"]["store"] == STORE and not (out / ".kit/memory").exists()

    tool = fixtures["memory_kit_dir"] / "framework/tools/store_contract.py"
    assert git(fixtures["memory_kit_dir"], "rev-parse", "HEAD").strip() == fixtures["memory_head"]
    good = make_store(tmp_path / "store-good")
    r = store_check(out, tool, good)
    assert r.returncode == 0 and "store_contract: ok" in r.stdout, r.stdout + r.stderr
    r = store_check(out, tool, good, "--probe", "example")
    assert r.returncode == 0 and "probe: exit code 0" in r.stdout, r.stdout + r.stderr
    cautious = make_store(tmp_path / "store-cautious", merge="cautious")
    assert store_check(out, tool, cautious).returncode == 0


# (case id, memory-store.yml overrides, text the real checker must print)
STORE_REJECTIONS = [
    ("wrong-contract-major", {"contract": "2"}, "contract must be 1"),
    ("no-contract", {"contract": None}, "contract must be 1"),
    ("write-direct", {"write": "direct"}, "write must be pull_request"),
    ("write-missing", {"write": None}, "write must be pull_request"),
    ("missing-ci-check", {"required_checks": "[privacy-review]"}, "required_checks must include ci"),
    ("missing-privacy-check", {"required_checks": "[ci]"}, "required_checks must include privacy-review"),
    ("checks-not-a-list", {"required_checks": "ci"}, "required_checks must be a list"),
    ("bad-merge-policy", {"merge": "always"}, "merge must be cautious or auto_on_green"),
    ("no-merge-policy", {"merge": None}, "merge must be cautious or auto_on_green"),
    ("gate-path-kit-missing", {"gate_paths": "[.github/**, memory-store.yml]"}, "gate_paths must include .kit/**"),
    ("gate-path-github-missing", {"gate_paths": "[.kit/**, memory-store.yml]"}, "gate_paths must include .github/**"),
    ("gate-path-store-file-missing", {"gate_paths": "[.kit/**, .github/**]"}, "gate_paths must include memory-store.yml"),
    ("no-gate-paths", {"gate_paths": None}, "gate_paths must be a list"),
    ("no-search", {"search": None}, "search must be a non-empty command"),
]


@pytest.mark.parametrize("name,overrides,message", STORE_REJECTIONS, ids=[c[0] for c in STORE_REJECTIONS])
def test_real_store_contract_rejects_a_bad_store(fixtures, tmp_path, name, overrides, message):
    tool = fixtures["memory_kit_dir"] / "framework/tools/store_contract.py"
    bad = make_store(tmp_path / "store", **overrides)
    r = store_check(tmp_path, tool, bad)
    assert r.returncode == 1 and message in r.stdout, name + ": " + r.stdout + r.stderr
    assert "store_contract: ok" not in r.stdout


def test_real_store_contract_rejects_a_missing_file_and_a_failing_probe(fixtures, tmp_path):
    tool = fixtures["memory_kit_dir"] / "framework/tools/store_contract.py"
    empty = tmp_path / "store-empty"
    empty.mkdir()
    r = store_check(tmp_path, tool, empty)
    assert r.returncode == 1 and "memory-store.yml not found" in r.stdout
    failing = make_store(tmp_path / "store-failing", search='"false"')  # quoted, so it is the word false and not a boolean
    assert store_check(tmp_path, tool, failing).returncode == 0  # the file is valid; only the probe runs it
    r = store_check(tmp_path, tool, failing, "--probe", "example")
    assert r.returncode == 1 and "search probe must exit 0" in r.stdout


@pytest.mark.parametrize("old,new,message", [
    ("contract: 1", "contract: 2", "contract mismatch: harness_rules provides major 1"),
    ("memory_rules: true", "memory_rules: false", "disagrees with agents.yml"),
], ids=["wrong-contract-major", "answers-disagree"])
def test_real_kit_check_rejects_a_project_that_disagrees_with_the_kit(fixtures, tmp_path, old, new, message):
    out = render(fixtures, tmp_path / "proj", True, True, True)
    agents = out / "agents.yml"
    text = agents.read_text(encoding="utf-8")
    assert old in text
    agents.write_text(text.replace(old, new, 1), encoding="utf-8")
    r = run_python(out, ".kit/harness/scripts/kit_check.py")
    assert r.returncode == 1 and message in r.stderr, r.stdout + r.stderr


def test_real_kit_check_rejects_a_missing_kit_file(fixtures, tmp_path):
    out = render(fixtures, tmp_path / "proj", True, True, True)
    (out / ".kit/memory/framework/AGENTS-BASE.md").unlink()
    r = run_python(out, ".kit/harness/scripts/kit_check.py")
    assert r.returncode == 1 and "missing: .kit/memory/framework/AGENTS-BASE.md" in r.stderr


def test_the_template_has_no_placeholder_text():
    """A REPLACE_ placeholder in a file that gets rendered would break the first CI run of a project."""
    hits = [str(p.relative_to(ROOT)) for p in sorted((ROOT / "skeleton").rglob("*"))
            if p.is_file() and "REPLACE_" in p.read_text(encoding="utf-8")]
    assert not hits, f"placeholder left in: {hits}"


def test_readme_states_the_required_status_for_each_combination():
    text = " ".join((ROOT / "README.md").read_text(encoding="utf-8").split())
    assert "the required status is exactly `ci / ci-ok`" in text
    assert "the required status is exactly `ci-ok`" in text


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
