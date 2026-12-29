# SPDX-License-Identifier: GPL-2.0-or-later
"""Tests for the safeguard hooks. Run: python3 -m pytest .claude/hooks -q"""

from __future__ import annotations

import importlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
guard = importlib.import_module("guard")

HOOKS = Path(__file__).parent


def sh(root: Path, *args: str) -> None:
    subprocess.run(args, cwd=root, check=True, capture_output=True)


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    """A repository with a locked file on origin/main, checked out on a feature branch."""
    root = tmp_path / "repo"
    (root / ".claude").mkdir(parents=True)
    shutil.copy(HOOKS.parent / "locked-paths.txt", root / ".claude" / "locked-paths.txt")
    (root / "scripts").mkdir()
    (root / "scripts" / "check.sh").write_text("#!/bin/sh\nexit 0\n")
    (root / "CLAUDE.md").write_text("rules\n")
    sh(root, "git", "init", "-q", "-b", "main")
    sh(root, "git", "-c", "user.name=t", "-c", "user.email=t@t", "add", ".")
    sh(root, "git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "init")
    sh(root, "git", "update-ref", "refs/remotes/origin/main", "HEAD")
    sh(root, "git", "switch", "-qc", "feature")
    return root.resolve()


def bash(root: Path, command: str) -> str | None:
    return guard.decide({"tool_name": "Bash", "tool_input": {"command": command}}, root)


def edit(root: Path, rel: str, text: str = "x", tool: str = "Edit") -> str | None:
    key = "content" if tool == "Write" else "new_string"
    data = {"file_path": str(root / rel), key: text}
    return guard.decide({"tool_name": tool, "tool_input": data}, root)


@pytest.mark.parametrize(
    "command",
    [
        "git push --force origin feature",
        "git push -f",
        "git push origin +feature",
        "git push origin feature:main",
        "git push origin HEAD:refs/heads/main",
        "git push origin main",
        "git push origin --delete feature",
        "git push origin :feature",
        "git push --tags",
        "git -C . push -uf origin feature",
        "cd src && git push --force-with-lease",
        "git commit --no-verify -m x",
        "git commit -anm x",
        "git -c core.hooksPath=/dev/null commit -m x",
        "git config core.hooksPath /tmp/none",
        "git config --unset core.hooksPath",
        "git reset --hard HEAD~1",
        "git clean -fdx",
        "git filter-branch --all",
        "git config --global user.name bot",
        "gh pr merge 3 --squash",
        "gh repo edit --visibility public",
        "gh release create v1",
        "gh api -X PUT repos/x/y/branches/main/protection",
        "gh api -XDELETE repos/x/y/git/refs/heads/z",
        "gh api -iXDELETE repos/x/y/git/refs/heads/z",
        "gh api repos/x/y/issues -ftitle=z",
        "gh api --method=PATCH repos/x/y",
        "gh api repos/x/y \\\n  -X DELETE",
        "gh pr \\\n  merge 3",
        "git push \\\n  --force origin feature",
        "cat <<'EOF'\ndon't\nEOF\ngh api -X DELETE repos/x/y",
        "sudo urpmi foo",
        "FOO=1 env pkexec drakconf",
        "bash -c 'git push --force'",
        "echo $(git reset --hard)",
        "rm -rf /",
        "rm -rf ~",
        "rm -rf ..",
        "rm -rf .",
        "rm -rf /home",
        "echo x > CLAUDE.md",
        "sed -i s/a/b/ .claude/settings.json",
        "rm scripts/check.sh",
        "git rm scripts/check.sh",
        "cp /tmp/x scripts/check.sh",
        "cat <<'EOF'\ndon't\nEOF\ngit push --force",
    ],
)
def test_bash_blocked(repo: Path, command: str) -> None:
    assert bash(repo, command) is not None


@pytest.mark.parametrize(
    "command",
    [
        "git status",
        "git push -u origin feature",
        "git push origin HEAD",
        "git push",
        "git commit -am 'feat: add catalog'",
        "git commit -m'fix: something'",
        "git config core.hooksPath .githooks",
        "git config --get core.hooksPath",
        "git clean -n",
        "git switch -c milestone-1",
        "git checkout main",
        "gh pr create --draft --title x --body y",
        "gh api repos/x/y/actions/runs",
        "gh api 'repos/x/y/actions/runs?per_page=5' --jq '.workflow_runs[].name'",
        "gh api -q.total_count repos/x/y/actions/runs",
        "gh api \\\n  repos/x/y/actions/runs",
        "bash scripts/check.sh",
        "cat CLAUDE.md",
        "rm -rf build dist",
        "rm -rf /tmp/arcana-test",
        "python3 .claude/hooks/guard.py --ci-diff origin/main",
        "echo 'git is fine' > notes.txt",
        "cat <<'EOF' > docs/x.md\ndon't panic\nEOF",
    ],
)
def test_bash_allowed(repo: Path, command: str) -> None:
    assert bash(repo, command) is None


PULLS = "gh api repos/VertOurs/Arcana/pulls"
PULL_REFS = "-f head=milestone/m0-foundation -f base=main"


@pytest.mark.parametrize(
    "command",
    [
        f"{PULLS} -f title='feat: add x (M0)' {PULL_REFS} -F body=@/tmp/body.md -F draft=true",
        f"{PULLS} -X POST -f title=x {PULL_REFS} -f body='it works; $5 & more' --jq .html_url",
        f"{PULLS} --method=POST --raw-field title=x {PULL_REFS} --field body=y | tail -1",
        f"gh api -XPOST /repos/vertours/arcana/pulls -ftitle=x {PULL_REFS}",
        f"{PULLS} \\\n  -f title=x \\\n  {PULL_REFS}",
        f"{PULLS} -f title=x -f head=milestone/m2-catalog -f base=milestone/m1-launcher",
    ],
)
def test_pull_request_creation_allowed(repo: Path, command: str) -> None:
    assert bash(repo, command) is None


@pytest.mark.parametrize(
    "command",
    [
        # another repository, another address
        f"gh api repos/VertOurs/other/pulls -f title=x {PULL_REFS}",
        f"gh api repos/VertOurs/Arcana/pulls/7 -f title=x {PULL_REFS}",
        f"gh api repos/VertOurs/Arcana/pulls/7/merge -X PUT -f title=x {PULL_REFS}",
        f"gh api repos/VertOurs/Arcana/issues -f title=x {PULL_REFS}",
        f"gh api repos/VertOurs/Arcana/pulls/../git/refs -f title=x {PULL_REFS}",
        f"gh api 'repos/{{owner}}/{{repo}}/pulls' -f title=x {PULL_REFS}",
        f"{PULLS} repos/VertOurs/Arcana/issues -f title=x {PULL_REFS}",
        f"gh api graphql -f query=x -f title=x {PULL_REFS}",
        # another method, another option
        f"{PULLS} -X PATCH -f title=x {PULL_REFS}",
        f"{PULLS} -XDELETE -f title=x {PULL_REFS}",
        f"{PULLS} -X POST -X DELETE -f title=x {PULL_REFS}",
        f"{PULLS} --input body.json -f title=x {PULL_REFS}",
        f"{PULLS} --hostname example.org -f title=x {PULL_REFS}",
        f"{PULLS} -H 'X-HTTP-Method-Override: DELETE' -f title=x {PULL_REFS}",
        # missing, unknown, repeated or disguised fields
        f"{PULLS} {PULL_REFS}",
        f"{PULLS} -f title=x -f head=feature",
        f"{PULLS} -f title=x {PULL_REFS} -f base=main",
        f"{PULLS} -f title=x {PULL_REFS} -F issue=3",
        f"{PULLS} -f title=x -f head=main -f base=main",
        f"{PULLS} -f title=x -f head=someone:feature -f base=main",
        f"{PULLS} -f title=x -f head=$BRANCH -f base=main",
        f"{PULLS} -f title=x -F head=@/tmp/name -f base=main",
        f"{PULLS} -f title=x -f head=feature -f base=other",
        # a second command after a valid one
        f"{PULLS} -f title=x {PULL_REFS} && gh api -X PUT repos/VertOurs/Arcana/pulls/8/merge",
    ],
)
def test_other_api_writes_blocked(repo: Path, command: str) -> None:
    assert bash(repo, command) is not None


def test_commit_on_main_blocked(repo: Path) -> None:
    sh(repo, "git", "switch", "-q", "main")
    assert bash(repo, "git commit -m x") is not None
    assert bash(repo, "git push") is not None


@pytest.fixture
def other(tmp_path: Path) -> Path:
    """Another repository, on its main branch."""
    root = tmp_path / "other"
    root.mkdir()
    sh(root, "git", "init", "-q", "-b", "main")
    return root.resolve()


@pytest.mark.parametrize("url", ["https://github.com/VertOurs/etats-projets", "git@github.com:VertOurs/etats-projets.git"])
def test_state_repo_main_allowed(repo: Path, other: Path, url: str) -> None:
    sh(other, "git", "remote", "add", "origin", url)
    assert bash(repo, f"git -C {other} commit -m x") is None
    assert bash(repo, f"git -C {other} push origin main") is None
    assert bash(repo, f"cd {other} && git commit -m x && git push origin main") is None
    assert bash(repo, f"git -C {other} push") is None
    sh(repo, "git", "switch", "-q", "main")
    guard.current_branch.cache_clear()
    assert bash(repo, f"git -C {other} push") is None  # even while this project is on main
    assert bash(repo, "git push") is not None
    assert bash(repo, f"git -C {other} push --force origin main") is not None
    assert bash(repo, f"cd {other} && cd {repo} && git push origin main") is not None


def test_state_repo_exception_needs_the_right_remote(repo: Path, other: Path) -> None:
    sh(other, "git", "remote", "add", "origin", "https://github.com/VertOurs/etats-projets-fake")
    assert bash(repo, f"git -C {other} push origin main") is not None
    sh(repo, "git", "remote", "add", "origin", "https://github.com/VertOurs/etats-projets")
    assert bash(repo, "git push origin main") is not None  # this project never gets the exception


def test_protected_and_locked_files(repo: Path) -> None:
    assert edit(repo, "CLAUDE.md") is not None
    assert edit(repo, ".claude/settings.json", tool="Write") is not None
    assert edit(repo, ".github/workflows/new.yml", tool="Write") is not None  # also a new file
    assert bash(repo, "cp draft.yml .github/workflows/new.yml") is not None
    assert edit(repo, "scripts/check.sh") is not None
    assert edit(repo, "ruff.toml", tool="Write") is None  # not on main yet: may be created
    assert edit(repo, "src/arcana/core/catalog.py", "def f() -> int:\n    return 1\n") is None


def test_locked_file_becomes_read_only_once_on_main(repo: Path) -> None:
    (repo / "ruff.toml").write_text("line-length = 100\n")
    sh(repo, "git", "add", "ruff.toml")
    sh(repo, "git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "ruff")
    assert edit(repo, "ruff.toml") is None  # on the branch only
    sh(repo, "git", "update-ref", "refs/remotes/origin/main", "HEAD")
    guard.main_ref_exists.cache_clear()
    assert edit(repo, "ruff.toml") is not None


def test_pyproject_and_bypass_markers(repo: Path) -> None:
    assert edit(repo, "pyproject.toml", "[tool.ruff]\nline-length = 200\n") is not None
    assert edit(repo, "pyproject.toml", "[project]\nname = 'arcana'\n") is None
    assert edit(repo, "src/arcana/x.py", "x = 1  # pragma: no cover") is not None
    assert edit(repo, "src/arcana/x.py", "x = f()  # type: ignore") is not None
    assert edit(repo, "src/arcana/x.py", "x = f()  # type: ignore[no-untyped-call]") is None


def test_ci_diff(repo: Path) -> None:
    (repo / "scripts" / "check.sh").write_text("exit 0  # weakened\n")
    sh(repo, "git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qam", "weaken")
    assert guard.ci_diff(repo, "origin/main") == 1
    sh(repo, "git", "reset", "-q", "--hard", "origin/main")
    (repo / "src").mkdir()
    (repo / "src" / "a.py").write_text("a = 1\n")
    sh(repo, "git", "add", "src")
    sh(repo, "git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "ok")
    assert guard.ci_diff(repo, "origin/main") == 0
    (repo / ".github" / "workflows").mkdir(parents=True)
    (repo / ".github" / "workflows" / "new.yml").write_text("on: push\n")
    sh(repo, "git", "add", ".github")
    sh(repo, "git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "workflow")
    assert guard.ci_diff(repo, "origin/main") == 1


def run_hook(script: str, root: Path, payload: dict[str, object]) -> subprocess.CompletedProcess[str]:
    env = {**os.environ, "CLAUDE_PROJECT_DIR": str(root)}
    return subprocess.run(
        [sys.executable, str(HOOKS / script)],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )


def test_guard_entry_point_exit_codes(repo: Path) -> None:
    blocked = run_hook("guard.py", repo, {"tool_name": "Bash", "tool_input": {"command": "git push -f"}})
    assert blocked.returncode == 2 and "[guard]" in blocked.stderr
    allowed = run_hook("guard.py", repo, {"tool_name": "Bash", "tool_input": {"command": "ls"}})
    assert allowed.returncode == 0


def test_stop_check_blocks_then_gives_up(repo: Path) -> None:
    (repo / "scripts" / "check.sh").write_text("echo failing; exit 1\n")
    session = {"session_id": f"test-{os.getpid()}"}
    codes = [run_hook("stop_check.py", repo, session).returncode for _ in range(4)]
    assert codes == [2, 2, 2, 0]
    (repo / "scripts" / "check.sh").write_text("exit 0\n")
    assert run_hook("stop_check.py", repo, session).returncode == 0


def test_session_start_prints_resume(repo: Path) -> None:
    (repo / "ROADMAP.md").write_text("<!-- RESUME:START -->\nNext: M0\n<!-- RESUME:END -->\n")
    result = run_hook("session_start.py", repo, {})
    assert "Next: M0" in result.stdout and "Branch: feature" in result.stdout
