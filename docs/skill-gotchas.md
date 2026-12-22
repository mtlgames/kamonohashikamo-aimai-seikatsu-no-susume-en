# Skill gotchas

One line each: the reference file it belongs in, then the fact.

- setup.md: checking GUI keyboard input with injected keys (`keybd_event`) can be inconclusive: on this desktop `GetAsyncKeyState` never saw an injected key, F15 included. Test injection on its own before blaming the emulator.
- setup.md: `setup_repo.py` on Windows stages `tools/hooks/pre-commit` as mode 100644; `git update-index --chmod=+x` it so Linux clones run the hook.
