# Import Path for temporary test file paths.
from pathlib import Path
# Import the high-level runner under test.
from pyterrel.runner import run


# Verify that a minimal legacy configuration produces core outputs.
def test_minimal_legacy_run(tmp_path: Path):
    # Create a temporary legacy configuration file.
    inp = tmp_path / "minimal.inp"
    # Write a no-DEM run that uses TERDEF to fill the terrain grid.
    inp.write_text(
        """
! NTDF = 0 !
! OUTFIL = terrel.dat !
! LSTFIL = terrel.lst !
! PLTFIL = qaterr.grd !
! SAVEFIL = terrel.sav !
! PMAP = UTM !
! IUTMZN = 33 !
! UTMHEM = N !
! XORIGKM = 400 !
! YORIGKM = 4500 !
! DGRIDKM = 1 !
! NX = 2 !
! NY = 2 !
! TERDEF = 0 !
"""
    )
    # Run the workflow.
    out = run(inp)
    # Confirm the main legacy ASCII output exists.
    assert out["dat"].exists()
    # Confirm the diagnostic list output exists.
    assert out["lst"].exists()


# Verify that a minimal JSON configuration produces core outputs.
def test_minimal_json_run(tmp_path: Path):
    # Create a temporary JSON configuration file.
    inp = tmp_path / "minimal.json"
    # Write a no-DEM JSON run that uses TERDEF to fill the terrain grid.
    inp.write_text(
        """
{
  "values": {"terdef": 0.0},
  "projection": {"pmap": "UTM", "iutmzn": 33, "utmhem": "N"},
  "grid": {"xorigkm": 400, "yorigkm": 4500, "dgridkm": 1, "nx": 2, "ny": 2},
  "output": {"outfil": "json.dat", "lstfil": "json.lst", "pltfil": "json.grd", "savefil": "json.sav"},
  "terrain_files": []
}
""",
        encoding="utf-8",
    )
    # Run the workflow.
    out = run(inp)
    # Confirm JSON output file names are honored.
    assert out["dat"].name == "json.dat"
    # Confirm the JSON-configured output exists.
    assert out["dat"].exists()


# Verify that a geographic-origin JSON configuration produces core outputs.
def test_minimal_json_latlon_run(tmp_path: Path):
    # Create a temporary JSON configuration file.
    inp = tmp_path / "latlon.json"
    # Write a no-DEM JSON run whose origin is longitude/latitude instead of xorigkm/yorigkm.
    inp.write_text(
        """
{
  "values": {"terdef": 0.0},
  "projection": {"pmap": "UTM", "iutmzn": 33, "utmhem": "N", "datum": "WGS-84"},
  "grid": {"origin": {"longitude": 14.25, "latitude": 40.85}, "dgridkm": 1, "nx": 2, "ny": 2},
  "output": {"outfil": "latlon.dat", "lstfil": "latlon.lst", "pltfil": "latlon.grd", "savefil": "latlon.sav"},
  "terrain_files": []
}
""",
        encoding="utf-8",
    )
    # Run the workflow.
    out = run(inp)
    # Confirm JSON output file names are honored.
    assert out["dat"].name == "latlon.dat"
    # Confirm the geographic-origin configuration still produces the legacy output.
    assert out["dat"].exists()
