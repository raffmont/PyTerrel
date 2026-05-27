# JSON configuration

JSON configuration is optional. It is provided for reproducible scripts, notebooks, and workflow engines that prefer structured configuration over legacy text control files.

## Minimal example

```json
{
  "values": {"ntdf": 0, "lcfiles": true, "terdef": 0.0},
  "projection": {"pmap": "UTM", "iutmzn": 33, "utmhem": "N", "datum": "WGS-84"},
  "grid": {"xorigkm": 400.0, "yorigkm": 4500.0, "dgridkm": 1.0, "nx": 5, "ny": 4},
  "output": {
    "outfil": "json_terrel.dat",
    "lstfil": "json_terrel.lst",
    "pltfil": "json_qaterr.grd",
    "savefil": "json_terrel.sav"
  },
  "terrain_files": []
}
```

## Geographic origin example

Use this form when you know the lower-left grid origin in longitude/latitude rather than projected kilometres:

```json
{
  "projection": {"pmap": "UTM", "iutmzn": 33, "utmhem": "N", "datum": "WGS-84"},
  "grid": {
    "origin": {"longitude": 14.25, "latitude": 40.85},
    "dgridkm": 1.0,
    "nx": 5,
    "ny": 4
  },
  "terrain_files": []
}
```

A geographic origin requires projection metadata, because the internal grid and legacy outputs use projected kilometres.

## Accepted grid-origin aliases

PyTerrel accepts these aliases for the geographic origin:

- longitude: `origin.longitude`, `longitude`, `lon`, `lon0`, `xlon0`, `xorigdeg`, `origin_longitude`
- latitude: `origin.latitude`, `latitude`, `lat`, `lat0`, `ylat0`, `yorigdeg`, `origin_latitude`

Projected origins remain available as `xorigkm` and `yorigkm`.

## Terrain files

Terrain inputs may be an array of objects:

```json
"terrain_files": [
  {"kind": "SRTM3", "path": "data/N40E014.hgt"},
  {"kind": "GEN", "path": "data/local_points.xyz"}
]
```

or an object mapping kinds to one or more paths:

```json
"terrain_files": {
  "SRTM3": ["data/N40E014.hgt"],
  "GEN": "data/local_points.xyz"
}
```

Relative paths are resolved from the directory containing the JSON file.

## NetCDF option

Add `output.netcdf` to write CF-oriented NetCDF when the optional dependencies are installed:

```json
"output": {"netcdf": "terrain.nc"}
```
