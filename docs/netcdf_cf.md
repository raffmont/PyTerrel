# NetCDF CF output

PyTerrel can optionally produce a CF-oriented NetCDF file for easier interoperability with Python, GIS, and environmental modelling tools.

## Install dependencies

```bash
pip install -e '.[netcdf]'
```

## Request NetCDF output

From the command line:

```bash
pyterrel examples/minimal.json --netcdf examples/minimal.nc
```

From JSON:

```json
"output": {"netcdf": "terrain.nc"}
```

## Variables

The NetCDF writer stores:

- `x`: projected x coordinate in kilometres;
- `y`: projected y coordinate in kilometres;
- `terrain_elevation`: terrain elevation in metres;
- `longitude` and `latitude` coordinate arrays when projection metadata is available.

## Attributes

The file includes CF-style metadata such as units, long names, CRS text, source configuration path, and project identification. The metadata is intentionally compact so it remains understandable in `ncdump`, Panoply, QGIS, xarray, and downstream workflow modules.
