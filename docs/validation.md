# Validation

Validation combines automated tests, smoke runs, static checks, and clean-room review.

## Automated tests

```bash
pytest -q
```

The packaged project is expected to report:

```text
6 passed
```

## Smoke runs

```bash
pyterrel examples/minimal.json
pyterrel examples/minimal_latlon.json
pyterrel examples/minimal.inp
```

Optional NetCDF smoke run:

```bash
pip install -e '.[netcdf]'
pyterrel examples/minimal_netcdf.json
```

## Static checks

```bash
ruff check .
python -m compileall pyterrel tests
```

## Clean-room review checklist

Before release, confirm that:

- no historical source files are included in the repository or archive;
- no copied fixed-format comments or tables are present;
- examples are synthetic or clearly redistributable;
- every new behavior is covered by tests;
- documentation explains limitations honestly.
