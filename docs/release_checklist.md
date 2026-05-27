# Release Checklist

1. Confirm the version in `pyterrel/__init__.py` and `pyproject.toml`.
2. Run `python -m compileall pyterrel tests scripts`.
3. Run `pytest -q`.
4. Run `ruff check .` in an environment with development dependencies installed.
5. Run all examples from `docs/getting-started.md`.
6. Build the distribution with `python -m build`.
7. Inspect the source distribution to confirm it contains docs, examples, tests, `LICENSE`, `NOTICE`, and `AGENTS.md`.
8. Confirm no original TERREL/CALPUFF Fortran source or copied implementation details are included.
