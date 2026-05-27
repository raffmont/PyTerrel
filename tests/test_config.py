# Import Path for temporary test file paths.
from pathlib import Path
# Import the unified configuration reader under test.
from pyterrel.config import read_control_file
# Import the grid builder to verify geographic origin projection.
from pyterrel.grid import build_grid


# Verify that historical TERREL assignment syntax is still supported.
def test_legacy_assignments(tmp_path: Path):
    # Create a temporary legacy input file.
    path = tmp_path / "t.inp"
    # Include scalar assignments and one terrain database assignment.
    path.write_text("! NTDF = 1 !\n! OUTFIL = out.dat !\n1 !SRTM3 = ./n40e014.hgt ! !END!\n")
    # Parse the input file.
    cfg = read_control_file(path)
    # Confirm integer coercion works for NTDF.
    assert cfg.int("NTDF") == 1
    # Confirm scalar strings are preserved.
    assert str(cfg.get("OUTFIL")) == "out.dat"
    # Confirm terrain database records are collected.
    assert len(cfg.terrain_files) == 1
    # Confirm the terrain kind is normalized.
    assert cfg.terrain_files[0].kind == "SRTM3"


# Verify that modern JSON configuration files map to the same Config object.
def test_json_configuration(tmp_path: Path):
    # Create a temporary JSON input file.
    path = tmp_path / "t.json"
    # Write a readable JSON configuration with grid, projection, output, and terrain sections.
    path.write_text(
        """
{
  "values": {"lcfiles": true, "terdef": 0.0},
  "projection": {"pmap": "UTM", "iutmzn": 33, "utmhem": "N"},
  "grid": {"nx": 2, "ny": 3, "dgridkm": 1.5, "xorigkm": 400, "yorigkm": 4500},
  "output": {"outfil": "json.dat", "netcdf": "json.nc"},
  "terrain_files": [{"kind": "GEN", "path": "terrain.xyz"}]
}
""",
        encoding="utf-8",
    )
    # Parse the JSON file through the unified reader.
    cfg = read_control_file(path)
    # Confirm grid values are available through legacy key names.
    assert cfg.int("NX") == 2
    # Confirm projection values are available through legacy key names.
    assert cfg.int("IUTMZN") == 33
    # Confirm output values are available through legacy key names.
    assert cfg.get("NETCDF") == "json.nc"
    # Confirm terrain files are normalized into TerrainFile records.
    assert cfg.terrain_files[0].kind == "GEN"


# Verify that JSON grid origins can be expressed as longitude and latitude.
def test_json_geographic_grid_origin(tmp_path: Path):
    # Create a temporary JSON input file.
    path = tmp_path / "latlon.json"
    # Write a readable JSON configuration that uses a nested geographic origin.
    path.write_text(
        """
{
  "projection": {"pmap": "UTM", "iutmzn": 33, "utmhem": "N"},
  "grid": {"origin": {"longitude": 14.25, "latitude": 40.85}, "dgridkm": 1, "nx": 2, "ny": 2},
  "terrain_files": []
}
""",
        encoding="utf-8",
    )
    # Parse the JSON file through the unified reader.
    cfg = read_control_file(path)
    # Confirm nested origin longitude is normalized under the explicit internal key.
    assert cfg.get("ORIGIN_LONGITUDE") == 14.25
    # Confirm nested origin latitude is normalized under the explicit internal key.
    assert cfg.get("ORIGIN_LATITUDE") == 40.85
    # Build the grid so the geographic origin is projected into TERREL kilometre coordinates.
    grid = build_grid(cfg)
    # Transform the first cell back to lon/lat and verify the round trip is close.
    lon, lat = grid.lonlat()
    # The first x/y sample should map back to the requested longitude.
    assert abs(float(lon[0, 0]) - 14.25) < 1e-6
    # The first x/y sample should map back to the requested latitude.
    assert abs(float(lat[0, 0]) - 40.85) < 1e-6
