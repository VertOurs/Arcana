# Proposals for protected or locked files (internal, remove before publication)

The agent writes here what it cannot change itself. Raf decides.

## 1. Let the agent open pull requests from a cloud session (2026-12-23)

- File: `.claude/hooks/guard.py` (protected).
- Problem: in Claude Code cloud sessions, `gh pr create` fails (GitHub GraphQL is not available there, HTTP 403). The only other command, `gh api repos/VertOurs/ccm/pulls` with fields, is refused by the guard, which keeps `gh api` read-only. So the agent can push a branch but cannot open its pull request, while `CLAUDE.md` asks for one draft pull request per milestone.
- Proposal: allow one write only, the creation of a pull request on this repository (`POST repos/VertOurs/ccm/pulls`), with tests in `.claude/hooks/test_hooks.py`. Every other `gh api` write stays refused. Marking a pull request ready and editing its description would need the same decision.
- Until then: Raf opens the pull request from the pushed branch.
