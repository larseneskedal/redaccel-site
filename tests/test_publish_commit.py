"""
The publisher commits everything it changed, and nothing it did not.

22 Dec 2026: /privacy/ had gone live without a schema block. The weekly run published an
article, schema_sync completed /privacy/ on the way, the commit left that file behind, and
every run after it stopped at "uncommitted changes". These tests replay that on a copy.
"""
import json
import os
import re
import shutil
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LD = re.compile(r'<script type="application/ld\+json">.*?</script>\n?', re.S)


def _env():
    # inside a git hook GIT_DIR points at the real repo: never let the copy inherit it
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update({"GIT_AUTHOR_NAME": "test", "GIT_AUTHOR_EMAIL": "test@test.invalid",
                "GIT_COMMITTER_NAME": "test", "GIT_COMMITTER_EMAIL": "test@test.invalid",
                "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"})
    return env


def _git(repo, *args):
    return subprocess.run(["git", "-C", str(repo)] + list(args), env=_env(), check=True,
                          capture_output=True, text=True).stdout


@pytest.fixture
def repo(tmp_path):
    """A small copy of the site, clean, with /privacy/ missing its schema block."""
    for d in ("site", "tools", "articles", "answers"):
        shutil.copytree(os.path.join(ROOT, d), str(tmp_path / d),
                        ignore=shutil.ignore_patterns("__pycache__"))
    (tmp_path / ".gitignore").write_text("__pycache__/\n")
    page = tmp_path / "site" / "privacy" / "index.html"
    html = page.read_text(encoding="utf-8")
    page.write_text(LD.sub("", html), encoding="utf-8")
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-q", "-m", "start")

    source = sorted((tmp_path / "articles").glob("*.json"))[0]
    art = json.loads(source.read_text(encoding="utf-8"))
    art.update({"slug": "publisher-test", "keyword": "publisher test"})
    for key in ("date_published", "date_modified", "card_title"):
        art.pop(key, None)
    (tmp_path / "articles" / "publisher-test.json").write_text(json.dumps(art), encoding="utf-8")
    return tmp_path


def _run(repo, **env):
    return subprocess.run([sys.executable, "tools/publish_article.py", "articles/publisher-test.json"],
                          cwd=str(repo), env=dict(_env(), **env), capture_output=True, text=True)


def _publish(repo, **env):
    out = _run(repo, **env)
    assert out.returncode == 0, out.stdout + out.stderr
    return set(_git(repo, "show", "--name-only", "--format=", "HEAD").split())


def test_nothing_is_left_behind(repo):
    committed = _publish(repo)
    assert "articles/publisher-test.json" in committed
    assert "site/blog/publisher-test/index.html" in committed
    assert "site/privacy/index.html" in committed
    assert _git(repo, "status", "--porcelain") == ""


def test_somebody_elses_open_work_is_left_alone(repo):
    other = sorted(p for p in (repo / "site" / "blog").iterdir()
                   if p.is_dir() and p.name != "publisher-test")[0] / "index.html"
    contact, staged = repo / "site" / "contact" / "index.html", repo / "tools" / "_parts.py"
    for page in (contact, other, staged):
        page.write_text(page.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    (repo / "site" / "draft.html").write_text("open work", encoding="utf-8")
    _git(repo, "add", "tools/_parts.py")
    mine = {"site/contact/index.html", "tools/_parts.py", "site/draft.html",
            str(other.relative_to(repo))}
    assert not mine & _publish(repo)
    left = {line[3:] for line in _git(repo, "status", "--porcelain").splitlines()}
    assert left == mine


def test_a_refused_commit_is_not_called_published(repo):
    hook = repo / ".git" / "hooks" / "pre-commit"
    hook.parent.mkdir(exist_ok=True)
    hook.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
    hook.chmod(0o755)
    out = _run(repo)
    assert out.returncode == 1
    assert "NOT COMMITTED" in out.stdout and "published:" not in out.stdout


def test_inside_a_git_hook_the_right_repo_gets_the_commit(repo, tmp_path_factory):
    other = tmp_path_factory.mktemp("other")
    _git(other, "init", "-q")
    assert "articles/publisher-test.json" in _publish(repo, GIT_DIR=str(other / ".git"))
    assert _git(repo, "status", "--porcelain") == ""
