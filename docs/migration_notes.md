# Clean-room migration notes

PyTerrel is a clean-room Python implementation of a terrain-preprocessing workflow compatible with common TERREL-style control files and outputs.

## Copyright policy

The repository must contain only material that can be licensed by the project maintainers:

- newly written Python source code;
- newly written tests and documentation;
- small synthetic examples created for this project;
- references to public file formats and user-supplied DEM data.

Do not copy any historical TERREL source code, comments, fixed-format text, lookup tables, example datasets, or generated documentation into this project unless the material is clearly licensed for redistribution and the provenance is documented.

## Compatibility approach

Compatibility is implemented by observing file interfaces and documented behavior, then writing independent Python modules:

1. `pyterrel.config` parses legacy and JSON configuration files.
2. `pyterrel.grid` builds projected kilometre grids and optional lon/lat coordinate arrays.
3. `pyterrel.dem` reads modern supported DEM inputs and rasterizes them to the grid.
4. `pyterrel.io_legacy` writes compatible ASCII outputs.
5. `pyterrel.netcdf` writes optional CF-oriented NetCDF outputs.
6. `pyterrel.runner` orchestrates the workflow.

## Implemented terrain readers

- `SRTM1` and `SRTM3`: NASA/NGA `.hgt` tile layout, inferred from filenames such as `N40E014.hgt`.
- `GEN` and `NZGEN`: simple numeric text triples interpreted as `lon lat z` unless future configuration selects projected `x y z` mode.

## Planned extensions

Additional historical DEM formats should be implemented from public specifications, small synthetic fixtures, or contributor-owned test data. Every extension must include:

- a parser with explicit error messages;
- tests using generated or redistributable data;
- documentation in `docs/legacy_io.md` and `docs/architecture.md`;
- no copied legacy implementation text.
