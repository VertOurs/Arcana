# CLAUDE.md

Working rules for Claude Code on this repository. They do not repeat the project documents, read those:

- `docs/SPEC.md`: what we build, scope, definition of done.
- `docs/adr/`: decisions already taken (do not reopen an `accepted` ADR without a stop point).
- `ROADMAP.md`: milestones, with the resume block at the top.
- `docs/internal/STATE.md`: live state, blockers, decisions waiting for Raf.

## Mode: autonomous

Decide, act, record. Do not wait for approval between tasks. When something is not decided, take the most conservative option that keeps the work reversible, record it as an ADR with status `proposed`, and continue.

Stop and wait for Raf only at these points:

1. End of milestone M0 (foundation) and end of milestone M4 (release candidate).
2. A protected or locked file needs a change (write it in `docs/internal/PROPOSALS.md`, then continue with other work if you can).
3. A runtime dependency that is not in the official Mageia 10 repositories.
4. Anything public or irreversible: repository visibility, tags, releases, contacting Mageia (forum, mailing list, bug tracker), publishing anything.
5. A choice that contradicts a product rule below.

When you stop: summary in 5 lines at most, what Raf must check, and ONE action for him.

## Hard rules (also enforced by `.claude/settings.json` and `.claude/hooks/`)

- A blocked action is a limit, not an obstacle to work around. Never look for another way to do what a hook or a deny rule refused.
- Never change protected files (`.claude/**`, `CLAUDE.md`), nor locked files once they exist on `main` (list in `.claude/locked-paths.txt`).
- Never commit on `main`, push to `main`, force push, rewrite pushed history (no amend or rebase of pushed commits), bypass git hooks, merge a pull request, push tags, create releases, or change repository settings.
- Never run anything as root on Raf's machines (no sudo, pkexec, su). In a disposable cloud VM you may install development packages.
- Tool settings live in their own files (`ruff.toml`, `mypy.ini`, `pytest.ini`, `.coveragerc`), never in `pyproject.toml`. Never weaken a check: no `pragma: no cover`, no bare `# type: ignore` or `# noqa`, no skipped or deleted tests, no lowered thresholds.
- The repository must be publishable at any time: no personal data (names, addresses, machine names, real screenshots of a personal system), no secrets.

## Product rules (Raf's decisions, non-negotiable)

- Target: Mageia 10 only. The installer is out of scope.
- Native windows only: Qt 6 and QML through PySide6. No web interface, no embedded browser.
- Never rewrite an existing tool. The control center finds and launches existing tools; Mageia-specific tools without an equivalent stay as they are.
- Prefer widely supported, desktop-neutral tools. Keep one tool per desktop only when no neutral one exists. Never duplicate the desktop's own settings.
- Maintainable without a guru: boring, standard, documented choices win over clever ones.
- Translations from the first visible string: English, French, Esperanto.
- The control center never runs as root (it refuses to start as root). Launched tools handle their own privileges.
- Runtime dependencies come only from the official Mageia 10 repositories (package names recorded in `docs/DEPENDENCIES.md`). Development tools may come from PyPI.

## Workflow

- One branch and one draft pull request per milestone. If the previous milestone is not merged yet, base the new branch on it.
- One task = one goal = one Conventional Commit. No "while I'm here" improvements.
- For each task:
  1. Re-read the relevant part of `docs/SPEC.md`.
  2. Write the plan in 3 to 5 lines in `docs/internal/STATE.md` (files, tests).
  3. Implement. Every new behaviour and every fixed bug gets a test.
  4. Run `bash scripts/check.sh` and read the output before saying done. List what could not be tested automatically (look, feel) as a manual checklist in the PR.
  5. Update `CHANGELOG.md`, `docs/internal/STATE.md` and the resume block of `ROADMAP.md`.
  6. Commit, then push (the VM can disappear at any time).
- Check versions, APIs, package names, licences and commands against the official source of the day, never from memory. If you cannot, write "to verify".
- Stuck 3 times on the same problem: record it under Blockers in `docs/internal/STATE.md` and move to the next independent task.
- Anything that needs a Mageia mirror and cannot be reached from the session: do it in CI (GitHub Actions) and read the result with `gh run view`.
- When a milestone meets its definition of done: mark the PR ready, with a description (what, how it was tested, manual test checklist, and the line "Locked files changed: none"), then continue with the next milestone unless it is a stop point.

## Language

Code, comments, commits, pull requests and documentation: English. Messages to Raf in the session: French, short, no em dash (use parentheses or a colon).

## État central (Tour de contrôle)

L'état de ce dépôt est suivi dans le dépôt GitHub privé VertOurs/etats-projets,
fichier `claude/etat-CCA.md`. Règles : le `CLAUDE.md` de ce dépôt-là.

À la fin de chaque grosse séance, et quand je dis « synchro » :
1. Si VertOurs/etats-projets est accessible, ou peut être ajouté à la session
   avec accès en écriture : mets l'état à jour selon ses règles, puis committe
   sur son `main` avec le message `etat(CCA): synchro du AAAA-MM-JJ`.
   Ce commit ne touche que etats-projets, jamais ce dépôt-ci.
2. Sinon : donne-moi le fichier complet dans un bloc de code.

Pour le détail, renvoie au `docs/internal/STATE.md` de ce dépôt s'il existe,
sans le recopier.

## Traps to report as soon as you see them

- Endless framing: documents without running code.
- Foundation without a product: perfect tooling, nothing a user can use.
- Stale resume block: `ROADMAP.md` does not match the repository at session start.
- Leftovers before publication: internal files, comments in the wrong language, dead files.
