# Getting started with PyTerrel

This document is a complete first-run recipe. It uses only files included in this repository, so it should work from a fresh clone without downloading terrain data.

## 1. Create an isolated Python environment

```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
```

On Windows PowerShell, activate with:

```powershell
.venv\Scripts\Activate.ps1
```

## 2. Install PyTerrel

Install the package in editable mode:

```bash
pip install -e .
```

For optional NetCDF CF output, install the NetCDF extra:

```bash
pip install -e '.[netcdf]'
```

For development checks, install all extras:

```bash
pip install -e '.[dev,netcdf]'
```

## 3. Run the minimal JSON example

```bash
pyterrel examples/minimal.json
```

Expected command output is similar to:

```text
dat: examples/json_terrel.dat
grd: examples/json_qaterr.grd
sav: examples/json_terrel.sav
lst: examples/json_terrel.lst
```

The example uses `TERDEF = 0.0`, so it creates a small valid grid even when no external DEM file is configured.

## 4. Run the longitude/latitude-origin example

```bash
pyterrel examples/minimal_latlon.json
```

This example defines the grid origin as:

```json
"origin": {
  "longitude": 14.25,
  "latitude": 40.85
}
```

The projection section defines UTM zone 33N, so PyTerrel converts the geographic origin into projected kilometres before writing legacy-style output files.

## 5. Run the legacy control-file example

```bash
pyterrel examples/minimal.inp
```

This verifies that legacy `! KEY = VALUE !` configuration records still work.

## 6. Optional NetCDF run

After installing `.[netcdf]`, run:

```bash
pyterrel examples/minimal_netcdf.json
```

Expected additional output:

```text
netcdf: examples/json_nc_terrel.nc
```

You can also request NetCDF output from the command line:

```bash
pyterrel examples/minimal.json --netcdf examples/manual.nc
```

## 7. Run the tests

```bash
pytest -q
```

Expected result for the packaged project:

```text
6 passed
```

## 8. Run quality checks

When the development extra is installed:

```bash
ruff check .
python -m compileall pyterrel tests
```

If `ruff` is unavailable because the execution environment has no network access, keep the test and compile results and run `ruff` in the first environment where dependencies can be installed.

## 9. Clean generated example outputs

The examples write outputs into `examples/`. Remove them with:

```bash
rm -f examples/*.dat examples/*.lst examples/*.grd examples/*.sav examples/*.nc
```
