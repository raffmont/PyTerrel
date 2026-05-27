# Architecture

PyTerrel is organized as small Python modules with explicit responsibilities.

## Module map

- `pyterrel.cli`: command-line argument parsing and process exit status.
- `pyterrel.config`: legacy and JSON configuration parsing.
- `pyterrel.grid`: projected kilometre grid creation and coordinate transforms.
- `pyterrel.dem`: DEM readers and grid rasterization.
- `pyterrel.io_legacy`: text, grid, save, and receptor output writers.
- `pyterrel.netcdf`: optional CF-oriented NetCDF writer.
- `pyterrel.runner`: workflow orchestration.

## Data flow

1. Read a configuration file.
2. Normalize all user-facing keys into a `Config` object.
3. Build a `Grid` with x/y coordinate vectors and optional CRS metadata.
4. Load terrain point clouds from supported DEM inputs.
5. Rasterize terrain points onto the grid.
6. Fill unresolved cells with `TERDEF` when provided.
7. Write requested legacy and optional NetCDF outputs.

## Extension points

Add a DEM format by extending `pyterrel.dem.load_points` with a new reader and tests. Do not use copied code from historical implementations. Prefer public format specifications and generated fixtures.

Add a projection by extending `pyterrel.grid.projection_from_config`, documenting accepted keys, and adding round-trip tests.

Add an output by creating a small writer function and calling it from `pyterrel.runner.run` only when explicitly configured.
