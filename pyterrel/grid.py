# Enable postponed annotation evaluation for clean Python 3.10+ type hints.
from __future__ import annotations

# Import dataclass to describe the modelling grid compactly.
from dataclasses import dataclass
# Import NumPy for coordinate vectors and mesh generation.
import numpy as np
# Import pyproj objects for robust map projection handling.
from pyproj import CRS, Transformer
# Import the normalized configuration class used by grid builders.
from .config import Config


# Grid stores the horizontal coordinate vectors and optional projection metadata.
@dataclass
class Grid:
    # Store x coordinates in kilometres, matching TERREL/CALMET conventions.
    x: np.ndarray
    # Store y coordinates in kilometres, matching TERREL/CALMET conventions.
    y: np.ndarray
    # Store the projected coordinate reference system, or None when unknown.
    crs: CRS | None = None
    # Store a transformer from projected metres to longitude/latitude for NetCDF output.
    transformer_to_ll: Transformer | None = None
    # Store the user-provided longitude origin when the grid was declared geographically.
    origin_longitude: float | None = None
    # Store the user-provided latitude origin when the grid was declared geographically.
    origin_latitude: float | None = None

    # Return the number of columns in the grid.
    @property
    def nx(self) -> int:
        # The x vector has one element per column.
        return int(self.x.size)

    # Return the number of rows in the grid.
    @property
    def ny(self) -> int:
        # The y vector has one element per row.
        return int(self.y.size)

    # Build two-dimensional x/y arrays for raster calculations.
    def mesh(self) -> tuple[np.ndarray, np.ndarray]:
        # NumPy meshgrid expands one-dimensional axes into row/column matrices.
        return np.meshgrid(self.x, self.y)

    # Compute longitude and latitude arrays when projection information is available.
    def lonlat(self) -> tuple[np.ndarray | None, np.ndarray | None]:
        # Without a transformer, geographic coordinates cannot be derived reliably.
        if self.transformer_to_ll is None:
            return None, None
        # Build projected coordinate matrices in kilometres.
        xx, yy = self.mesh()
        # Convert kilometres to metres because pyproj CRS definitions use metres here.
        lon, lat = self.transformer_to_ll.transform(xx * 1000.0, yy * 1000.0)
        # Return geographic arrays with the same shape as the terrain grid.
        return lon, lat


def _first_present(cfg: Config, keys: tuple[str, ...]) -> object | None:
    # Search aliases in order so readable JSON names and legacy mnemonics can coexist.
    for key in keys:
        # Fetch the raw value without forcing missing values to zero.
        value = cfg.get(key, None)
        # Treat None and empty strings as absent configuration values.
        if value not in (None, ""):
            return value
    # Return None when none of the aliases were provided.
    return None


def _has_geographic_origin(cfg: Config) -> bool:
    # A geographic origin is considered configured only when both longitude and latitude exist.
    lon_configured = _first_present(
        cfg,
        ("ORIGIN_LONGITUDE", "LONGITUDE", "LON", "LON0", "XLON0", "XORIGDEG"),
    )
    # Search for latitude with the same readable and legacy-style naming approach.
    lat_configured = _first_present(
        cfg,
        ("ORIGIN_LATITUDE", "LATITUDE", "LAT", "LAT0", "YLAT0", "YORIGDEG"),
    )
    # Require both coordinates so accidental single-coordinate settings are not silently used.
    return lon_configured is not None and lat_configured is not None


def _geographic_origin(cfg: Config) -> tuple[float, float]:
    # Read the longitude from several documented aliases.
    lon_raw = _first_present(cfg, ("ORIGIN_LONGITUDE", "LONGITUDE", "LON", "LON0", "XLON0", "XORIGDEG"))
    # Read the latitude from several documented aliases.
    lat_raw = _first_present(cfg, ("ORIGIN_LATITUDE", "LATITUDE", "LAT", "LAT0", "YLAT0", "YORIGDEG"))
    # Guard against half-configured geographic origins, which would be ambiguous.
    if lon_raw is None or lat_raw is None:
        raise ValueError("Geographic grid origin requires both longitude and latitude")
    # Parse longitude with hemisphere-aware logic so strings such as 14.25E are accepted.
    lon = _float_with_hemisphere(lon_raw)
    # Parse latitude with the same hemisphere-aware logic.
    lat = _float_with_hemisphere(lat_raw)
    # Validate geographic coordinate bounds before projection.
    if not -180.0 <= lon <= 180.0:
        raise ValueError(f"Longitude must be between -180 and 180 degrees, got {lon}")
    # Validate latitude bounds before projection.
    if not -90.0 <= lat <= 90.0:
        raise ValueError(f"Latitude must be between -90 and 90 degrees, got {lat}")
    # Return longitude first because pyproj uses always_xy=True.
    return lon, lat


