# Contributing to PyTerrel

PyTerrel is maintained as a clean-room Python implementation. Contributions must not copy source code, comments, tables, or proprietary implementation details from historical TERREL/CALPUFF Fortran code.

Before opening a pull request, run:

```bash
python -m compileall pyterrel tests scripts
pytest -q
ruff check .
pyterrel --validate examples/minimal.json
pyterrel examples/minimal.json
```

Every user-facing change must include documentation and at least one test. New legacy compatibility behavior must include a small deterministic fixture created independently from public format behavior or synthetic examples.
