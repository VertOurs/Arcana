# ADR 0005: Autonomous development with safeguards

Status: accepted (VertOurs, December 2026)

## Context

VertOurs delegates the construction to Claude Code working on its own, while keeping control of what reaches `main`.

## Decision

- Claude Code works on milestone branches and opens pull requests. VertOurs alone merges into `main`.
- Rules for the agent: `CLAUDE.md` (protected).
- Protected files, that the agent never changes and never adds: `.claude/**`, `CLAUDE.md` and, since 2026-12-29, `.github/**`.
- Enforcement: deny rules in `.claude/settings.json` and three hooks in `.claude/hooks/`:
  - `guard.py` (PreToolUse) blocks force pushes, pushes and commits on `main`, hook bypasses, history rewrites, root commands, PR merges and changes to protected or locked files;
  - `stop_check.py` (Stop) refuses to end a turn while `scripts/check.sh` is red (at most 3 times in a row);
  - `session_start.py` (SessionStart) puts the resume block in context.
- Locked files (`.claude/locked-paths.txt`) are created by the agent during milestone M0 and become read-only for it once they are on `main`.
- CI runs `python3 .claude/hooks/guard.py --ci-diff origin/main`, which fails when a branch changes a protected or locked file or adds a check-bypassing marker.
- Stop points are listed in `CLAUDE.md`.

## Consequences

- Hooks are a strong safety net, not a security boundary (a script can still write a file). The final guarantees are CI and VertOurs's review of each milestone PR.
- On GitHub Free, branch protection exists only for public repositories. While the repository is private, the safeguards above are the protection. Once it is public, the rules of `main` ask for a pull request, signed commits, a squash merge and the CI job `test`.
- VertOurs alone changes protected files (admin merge of a pull request, the only exception to the rules of `main`).
