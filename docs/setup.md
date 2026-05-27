# Setup

PyTerrel requires Python 3.10 or newer.

## User installation

```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
pip install -e .
```

## Optional NetCDF support

```bash
pip install -e '.[netcdf]'
```

This installs `xarray` and `netCDF4`, which are used only when NetCDF output is requested.

## Developer installation

```bash
pip install -e '.[dev,netcdf]'
pytest -q
ruff check .
python -m compileall pyterrel tests
```

## First run

Use the getting-started guide:

```bash
pyterrel examples/minimal.json
```

See `docs/getting-started.md` for expected output and cleanup commands.