def _float_with_hemisphere(value: object) -> float:
    # Numeric JSON values can be converted directly.
    if isinstance(value, (int, float)):
        return float(value)
    # Text values may include traditional hemisphere suffixes.
    text = str(value).strip()
    # Missing text is not a valid coordinate.
    if not text:
        raise ValueError("Empty geographic coordinate")
    # Inspect the optional final hemisphere letter.
    hemi = text[-1:].upper()
    # Strip the suffix when it exists.
    number = text[:-1].strip() if hemi in {"N", "S", "E", "W"} else text
    # Parse the numeric part.
    parsed = float(number)
    # South and west are negative by geographic convention.
    if hemi in {"S", "W"}:
        return -abs(parsed)
    # North and east are positive; no suffix preserves the sign supplied by the user.
    if hemi in {"N", "E"}:
        return abs(parsed)
    # Return the signed numeric value as written.
    return parsed


# Build a modelling grid from TERREL-compatible configuration keys.
def build_grid(cfg: Config) -> Grid:
    # Read the number of columns from NX.
    nx = cfg.int("NX", 0)
    # Read the number of rows from NY.
    ny = cfg.int("NY", 0)
    # A usable grid requires positive dimensions.
    if nx <= 0 or ny <= 0:
        raise ValueError("Control file must define positive NX and NY")
    # TERREL inputs may call the cell size DGRIDKM, SIZEK, or SIZEKM.
    dkm = cfg.get("DGRIDKM", cfg.get("SIZEK", cfg.get("SIZEKM", None)))
    # A usable grid requires a cell spacing.
    if dkm is None:
        raise ValueError("Control file must define DGRIDKM, SIZEK, or SIZEKM")
    # Convert the cell size to a floating-point value in kilometres.
    dkm = float(dkm)
    # Derive projection metadata before interpreting the origin.
    crs = projection_from_config(cfg)
    # Initialize optional geographic-origin metadata.
    origin_longitude: float | None = None
    # Initialize optional geographic-origin metadata.
    origin_latitude: float | None = None
    # Geographic origins are a modern convenience for JSON and annotated legacy files.
    if _has_geographic_origin(cfg):
        # Projection metadata is mandatory because internal TERREL grids remain kilometre-based.
        if crs is None:
            raise ValueError("Latitude/longitude grid origins require a known projection such as UTM with IUTMZN")
        # Read and validate the user-provided lower-left longitude and latitude.
        origin_longitude, origin_latitude = _geographic_origin(cfg)
        # Build a geographic-to-projected transformer.
        to_xy = Transformer.from_crs(CRS.from_epsg(4326), crs, always_xy=True)
        # Project the geographic origin from degrees into metres.
        x_m, y_m = to_xy.transform(origin_longitude, origin_latitude)
        # Convert projected metres to TERREL's kilometre-based grid coordinates.
        x0 = float(x_m) / 1000.0
        # Convert projected metres to TERREL's kilometre-based grid coordinates.
        y0 = float(y_m) / 1000.0
    else:
        # Read the lower-left or origin x coordinate in kilometres.
        x0 = cfg.float("XORIGKM", cfg.float("XORGKM", 0.0))
        # Read the lower-left or origin y coordinate in kilometres.
        y0 = cfg.float("YORIGKM", cfg.float("YORGKM", 0.0))
    # Create the x coordinate vector in TERREL output order.
    x = x0 + np.arange(nx, dtype=float) * dkm
    # Create the y coordinate vector in TERREL output order.
    y = y0 + np.arange(ny, dtype=float) * dkm
    # Build a projected-to-geographic transformer only when a CRS is known.
    transformer = Transformer.from_crs(crs, CRS.from_epsg(4326), always_xy=True) if crs else None
    # Return the complete grid object.
    return Grid(
        x=x,
        y=y,
        crs=crs,
        transformer_to_ll=transformer,
        origin_longitude=origin_longitude,
        origin_latitude=origin_latitude,
    )


