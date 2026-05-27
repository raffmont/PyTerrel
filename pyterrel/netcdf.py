# Enable postponed evaluation of annotations.
from __future__ import annotations

# Import Path for NetCDF output paths.
from pathlib import Path
# Import NumPy for dtype conversion and missing-value masking.
import numpy as np
# Import Config for metadata typing.
from .config import Config
# Import Grid for coordinate and projection metadata.
from .grid import Grid


# Write terrain output as a CF-oriented NetCDF file.
def write_netcdf(path: Path, cfg: Config, grid: Grid, terrain: np.ndarray) -> None:
    # Import xarray lazily so basic legacy workflows do not require NetCDF dependencies.
    try:
        import xarray as xr
    # Convert the import error into an actionable installation hint.
    except ImportError as exc:
        raise RuntimeError("NetCDF output requires `pip install pyterrel[netcdf]`") from exc
    # Ensure the output directory exists before xarray writes the file.
    path.parent.mkdir(parents=True, exist_ok=True)
    # Derive longitude and latitude arrays when projection metadata is available.
    lon, lat = grid.lonlat()
    # Create the xarray dataset with one terrain variable and projected axes.
    ds = xr.Dataset(
        # Define scientific data variables.
        data_vars={
            # Store terrain as y-by-x because that is the standard raster memory order.
            "terrain_elevation": (
                ("y", "x"),
                terrain.astype("float32"),
                {
                    "standard_name": "surface_altitude",
                    "long_name": "terrain elevation above mean sea level",
                    "units": "m",
                    "_FillValue": np.float32(-999.0),
                },
            )
        },
        # Define one-dimensional projected coordinates in kilometres.
        coords={
            "x": (
                "x",
                grid.x.astype("float64"),
                {"standard_name": "projection_x_coordinate", "units": "km"},
            ),
            "y": (
                "y",
                grid.y.astype("float64"),
                {"standard_name": "projection_y_coordinate", "units": "km"},
            ),
        },
        # Define global metadata useful for provenance.
        attrs={
            "Conventions": "CF-1.8",
            "title": "PyTerrel terrain elevation output",
            "source": str(cfg.source),
            "history": "Created by PyTerrel",
        },
    )
    # Add two-dimensional geographic coordinates when they can be computed.
    if lon is not None and lat is not None:
        # Attach longitude and latitude as auxiliary coordinates.
        ds = ds.assign_coords(
            {
                "longitude": (
                    ("y", "x"),
                    lon.astype("float64"),
                    {"standard_name": "longitude", "units": "degrees_east"},
                ),
                "latitude": (
                    ("y", "x"),
                    lat.astype("float64"),
                    {"standard_name": "latitude", "units": "degrees_north"},
                ),
            }
        )
        # Tell CF readers that terrain_elevation is associated with the geographic coordinates.
        ds["terrain_elevation"].attrs["coordinates"] = "latitude longitude"
    # Add CRS metadata when the grid has a projected coordinate reference system.
    if grid.crs is not None:
        # Store the CRS WKT in the conventional spatial_ref attribute.
        ds["crs"] = xr.DataArray(
            0,
            attrs={"spatial_ref": grid.crs.to_wkt(), "grid_mapping_name": "unknown"},
        )
        # Link the terrain variable to the CRS variable.
        ds["terrain_elevation"].attrs["grid_mapping"] = "crs"
    # Encode missing terrain values as -999 before writing.
    ds["terrain_elevation"] = ds["terrain_elevation"].where(np.isfinite(ds["terrain_elevation"]), -999.0)
    # Write the dataset to disk using xarray's installed NetCDF backend.
    ds.to_netcdf(path)
