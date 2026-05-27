# AGENTS.md

This file defines the reproducible engineering rules for future PyTerrel iterations. Automated agents and human contributors must follow these rules before producing an archive, branch, or pull request.

## 1. Clean-room and licensing rules

1. Keep PyTerrel a clean-room Python implementation.
2. Do not copy historical TERREL source code, comments, tables, generated documentation, sample data, or file headers into this repository.
3. Implement compatibility from public file-format knowledge, user-owned examples, synthetic tests, and independently written algorithms.
4. If external material is added, record its license and provenance in a dedicated notice file before committing it.
5. Keep the repository license-compatible with MIT unless the project owner explicitly changes the license.

## 2. Required files for every deliverable

Every packaged deliverable must include:

- `README.md`
- `LICENSE`
- `.gitignore`
- `AGENTS.md`
- `pyproject.toml`
- `pyterrel/` source package
- `examples/` with at least one legacy and one JSON configuration
- `docs/getting-started.md`
- `docs/setup.md`
- `docs/json_config.md`
- `docs/legacy_io.md`
- `docs/netcdf_cf.md`
- `docs/architecture.md`
- `docs/validation.md`
- `docs/production-readiness.md`
- `docs/release_checklist.md`
- `.github/workflows/ci.yml`
- `SECURITY.md`
- `CONTRIBUTING.md`
- `CHANGELOG.md`
- `tests/`

## 3. Code style and pedagogy

1. Write Python 3.10+ code with type hints.
2. Use small functions with explicit inputs and outputs.
3. Add pedagogical comments explaining each non-obvious line, especially where legacy behavior is normalized.
4. Prefer readable code over compact cleverness.
5. Raise clear exceptions for unsupported formats or ambiguous configuration.
6. Keep optional dependencies isolated so the base installation remains lightweight.

## 4. Configuration compatibility rules

1. Preserve legacy `! KEY = VALUE !` and `* KEY = VALUE *` parsing.
2. Preserve JSON configuration as a first-class option.
3. Maintain support for projected kilometre origins and geographic longitude/latitude origins.
4. Resolve relative paths from the configuration-file directory.
5. Add tests for every new key alias.

## 5. Quality gates

Before delivering a new archive, run:

```bash
python -m compileall pyterrel tests scripts
pytest -q
ruff check .
pyterrel --validate examples/minimal.json
pyterrel examples/minimal.json
pyterrel examples/minimal_latlon.json
pyterrel examples/minimal.inp
```

If `ruff` cannot be installed because the environment has no package-index access, document that limitation in the delivery note and still run `compileall`, `pytest`, validation, and smoke examples.

## 6. Documentation gates

Every feature change must update:

- `README.md` when user-facing behavior changes;
- the relevant file in `docs/`;
- at least one example when a new configuration option is introduced;
- `docs/getting-started.md` if first-run commands change.

## 7. Packaging gates

1. Build archives from a clean project directory only.
2. Exclude caches, virtual environments, generated output files, and historical source archives.
3. Prefer `.zip` for user-requested GitHub-ready source bundles unless another format is requested.
4. Inspect the archive file list before delivery.

## 8. Testing policy for DEM formats

1. Use synthetic generated fixtures for binary readers whenever possible.
2. Do not commit proprietary or license-unclear DEM tiles.
3. Keep tests small enough to run quickly in constrained environments.
4. Test error handling for malformed files.

## 9. Release note template

Each delivery response should state:

- archive filename;
- major user-visible changes;
- tests and checks run;
- checks not run and why;
- known limitations.


## 10. Production readiness rules

1. Keep `pyterrel --validate` working for every supported configuration format.
2. Do not write output files until configuration validation has passed.
3. New unsupported legacy behavior must fail with a clear exception or warning; never silently approximate without documentation.
4. Maintain deterministic outputs so production pipelines can compare files byte-for-byte when inputs are unchanged.
5. Update `CHANGELOG.md` and `docs/release_checklist.md` for every release candidate.
