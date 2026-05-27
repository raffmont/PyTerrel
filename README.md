# PyTerrel

PyTerrel is a clean-room Python 3 terrain-elevation preprocessor inspired by the TERREL workflow and file interface. It is designed for GitHub hosting, reproducible scientific runs, and gradual extension toward additional DEM formats without copying or redistributing legacy source code.

The repository contains only newly written Python, documentation, tests, and examples. It does **not** contain Fortran source, translated Fortran blocks, copied comments, or bundled proprietary terrain data from any historical TERREL distribution.

## Production status

PyTerrel 1.0.0 is packaged as a production-ready clean-room implementation for the currently implemented workflow: legacy/JSON configuration, deterministic gridded terrain outputs, optional NetCDF CF output, SRTM HGT input, generic terrain points, and documented validation. Historical terrain formats not yet implemented fail explicitly instead of producing silent approximate results.

Use pre-flight validation in automated pipelines:

```bash
pyterrel --validate examples/minimal.json
pyterrel --validate --strict examples/minimal.json
```

## Features

- Reads legacy TERREL/CALPUFF-style control files using `! KEY = VALUE !` and `* KEY = VALUE *` records.
- Reads modern JSON configuration files for reproducible automated workflows.
- Supports grid origins either as projected kilometres (`xorigkm`, `yorigkm`) or as geographic coordinates (`longitude`, `latitude`).
- Writes legacy-compatible ASCII outputs: main terrain table, list file, Surfer-style grid, Python save file, and optional XY receptor elevations.
- Reads SRTM `.hgt` files and simple generic `x y z` / `lon lat z` terrain files.
- Optionally writes CF-oriented NetCDF files when the `netcdf` extra is installed.
- Includes tests, examples, documentation, and agent instructions for quality-controlled future development.

## Quick start

```bash
python -m venv .venv
. .venv/bin/activate
pip install -e .
pyterrel examples/minimal.json
```

The command writes output files next to the configuration file. See [`docs/getting-started.md`](docs/getting-started.md) for a complete verified walkthrough.

## Optional NetCDF support

```bash
pip install -e '.[netcdf]'
pyterrel examples/minimal_netcdf.json
# or
pyterrel examples/minimal.json --netcdf examples/minimal.nc
```

## Legacy control-file run

```bash
pyterrel examples/minimal.inp
```

Existing configuration keys such as `OUTFIL`, `LSTFIL`, `PLTFIL`, `SAVEFIL`, `XYINP`, `XYOUT`, `LCFILES`, `PMAP`, `IUTMZN`, `XORIGKM`, `YORIGKM`, `DGRIDKM`, `NX`, and `NY` are honored where implemented.

## JSON run with longitude/latitude origin

```bash
pyterrel examples/minimal_latlon.json
```

Example grid section:

```json
{
  "projection": {"pmap": "UTM", "iutmzn": 33, "utmhem": "N", "datum": "WGS-84"},
  "grid": {
    "origin": {"longitude": 14.25, "latitude": 40.85},
    "dgridkm": 1.0,
    "nx": 5,
    "ny": 4
  }
}
```

PyTerrel projects the geographic lower-left origin into the configured CRS and then creates the kilometre grid used by legacy output files.

## Production checks

```bash
pyterrel --validate examples/minimal.json
pyterrel examples/minimal.json
pyterrel examples/minimal_latlon.json
pyterrel examples/minimal.inp
```

## Development checks

```bash
pip install -e '.[dev,netcdf]'
pytest -q
ruff check .
python -m compileall pyterrel tests
```

The test suite includes both legacy and JSON examples. The optional `ruff` dependency is part of the development extra and is required by `AGENTS.md` for future contributions.

## Documentation

- [`docs/getting-started.md`](docs/getting-started.md): verified first run from a fresh checkout.
- [`docs/setup.md`](docs/setup.md): installation and editable development setup.
- [`docs/json_config.md`](docs/json_config.md): JSON schema, aliases, and examples.
- [`docs/legacy_io.md`](docs/legacy_io.md): supported legacy input/output behavior.
- [`docs/netcdf_cf.md`](docs/netcdf_cf.md): optional NetCDF CF output.
- [`docs/architecture.md`](docs/architecture.md): module map and extension points.
- [`docs/validation.md`](docs/validation.md): tests and quality checks.
- [`docs/production-readiness.md`](docs/production-readiness.md): operational checks and release gates.
- [`docs/release_checklist.md`](docs/release_checklist.md): step-by-step release checklist.
- [`docs/migration_notes.md`](docs/migration_notes.md): clean-room migration policy and staged roadmap.

## License and clean-room status

PyTerrel is released under the MIT License. The project is an independently authored Python implementation of a compatible workflow interface. Do not copy code, comments, tables, or generated text from historical TERREL source distributions into this repository unless the license allows it and the provenance is documented in a separate notice.
