# Enable postponed evaluation of type annotations for Python 3.10 compatibility.
from __future__ import annotations

# Import dataclass for a compact point-cloud container.
from dataclasses import dataclass
# Import Path for file-system arguments.
from pathlib import Path
# Import regular expressions to extract SRTM tile origins from filenames.
import re
# Import NumPy for binary DEM reading and raster operations.
import numpy as np
# Import pyproj classes for transforming longitude/latitude points into grid coordinates.
from pyproj import CRS, Transformer
# Import the grid representation used by the rasterizer.
from .grid import Grid

# Match SRTM HGT names such as N40E014.hgt or s01w078.hgt.
HGT_RE = re.compile(r"([NS])(\d{2})([EW])(\d{3})", re.I)
# SRTM encodes void terrain samples with this signed 16-bit integer value.
VOID = -32768


# PointCloud stores terrain samples before they are aggregated onto the modelling grid.
@dataclass
class PointCloud:
    # Longitude or x-like coordinate of each sample.
    lon: np.ndarray
    # Latitude or y-like coordinate of each sample.
    lat: np.ndarray
    # Elevation of each sample in metres.
    z: np.ndarray
    # Human-readable source name used in diagnostics.
    source: str

    # Return a new point cloud containing only finite, non-void elevations.
    def valid(self) -> "PointCloud":
        # Build a mask that rejects NaN values and SRTM void markers.
        mask = np.isfinite(self.z) & (self.z != VOID)
        # Apply the mask to all coordinate and elevation arrays.
        return PointCloud(self.lon[mask], self.lat[mask], self.z[mask], self.source)


# Read a NASA/NGA SRTM HGT tile into a point cloud.
def read_srtm_hgt(path: Path) -> PointCloud:
    # Infer the southwest tile origin from the filename.
    match = HGT_RE.search(path.name)
    # Raise a clear error when the tile name does not include N/S/E/W coordinates.
    if not match:
        raise ValueError(f"Cannot infer SRTM tile origin from {path.name}")
    # Split the matched origin components into hemisphere letters and numeric strings.
    ns, lat_s, ew, lon_s = match.groups()
    # Convert the latitude origin to signed degrees.
    lat0 = int(lat_s) * (1 if ns.upper() == "N" else -1)
    # Convert the longitude origin to signed degrees.
    lon0 = int(lon_s) * (1 if ew.upper() == "E" else -1)
    # Read the HGT file as big-endian signed 16-bit integers, as specified by SRTM.
    data = np.fromfile(path, dtype=">i2")
    # Infer the square tile side length from the number of samples.
    side = int(round(np.sqrt(data.size)))
    # Reject files whose size is not a square grid.
    if side * side != data.size:
        raise ValueError(f"{path} is not a square SRTM HGT tile")
    # Reshape the flat vector into north-to-south raster order.
    arr = data.reshape((side, side)).astype(float)
    # Convert SRTM void markers to NaN for standard missing-value handling.
    arr[arr == VOID] = np.nan
    # Create latitude coordinates from north edge to south edge.
    lats = np.linspace(lat0 + 1.0, lat0, side)
    # Create longitude coordinates from west edge to east edge.
    lons = np.linspace(lon0, lon0 + 1.0, side)
    # Build two-dimensional longitude and latitude arrays.
    lon, lat = np.meshgrid(lons, lats)
    # Return a flattened, validated point cloud.
    return PointCloud(lon.ravel(), lat.ravel(), arr.ravel(), str(path)).valid()


# Read a simple text terrain file containing x y z or lon lat z columns.
def read_generic(path: Path, coordinate_mode: str = "lonlat") -> PointCloud:
    # Accumulate numeric rows before converting them to NumPy arrays.
    rows: list[list[float]] = []
    # Iterate over text lines with replacement for legacy encodings.
    for line in path.read_text(errors="replace").splitlines():
        # Remove leading/trailing whitespace.
        stripped = line.strip()
        # Skip blank lines and common comment prefixes.
        if not stripped or stripped.startswith(("#", "!", "*")):
            continue
        # Treat commas like whitespace for simple CSV-like files.
        parts = stripped.replace(",", " ").split()
        # Store numeric tokens found among the first four fields.
        nums = []
        # Inspect up to four fields so files with an ID column can still be adapted later.
        for part in parts[:4]:
            # Convert numeric-looking tokens to float.
            try:
                nums.append(float(part))
            # Ignore non-numeric tokens in otherwise useful rows.
            except ValueError:
                pass
        # Keep rows that contain at least coordinate-coordinate-elevation triples.
        if len(nums) >= 3:
            rows.append(nums[:3])
    # Return an empty cloud when the file contains no numeric rows.
    if not rows:
        return PointCloud(np.array([]), np.array([]), np.array([]), str(path))
    # Convert accumulated rows into a two-dimensional numeric array.
    array = np.asarray(rows, dtype=float)
    # The current PointCloud API uses lon/lat field names even for projected x/y values.
    if coordinate_mode == "xy":
        return PointCloud(array[:, 0], array[:, 1], array[:, 2], str(path)).valid()
    # Default behavior treats the first two columns as longitude and latitude.
    return PointCloud(array[:, 0], array[:, 1], array[:, 2], str(path)).valid()


