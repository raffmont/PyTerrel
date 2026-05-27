# Production Readiness

PyTerrel 1.0.0 is prepared for operational use as a clean-room Python terrain preprocessor with the following guarantees.

## Stable interfaces

- Legacy TERREL-style control files remain supported.
- JSON configuration files remain supported.
- Legacy text outputs are deterministic for regression testing.
- NetCDF CF output is optional and fails with a clear installation message when the dependency is unavailable.

## Operational checks

Use validate-only mode before workflow execution:

```bash
pyterrel --validate examples/minimal.json
pyterrel --validate --strict examples/minimal.json
```

The first command reports warnings without failing on absent optional terrain data. The strict command is suitable for production pipelines that require all configured terrain files to exist.

## Release gate

A release candidate must pass:

```bash
python -m compileall pyterrel tests scripts
pytest -q
ruff check .
pyterrel --validate examples/minimal.json
pyterrel examples/minimal.json
pyterrel examples/minimal_latlon.json
pyterrel examples/minimal.inp
```

## Known limitations

PyTerrel is production-ready for the implemented clean-room workflow, JSON/legacy configuration parsing, SRTM HGT input, generic point input, gridded terrain generation, and documented outputs. Some historical TERREL terrain database formats remain explicit extension points and raise clear diagnostics rather than silently producing uncertain results.
