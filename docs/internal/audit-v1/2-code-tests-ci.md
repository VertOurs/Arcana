# Audit V1, review 2/4: code, tests, CI and maintainability

Status: in progress

- Axis: code, tests, CI and maintainability
- Commit examined: `30f01f7a028f29c21102b61cd3cc8426f63634fd` (`origin/main`)
- Date: 2026-12-29

Progress (for a resumed session):

- [x] Step 0: fetch, marker of pull request 10 found, branch created
- [x] Documents read, `scripts/dev-setup.sh` run (needs the gettext tools first)
- [x] 2.1 `src/arcana/` read line by line (experiments on edge cases still to run)
- [ ] 2.2 mutation trial (10 breaks)
- [ ] 2.3 tests and coverage
- [ ] 2.4 acceptance tool
- [ ] 2.5 SystemdGenie SIGSEGV
- [x] 2.6 CI history read (see the notes below)
- [ ] 2.7 maintainability trial
- [ ] 2.8 newer PySide6, Qt, Kirigami, Python
- [ ] 2.9 removal of `docs/internal/`
- [ ] Counter-review

Notes kept for a resumed session (not the final findings):

- `scripts/check.sh` at `30f01f7`, cloud session without Kirigami: all checks passed, 578 tests passed, 112 skipped, 1 min 50 s.
- Full suite in a `mageia:10` container (packages of `packaging/ci/mageia-packages.txt`, installed on 2026-12-29 about 18:10 UTC): 676 passed, 14 errors, 9 min 41 s. The 14 errors are the fixture `plasma` of `tests/ui/test_window.py:55`: kguiaddons is now installed, because `qqc2-breeze-style-6.5.5-1.1.mga10` (Mageia 10 updates) requires it. Same result as the CI run 75 on `main` (`30f01f7`, job `mageia` failed). With kguiaddons removed by hand in the container, the 14 tests pass.
- CI history (80 runs): jobs `check` about 2.5 min, `mageia` 14 to 17.5 min, `test` 3 s; no re-run; failures: run 46 (guard of the locked files, on purpose) and run 75 (above).
- Mutation trial, Python part done: 27 breaks, 25 caught by the fast tests; not caught: the write of `settings.json` made non atomic, the icon of the window removed (container run pending), a repeated group in a KDE file.
- Mutation trial, QML part: running in the container.