# Dispatch a terrain file to the appropriate reader based on its TERREL keyword.
def load_points(kind: str, path: Path) -> PointCloud:
    # Normalize the legacy terrain keyword.
    key = kind.upper()
    # SRTM1 and SRTM3 share the same HGT binary layout.
    if key in {"SRTM1", "SRTM3"}:
        return read_srtm_hgt(path)
    # GEN and NZGEN are handled as simple generic text triples.
    if key in {"GEN", "NZGEN"}:
        return read_generic(path)
    # Unimplemented historical formats fail explicitly so users know what to add next.
    raise NotImplementedError(f"Terrain type {kind} is not implemented yet")


# Aggregate one or more point clouds onto the modelling grid by nearest-cell averaging.
def rasterize(
    points: list[PointCloud],
    grid: Grid,
    default: float = np.nan,
    radius_km: float | None = None,
) -> np.ndarray:
    # Allocate the terrain array with the requested default value.
    out = np.full((grid.ny, grid.nx), default, dtype=float)
    # Allocate a count array so multiple samples in one cell can be averaged.
    count = np.zeros_like(out, dtype=int)
    # Return the empty/default grid when no point clouds were loaded.
    if not points:
        return out
    # Build grid matrices for possible future interpolation extensions.
    grid.mesh()
    # Build a longitude/latitude-to-projected transformer when the grid CRS is known.
    if grid.crs is not None:
        to_xy = Transformer.from_crs(CRS.from_epsg(4326), grid.crs, always_xy=True)
    # Leave coordinates unchanged when no projection metadata is available.
    else:
        to_xy = None
    # Estimate x cell spacing from the coordinate vector.
    dx = float(np.median(np.diff(grid.x))) if grid.nx > 1 else 1.0
    # Estimate y cell spacing from the coordinate vector.
    dy = float(np.median(np.diff(grid.y))) if grid.ny > 1 else dx
    # Choose the nearest-fill radius from the caller or one half-cell by default.
    radius = radius_km or max(dx, dy) / 2.0
    # Process every point cloud independently.
    for pc in points:
        # Skip empty point clouds produced by empty generic files.
        if pc.lon.size == 0:
            continue
        # Use point coordinates directly when no transformer exists.
        if to_xy is None:
            px, py = pc.lon, pc.lat
        # Transform geographic point coordinates into projected metres, then kilometres.
        else:
            mx, my = to_xy.transform(pc.lon, pc.lat)
            px, py = np.asarray(mx) / 1000.0, np.asarray(my) / 1000.0
        # Convert projected x coordinates to nearest grid-column indices.
        ix = np.rint((px - grid.x[0]) / dx).astype(int)
        # Convert projected y coordinates to nearest grid-row indices.
        iy = np.rint((py - grid.y[0]) / dy).astype(int)
        # Keep only points that land inside the grid and have finite elevations.
        mask = (ix >= 0) & (ix < grid.nx) & (iy >= 0) & (iy < grid.ny) & np.isfinite(pc.z)
        # Accumulate elevation sums and sample counts cell by cell.
        for xidx, yidx, zval in zip(ix[mask], iy[mask], pc.z[mask], strict=False):
            # Initialize the cell sum when the current value is still missing.
            if not np.isfinite(out[yidx, xidx]):
                out[yidx, xidx] = 0.0
            # Add the sample elevation to the cell sum.
            out[yidx, xidx] += float(zval)
            # Count the sample so an average can be computed later.
            count[yidx, xidx] += 1
    # Identify all cells that received at least one terrain sample.
    filled = count > 0
    # Convert accumulated sums into averages.
    out[filled] = out[filled] / count[filled]
    # Fill nearby empty cells from the nearest valid cell when any valid terrain exists.
    if np.any(~filled) and np.any(filled):
        out = nearest_fill(out, grid, radius)
    # Return the gridded terrain elevation array.
    return out


# Fill missing cells with the nearest valid value inside a maximum distance.
def nearest_fill(arr: np.ndarray, grid: Grid, max_radius_km: float) -> np.ndarray:
    # Work on a copy so callers keep their original array unchanged.
    filled = arr.copy()
    # Locate valid terrain cells.
    yy, xx = np.where(np.isfinite(arr))
    # If no valid cells exist, there is nothing to fill.
    if len(xx) == 0:
        return filled
    # Iterate over each missing cell coordinate.
    for j, i in zip(*np.where(~np.isfinite(arr)), strict=False):
        # Compute squared distance from the missing cell to every valid cell.
        d2 = (grid.x[xx] - grid.x[i]) ** 2 + (grid.y[yy] - grid.y[j]) ** 2
        # Find the nearest valid cell.
        nearest = int(np.argmin(d2))
        # Copy the nearest value only when it falls inside the configured search radius.
        if d2[nearest] <= max_radius_km**2:
            filled[j, i] = arr[yy[nearest], xx[nearest]]
    # Return the filled terrain array.
    return filled