# Convert TERREL projection keys into a pyproj CRS object.
def projection_from_config(cfg: Config) -> CRS | None:
    # Read the projection mnemonic and normalize it for comparisons.
    pmap = str(cfg.get("PMAP", "UTM")).strip().upper()
    # Read the datum name and normalize it for a simple ellipsoid choice.
    datum = str(cfg.get("DATUM", "WGS-84")).upper()
    # Use WGS84 for WGS-style datums and Clarke 1866 as a conservative legacy fallback.
    ellps = "WGS84" if "WGS" in datum else "clrk66"
    # Handle Universal Transverse Mercator domains.
    if pmap == "UTM":
        # UTM requires a zone number, historically named IUTMZN or IZONE.
        zone = cfg.get("IUTMZN", cfg.get("IZONE", None))
        # Return None when a legacy file omits the zone.
        if zone in (None, ""):
            return None
        # Determine whether the UTM zone is in the southern hemisphere.
        south = str(cfg.get("UTMHEM", "N")).strip().upper().startswith("S")
        # Build a pyproj CRS from explicit projection parameters.
        return CRS.from_dict(
            {"proj": "utm", "zone": int(zone), "south": south, "ellps": ellps, "units": "m"}
        )
    # Handle additional projection families found in TERREL/CALPUFF controls.
    if pmap in {"LCC", "PS", "EM", "LAZA", "TTM"}:
        # Read the central longitude from either RLON0 or RLON.
        lon0 = cfg.float("RLON0", cfg.float("RLON", 0.0))
        # Read the central latitude from either RLAT0 or RLAT.
        lat0 = cfg.float("RLAT0", cfg.float("RLAT", 0.0))
        # Convert false easting from kilometres to metres.
        false_e = cfg.float("FEAST", 0.0) * 1000.0
        # Convert false northing from kilometres to metres.
        false_n = cfg.float("FNORTH", 0.0) * 1000.0
        # Lambert Conformal Conic uses one or two standard parallels.
        if pmap == "LCC":
            return CRS.from_dict(
                {
                    "proj": "lcc",
                    "lat_0": lat0,
                    "lon_0": lon0,
                    "lat_1": cfg.float("RLAT1", lat0),
                    "lat_2": cfg.float("RLAT2", lat0),
                    "x_0": false_e,
                    "y_0": false_n,
                    "ellps": ellps,
                    "units": "m",
                }
            )
        # Polar stereographic uses a true-scale latitude.
        if pmap == "PS":
            return CRS.from_dict(
                {
                    "proj": "stere",
                    "lat_0": lat0,
                    "lon_0": lon0,
                    "lat_ts": cfg.float("RLAT1", lat0),
                    "x_0": false_e,
                    "y_0": false_n,
                    "ellps": ellps,
                    "units": "m",
                }
            )
        # Equatorial Mercator is represented by PROJ's mercator projection.
        if pmap == "EM":
            return CRS.from_dict(
                {
                    "proj": "merc",
                    "lat_ts": 0,
                    "lon_0": lon0,
                    "x_0": false_e,
                    "y_0": false_n,
                    "ellps": ellps,
                    "units": "m",
                }
            )
        # Lambert azimuthal equal area is used by some regional domains.
        if pmap == "LAZA":
            return CRS.from_dict(
                {
                    "proj": "laea",
                    "lat_0": lat0,
                    "lon_0": lon0,
                    "x_0": false_e,
                    "y_0": false_n,
                    "ellps": ellps,
                    "units": "m",
                }
            )
        # Transverse Mercator covers custom non-UTM domains.
        if pmap == "TTM":
            return CRS.from_dict(
                {
                    "proj": "tmerc",
                    "lat_0": lat0,
                    "lon_0": lon0,
                    "k": 1.0,
                    "x_0": false_e,
                    "y_0": false_n,
                    "ellps": ellps,
                    "units": "m",
                }
            )
    # Unknown projection names are tolerated so legacy files can still produce ASCII outputs.
    return None
