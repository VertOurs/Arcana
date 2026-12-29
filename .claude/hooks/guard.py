#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Safeguards for an autonomous Claude Code session.

Two uses:

* PreToolUse hook (default): reads the hook JSON on stdin and exits with
  code 2 (blocking) when a tool call would weaken the project's safeguards.
  The message on stderr is what Claude sees.
* CI check: ``guard.py --ci-diff <base-ref>`` exits with code 1 when the
  current branch changes a protected or locked path, or adds a
  check-bypassing marker under ``src/``.

Protected paths (``.claude/**``, ``CLAUDE.md``, ``.github/**``) can never be
changed by the agent, and it adds no file there. Locked paths (listed in
``.claude/locked-paths.txt``) can be created on a branch, then become read-only
for the agent as soon as they exist on ``origin/main``. Only a human changes
them afterwards.
"""

from __future__ import annotations

import fnmatch
import json
import os
import re
import shlex
import subprocess
import sys
from collections.abc import Iterable, Sequence
from functools import cache
from pathlib import Path

SAFEGUARDS = (".claude/**", "CLAUDE.md", ".github/**")
PROTECTED = (*SAFEGUARDS, ".git/**")
LOCKED_LIST = ".claude/locked-paths.txt"
MAIN_REF = "origin/main"
MAIN_NAMES = {"main", "master"}
# The only other repository whose main branch the agent may commit and push to:
# the private state repository (see "Central state" in CLAUDE.md).
STATE_REPO_URL = re.compile(r"github\.com[:/]VertOurs/etats-projets(\.git)?/?$", re.IGNORECASE)
# The only write allowed through gh api: creating a pull request on this
# repository (gh pr create does not work in Claude Code cloud sessions).
PULLS_ENDPOINT = re.compile(r"/?repos/VertOurs/Arcana/pulls", re.IGNORECASE)
PULL_FIELDS = {"title", "head", "base", "body", "draft"}
PULL_COMMAND = (
    "gh api repos/VertOurs/Arcana/pulls -f title='...' -f head=<your branch> -f base=main "
    "-F body=@<file> [-F draft=true] [--jq .html_url]"
)

SEPARATOR_CHARS = set(";&|()\n")
# A backslash before a line break: the shell joins the two lines.
CONTINUATION = re.compile(r"(?<!\\)((?:\\\\)*)\\\n")
WRAPPERS = {"env", "command", "builtin", "nice", "nohup", "time", "exec", "stdbuf", "ionice", "xargs"}
SHELLS = {"sh", "bash", "zsh", "dash", "ksh"}
PRIVILEGE = {"sudo", "su", "pkexec", "doas", "run0"}
WRITE_COMMANDS = {
    "tee",
    "mv",
    "cp",
    "rm",
    "unlink",
    "shred",
    "truncate",
    "chmod",
    "chown",
    "ln",
    "dd",
    "install",
    "patch",
    "rsync",
}
GIT_WRITE_SUBCOMMANDS = {"rm", "mv", "apply", "checkout", "restore", "am"}
REDIRECTIONS = {">", ">>", ">|", "&>", "&>>", ">&"}
TOOL_CONFIG = re.compile(r"^\s*\[tool\.(ruff|mypy|pytest|coverage|pyright)\b", re.MULTILINE)
BYPASS_MARKERS = re.compile(r"pragma:\s*no\s*cover|#\s*type:\s*ignore(?!\[)|#\s*noqa(?!:)", re.IGNORECASE)
HOOKS_PATH_RAW = re.compile(r"hookspath\s*[=\s]\s*(?!\.githooks\b)[^\s;&|]", re.IGNORECASE)

PROPOSE = "If this change is really needed, describe it in docs/internal/PROPOSALS.md and let VertOurs apply it."


class Blocked(Exception):
    """Raised with the reason shown to Claude."""


# --------------------------------------------------------------------------- paths


def project_root() -> Path:
    return Path(os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()).resolve()


def git(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(root), *args], capture_output=True, text=True, timeout=10, check=False
    )


def matches(rel: str, patterns: Iterable[str]) -> bool:
    for pattern in patterns:
        if pattern.endswith("/**"):
            prefix = pattern[:-3]
            if rel == prefix or rel.startswith(prefix + "/"):
                return True
        elif fnmatch.fnmatchcase(rel, pattern):
            return True
    return False


@cache
def locked_patterns(root: Path) -> tuple[str, ...]:
    try:
        lines = (root / LOCKED_LIST).read_text(encoding="utf-8").splitlines()
    except OSError:
        return ()
    return tuple(line.strip() for line in lines if line.strip() and not line.startswith("#"))


@cache
def main_ref_exists(root: Path) -> bool:
    return git(root, "rev-parse", "--verify", "--quiet", MAIN_REF).returncode == 0


def exists_on(root: Path, ref: str, rel: str) -> bool:
    return git(root, "cat-file", "-e", f"{ref}:{rel}").returncode == 0


def is_locked(root: Path, rel: str) -> bool:
    if not matches(rel, locked_patterns(root)):
        return False
    if main_ref_exists(root):
        return exists_on(root, MAIN_REF, rel)
    return (root / rel).exists()


def relative(root: Path, raw: str, cwd: Path | None = None) -> str | None:
    """Project-relative POSIX path, or None when the path is outside the project."""
    if not raw or raw.startswith("-"):
        return None
    try:
        path = Path(raw).expanduser()
        if not path.is_absolute():
            path = (cwd or root) / path
        return path.resolve().relative_to(root).as_posix()
    except (ValueError, OSError, RuntimeError):
        return None


def protection_reason(root: Path, rel: str) -> str | None:
    if matches(rel, PROTECTED):
        return f"{rel} is a protected safeguard file: the agent never changes it. {PROPOSE}"
    if is_locked(root, rel):
        return f"{rel} is a locked control file (it already exists on main). {PROPOSE}"
    return None


# --------------------------------------------------------------------------- file tools


def check_file_tool(root: Path, tool: str, data: dict[str, object]) -> None:
    raw = str(data.get("file_path") or data.get("notebook_path") or "")
    rel = relative(root, raw)
    if rel is None:
        return
    reason = protection_reason(root, rel)
    if reason:
        raise Blocked(reason)
    text = new_text(data)
    if rel == "pyproject.toml" and TOOL_CONFIG.search(text):
        raise Blocked(
            "Tool settings (ruff, mypy, pyright, pytest, coverage) must live in their own "
            "files (ruff.toml, mypy.ini, pytest.ini, .coveragerc), not in pyproject.toml, "
            "so they can be locked."
        )
    if rel.startswith("src/") and BYPASS_MARKERS.search(text):
        raise Blocked(
            f"{tool} on {rel} adds a check-bypassing marker (pragma: no cover, bare "
            "'# type: ignore' or bare '# noqa'). Fix the code instead, or use a specific "
            "code like '# type: ignore[attr-defined]' with a comment explaining why."
        )


def new_text(data: dict[str, object]) -> str:
    parts = [str(data.get(key) or "") for key in ("content", "new_string", "new_source")]
    edits = data.get("edits")
    if isinstance(edits, list):
        parts.extend(str(edit.get("new_string") or "") for edit in edits if isinstance(edit, dict))
    return "\n".join(parts)


# --------------------------------------------------------------------------- bash


def tokenize(command: str) -> list[str] | None:
    lexer = shlex.shlex(command, posix=True, punctuation_chars="();<>|&\n")
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    try:
        return list(lexer)
    except ValueError:
        return None


def segments(tokens: Sequence[str]) -> list[list[str]]:
    result: list[list[str]] = [[]]
    for token in tokens:
        if token and set(token) <= SEPARATOR_CHARS:
            result.append([])
        elif token != "$":
            result[-1].append(token)
    return [segment for segment in result if segment]


def unwrap(segment: list[str]) -> list[str]:
    """Drop leading VAR=value assignments and wrapper commands such as env or nice."""
    tokens = list(segment)
    while tokens:
        head = tokens[0]
        if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*=.*", head):
            tokens.pop(0)
        elif os.path.basename(head) in WRAPPERS:
            tokens.pop(0)
            while tokens and tokens[0].startswith("-"):
                tokens.pop(0)
        elif os.path.basename(head) == "timeout":
            tokens.pop(0)
            while tokens and tokens[0].startswith("-"):
                tokens.pop(0)
            if tokens:
                tokens.pop(0)
        else:
            break
    return tokens


def short_flags(token: str, with_value: str = "") -> set[str]:
    """Letters of a short option cluster such as -am, stopping at an option that takes a value."""
    if not token.startswith("-") or token.startswith("--") or len(token) < 2:
        return set()
    letters: set[str] = set()
    for char in token[1:]:
        letters.add(char)
        if char in with_value:
            break
    return letters


def check_bash(root: Path, command: str, depth: int = 0) -> None:
    command = CONTINUATION.sub(r"\1", command)
    if "--no-verify" in command:
        raise Blocked("Never bypass git hooks (--no-verify). Fix what the hook reports instead.")
    if HOOKS_PATH_RAW.search(command):
        raise Blocked("core.hooksPath may only be set to .githooks.")
    tokens = tokenize(command)
    if tokens is None:
        check_raw(command)
        return
    cwd = root
    for segment in segments(tokens):
        cwd = check_segment(root, unwrap(segment), depth, cwd)


def check_raw(command: str) -> None:
    """Fallback for commands shlex cannot parse (heredocs with apostrophes, for instance)."""
    patterns = {
        r"\bgit\b[^\n]*\bpush\b[^\n]*(\s--force|\s-f\b|\s\+)": "force push",
        r"\bgit\b[^\n]*\breset\b[^\n]*--hard": "git reset --hard",
        r"(^|[\s;&|(])(sudo|pkexec|doas|run0)\s": "privilege escalation",
        r"\bgh\s+pr\s+merge\b": "merging a pull request",
        r"\bgh\s+api\b[^\n]*\s(-i?[XfF]|--(method|field|raw-field|input)\b)": "gh api write",
    }
    for pattern, label in patterns.items():
        if re.search(pattern, command):
            raise Blocked(f"Blocked ({label}). For file content, use the Write tool instead of a heredoc.")


def check_segment(root: Path, tokens: list[str], depth: int, cwd: Path) -> Path:
    """Check one command; return the working directory for the next one (follows cd)."""
    if not tokens:
        return cwd
    if os.path.basename(tokens[0]) == "cd":
        target = tokens[1] if len(tokens) > 1 else "~"
        return (cwd / Path(target).expanduser()).resolve()
    name = os.path.basename(tokens[0])
    args = tokens[1:]
    if name in PRIVILEGE:
        raise Blocked(f"{name} is not allowed: the agent never acts as root on VertOurs's machines.")
    if name in SHELLS and "-c" in args and depth < 3:
        index = args.index("-c")
        if index + 1 < len(args):
            check_bash(root, args[index + 1], depth + 1)
    check_writes(root, name, args)
    if name == "git":
        check_git(root, args, cwd)
    elif name == "gh":
        check_gh(args)
    elif name == "rm":
        check_rm(root, args)
    return cwd


def check_writes(root: Path, name: str, args: list[str]) -> None:
    targets: list[str] = []
    for index, token in enumerate(args):
        if token in REDIRECTIONS and index + 1 < len(args):
            targets.append(args[index + 1])
    writing = name in WRITE_COMMANDS
    if name == "sed" and any(t.startswith("--in-place") or "i" in short_flags(t, "ef") for t in args):
        writing = True
    if name == "perl" and any("i" in short_flags(t, "eE") for t in args):
        writing = True
    if name == "git" and git_subcommand(args)[0] in GIT_WRITE_SUBCOMMANDS:
        writing = True
    if writing:
        targets.extend(args)
    for token in targets:
        rel = relative(root, token)
        if rel is None:
            continue
        reason = protection_reason(root, rel)
        if reason:
            raise Blocked(reason)


def git_subcommand(args: list[str]) -> tuple[str, list[str]]:
    index = 0
    while index < len(args) and args[index].startswith("-"):
        if args[index] in {"-C", "-c", "--git-dir", "--work-tree", "--namespace"}:
            index += 1
        index += 1
    if index >= len(args):
        return "", []
    return args[index], args[index + 1 :]


@cache
def current_branch(root: Path) -> str:
    return git(root, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()


def git_dir(args: list[str], cwd: Path) -> Path:
    """Directory a git command runs in: the last -C option, else the current directory."""
    directory = cwd
    index = 0
    while index < len(args) and args[index].startswith("-"):
        if args[index] == "-C" and index + 1 < len(args):
            directory = (directory / Path(args[index + 1]).expanduser()).resolve()
        if args[index] in {"-C", "-c", "--git-dir", "--work-tree", "--namespace"}:
            index += 1
        index += 1
    return directory


def top_level(directory: Path) -> str:
    return git(directory, "rev-parse", "--show-toplevel").stdout.strip()


def is_state_repo(root: Path, directory: Path, remote: str = "origin") -> bool:
    """True when directory is a clone of the state repository, outside this project."""
    here = top_level(directory)
    if not here or here == top_level(root):
        return False
    url = remote if "/" in remote else git(directory, "remote", "get-url", remote).stdout.strip()
    return bool(STATE_REPO_URL.search(url))


def check_git(root: Path, args: list[str], cwd: Path | None = None) -> None:
    sub, rest = git_subcommand(args)
    directory = git_dir(args, cwd or root)
    if any("hookspath" in token.lower() for token in args):
        check_hooks_path(sub, rest)
    if sub == "commit":
        if current_branch(root) in MAIN_NAMES and not is_state_repo(root, directory):
            raise Blocked("Never commit on main: create a branch first (git switch -c <name>).")
        if any("n" in short_flags(token, "mFCct") for token in rest):
            raise Blocked("git commit -n skips the hooks. Fix what the hook reports instead.")
    elif sub == "push":
        check_push(root, rest, directory)
    elif sub == "reset" and "--hard" in rest:
        raise Blocked("git reset --hard can destroy work. Use git stash or a new branch instead.")
    elif sub == "clean" and not ({"-n", "--dry-run"} & set(rest)):
        raise Blocked("git clean deletes untracked files. Only 'git clean -n' (dry run) is allowed.")
    elif sub in {"filter-branch", "filter-repo", "update-ref", "replace"}:
        raise Blocked(f"git {sub} rewrites history: not allowed.")
    elif sub == "reflog" and rest[:1] and rest[0] in {"expire", "delete"}:
        raise Blocked("Rewriting the reflog is not allowed.")
    elif sub == "config":
        check_git_config(rest)
    elif sub == "branch":
        if ({"-D", "-d", "--delete", "-m", "-M", "--move"} & set(rest)) and (MAIN_NAMES & set(rest)):
            raise Blocked("The main branch cannot be deleted or renamed.")


def check_hooks_path(sub: str, rest: list[str]) -> None:
    values = [t for t in rest if not t.startswith("-")]
    reading = sub == "config" and (len(values) == 1 or "--get" in rest)
    setting_githooks = sub == "config" and len(values) == 2 and values[1] == ".githooks"
    if not (reading or setting_githooks) or "--unset" in rest:
        raise Blocked("core.hooksPath may only be set to .githooks.")


def check_git_config(rest: list[str]) -> None:
    if {"--global", "--system"} & set(rest):
        raise Blocked("Global or system git configuration is off limits.")
    if any(token.lower().startswith(("user.name", "user.email")) for token in rest):
        values = [t for t in rest if not t.startswith("-")]
        if len(values) > 1:
            raise Blocked("The git identity is set by the environment: do not change it.")


def check_push(root: Path, rest: list[str], directory: Path | None = None) -> None:
    forbidden = {
        "--force",
        "--force-with-lease",
        "--force-if-includes",
        "--mirror",
        "--all",
        "--delete",
        "--tags",
        "--follow-tags",
        "--prune",
    }
    positional: list[str] = []
    skip = False
    for token in rest:
        if skip:
            skip = False
            continue
        if token in {"-o", "--push-option", "--repo", "--receive-pack", "--exec"}:
            skip = True
            continue
        if token.split("=", 1)[0] in forbidden:
            raise Blocked(f"git push {token} is not allowed (history and remote stay intact).")
        if {"f", "d"} & short_flags(token):
            raise Blocked("Force or delete pushes are not allowed.")
        if not token.startswith("-"):
            positional.append(token)
    remote = positional[0] if positional else "origin"
    state_repo = directory is not None and is_state_repo(root, directory, remote)
    on_main = current_branch(root) in MAIN_NAMES and not state_repo
    refspecs = positional[1:]
    if not refspecs and on_main:
        raise Blocked("You are on main: push your own branch instead. VertOurs merges into main.")
    for spec in refspecs:
        target = spec.split(":", 1)[-1]
        target = target.removeprefix("refs/heads/")
        if spec.startswith(("+", ":")) or spec.startswith("refs/tags/") or target.startswith("refs/tags/"):
            raise Blocked(f"git push {spec}: force, delete and tag pushes are not allowed.")
        if (target in MAIN_NAMES and not state_repo) or (spec == "HEAD" and on_main):
            raise Blocked("Never push to main: push your branch and open a pull request.")


def check_gh(args: list[str]) -> None:
    group = args[0] if args else ""
    action = args[1] if len(args) > 1 else ""
    denied = {
        ("pr", "merge"),
        ("repo", "delete"),
        ("repo", "edit"),
        ("repo", "rename"),
        ("repo", "archive"),
        ("repo", "create"),
        ("issue", "delete"),
        ("workflow", "disable"),
        ("workflow", "enable"),
    }
    if (group, action) in denied or group in {"release", "secret", "variable", "ruleset", "auth"}:
        raise Blocked(f"gh {group} {action} is VertOurs's call, not the agent's.")
    if group == "api":
        if any(is_api_write(token) for token in args[1:]):
            problem = pull_creation_problem(args[1:])
            if problem:
                raise Blocked(
                    "gh api is read-only for the agent, except to create a pull request on this "
                    f"repository, written exactly like this: {PULL_COMMAND}. Here: {problem}."
                )


def is_api_write(token: str) -> bool:
    """True for an option of gh api that changes the method or sends data (-X PUT, -XPUT, -ftitle=x)."""
    if token.split("=", 1)[0] in {"--method", "--field", "--raw-field", "--input"}:
        return True
    return bool({"X", "f", "F"} & short_flags(token, "XfFHpqt"))


def pull_creation_problem(args: list[str]) -> str | None:
    """Why these gh api arguments are not the plain creation of a pull request here (None if they are)."""
    endpoints: list[str] = []
    fields: dict[str, str] = {}
    tokens = iter(args)
    for token in tokens:
        if token.startswith("--"):
            option, _, value = token.partition("=")
        elif token.startswith("-"):
            option, value = token[:2], token[2:]
        else:
            endpoints.append(token)
            continue
        value = value or next(tokens, "")
        if option in {"-X", "--method"}:
            if value != "POST":
                return f"method {value or 'missing'}"
        elif option in {"-f", "-F", "--field", "--raw-field"}:
            name, _, content = value.partition("=")
            if name not in PULL_FIELDS or name in fields:
                return f"field {name or 'missing'} is unknown or repeated"
            fields[name] = content
        elif option not in {"-q", "--jq"}:
            return f"option {option}"
    if len(endpoints) != 1 or not PULLS_ENDPOINT.fullmatch(endpoints[0]):
        return "the address must be repos/VertOurs/Arcana/pulls, with nothing else around it"
    if not fields.get("title"):
        return "field title is missing"
    head, base = fields.get("head", ""), fields.get("base", "")
    if not re.fullmatch(r"[\w./-]+", head) or head in MAIN_NAMES:
        return "head must be the plain name of your branch"
    if not re.fullmatch(r"main|milestone/[\w.-]+", base):
        return "base must be main or a milestone/ branch"
    return None


def check_rm(root: Path, args: list[str]) -> None:
    recursive = any(t in {"--recursive"} or {"r", "R"} & short_flags(t) for t in args)
    if "--no-preserve-root" in args:
        raise Blocked("rm --no-preserve-root is not allowed.")
    if not recursive:
        return
    for token in args:
        if token.startswith("-"):
            continue
        broad = token in {"/", "/*", "*", ".", "./", "..", "~"}
        if broad or token.startswith(("~", "$HOME", "${HOME", "../")):
            raise Blocked(f"rm -r {token} is too broad. Delete specific paths inside the project.")
        if token.startswith("/"):
            path = Path(token).resolve()
            inside = path == root or root in path.parents
            if path == root or not (inside or path.parts[1:2] == ("tmp",)):
                raise Blocked(f"rm -r {token}: only paths inside the project or /tmp may be deleted.")


# --------------------------------------------------------------------------- CI mode


def ci_diff(root: Path, base: str) -> int:
    changed = git(root, "diff", "--name-only", f"{base}...HEAD")
    if changed.returncode != 0:
        print(f"guard: cannot diff against {base}: {changed.stderr.strip()}", file=sys.stderr)
        return 1
    problems: list[str] = []
    for rel in filter(None, changed.stdout.splitlines()):
        if matches(rel, SAFEGUARDS):
            problems.append(f"protected file changed: {rel}")
        elif matches(rel, locked_patterns(root)) and exists_on(root, base, rel):
            problems.append(f"locked file changed: {rel}")
    added = git(root, "diff", "-U0", f"{base}...HEAD", "--", "src/").stdout.splitlines()
    for line in added:
        if line.startswith("+") and not line.startswith("+++") and BYPASS_MARKERS.search(line):
            problems.append(f"check-bypassing marker added: {line[1:].strip()}")
    for problem in problems:
        print(f"guard: {problem}", file=sys.stderr)
    if problems:
        print("guard: these changes need VertOurs (admin merge, or a commit by VertOurs).", file=sys.stderr)
        return 1
    print("guard: no protected, locked or bypass changes.")
    return 0


# --------------------------------------------------------------------------- entry point


def decide(payload: dict[str, object], root: Path) -> str | None:
    """Reason to block the tool call, or None to let the normal permission flow apply."""
    tool = str(payload.get("tool_name") or "")
    data = payload.get("tool_input")
    if not isinstance(data, dict):
        return None
    try:
        if tool == "Bash":
            check_bash(root, str(data.get("command") or ""))
        elif tool in {"Write", "Edit", "MultiEdit", "NotebookEdit"}:
            check_file_tool(root, tool, data)
    except Blocked as blocked:
        return str(blocked)
    return None


def main(argv: Sequence[str]) -> int:
    root = project_root()
    if len(argv) == 3 and argv[1] == "--ci-diff":
        return ci_diff(root, argv[2])
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError:
        return 0
    if not isinstance(payload, dict):
        return 0
    reason = decide(payload, root)
    if reason:
        print(f"[guard] {reason}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
