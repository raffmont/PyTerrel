# Enable postponed evaluation of annotations.
from __future__ import annotations

# Import Path for output file paths.
from pathlib import Path
# Import pickle for the Python-native save file.
import pickle
# Import NumPy for finite-value checks and simple statistics.
import numpy as np
# Import Config for type hints and output metadata.
from .config import Config
# Import Grid for coordinate metadata.
from .grid import Grid


# Write the main TERREL-like ASCII terrain table.
def write_dat(path: Path, grid: Grid, terrain: np.ndarray, cfg: Config) -> None:
    # Ensure the output directory exists before opening the file.
    path.parent.mkdir(parents=True, exist_ok=True)
    # Open text output with the platform default newline behavior.
    with path.open("w") as file:
        # Write a short signature that identifies the producing tool.
        file.write("PyTerrel terrain elevation file\n")
        # Document units and coordinate conventions for downstream users.
        file.write("# Values are meters MSL; x/y are km in the configured projection.\n")
        # Record the grid dimensions in a simple machine-readable comment.
        file.write(f"# NX {grid.nx} NY {grid.ny}\n")
        # Record the column layout before the numeric rows.
        file.write("# Columns: I J XKM YKM ELEV_M\n")
        # Iterate over y coordinates using one-based row indices for legacy readability.
        for j, yval in enumerate(grid.y, start=1):
            # Iterate over x coordinates using one-based column indices.
            for i, xval in enumerate(grid.x, start=1):
                # Read the terrain value from the zero-based NumPy array.
                zval = terrain[j - 1, i - 1]
                # Write -999 for missing values because many legacy tools expect it.
                encoded = -999.0 if not np.isfinite(zval) else zval
                # Write a fixed-width row resembling historical Fortran output.
                file.write(f"{i:6d} {j:6d} {xval:12.4f} {yval:12.4f} {encoded:12.3f}\n")


# Write a Surfer ASCII grid file for quick plotting and QA.
def write_grd(path: Path, grid: Grid, terrain: np.ndarray) -> None:
    # Ensure the output directory exists before opening the file.
    path.parent.mkdir(parents=True, exist_ok=True)
    # Open the Surfer grid file for writing.
    with path.open("w") as file:
        # DSAA is the Surfer ASCII grid magic header.
        file.write("DSAA\n")
        # Write grid dimensions as columns then rows.
        file.write(f"{grid.nx} {grid.ny}\n")
        # Write the x coordinate range.
        file.write(f"{grid.x.min():.6f} {grid.x.max():.6f}\n")
        # Write the y coordinate range.
        file.write(f"{grid.y.min():.6f} {grid.y.max():.6f}\n")
        # Select only finite terrain values for z range calculation.
        finite = terrain[np.isfinite(terrain)]
        # Use -999 when the grid is completely missing.
        zmin = float(finite.min()) if finite.size else -999.0
        # Use -999 when the grid is completely missing.
        zmax = float(finite.max()) if finite.size else -999.0
        # Write the elevation range.
        file.write(f"{zmin:.6f} {zmax:.6f}\n")
        # Write each row of terrain values.
        for row in terrain:
            # Replace missing cells with -999 and format numeric values compactly.
            file.write(" ".join(f"{(-999.0 if not np.isfinite(v) else v):.3f}" for v in row) + "\n")


# Write the diagnostic list file used by TERREL workflows.
def write_lst(path: Path, cfg: Config, grid: Grid, terrain: np.ndarray, messages: list[str]) -> None:
    # Ensure the output directory exists before opening the file.
    path.parent.mkdir(parents=True, exist_ok=True)
    # Select finite terrain values for run statistics.
    finite = terrain[np.isfinite(terrain)]
    # Open the list file for writing.
    with path.open("w") as file:
        # Write a title.
        file.write("PyTerrel list file\n")
        # Write a visual separator.
        file.write("===================\n\n")
        # Record the configuration source path.
        file.write(f"Control file: {cfg.source}\n")
        # Record the grid shape.
        file.write(f"Grid: nx={grid.nx}, ny={grid.ny}\n")
        # Record projection information when available.
        file.write(f"Projection: {grid.crs.to_string() if grid.crs else 'unprojected/unknown'}\n")
        # Start the terrain-file section.
        file.write("Terrain files:\n")
        # List every configured terrain database input.
        for terrain_file in cfg.terrain_files:
            file.write(f"  - {terrain_file.kind}: {terrain_file.path}\n")
        # Start the statistics section.
        file.write("\nStatistics:\n")
        # Report valid-cell count against total-cell count.
        file.write(f"  valid cells: {finite.size} / {terrain.size}\n")
        # Report min/mean/max when at least one valid cell exists.
        if finite.size:
            file.write(f"  min/mean/max: {finite.min():.3f} / {finite.mean():.3f} / {finite.max():.3f} m\n")
        # Start the diagnostic-message section.
        file.write("\nMessages:\n")
        # Write each warning or informational message generated by the run.
        for message in messages:
            file.write(f"  - {message}\n")


# Write a Python-native save file with enough state to inspect or resume a run.
def write_save(path: Path, cfg: Config, grid: Grid, terrain: np.ndarray) -> None:
    # Ensure the output directory exists before opening the file.
    path.parent.mkdir(parents=True, exist_ok=True)
    # Open the save file in binary mode for pickle.
    with path.open("wb") as file:
        # Store scalar config values and gridded arrays in a simple dictionary.
        pickle.dump({"config": cfg.values, "x": grid.x, "y": grid.y, "terrain": terrain}, file)


# Write receptor elevation output using an existing XY input file.
def write_xy(path: Path, in_path: Path, grid: Grid, terrain: np.ndarray, ncols: int = 4) -> None:
    # Ensure the receptor input file exists before creating an output file.
    if not in_path.exists():
        raise FileNotFoundError(in_path)
    # Ensure the output directory exists before opening the file.
    path.parent.mkdir(parents=True, exist_ok=True)
    # Estimate x cell spacing.
    dx = float(np.median(np.diff(grid.x))) if grid.nx > 1 else 1.0
    # Estimate y cell spacing.
    dy = float(np.median(np.diff(grid.y))) if grid.ny > 1 else dx
    # Open input and output files together.
    with in_path.open() as fin, path.open("w") as fout:
        # Process receptor rows one at a time.
        for line in fin:
            # Split whitespace-delimited columns.
            parts = line.split()
            # Skip rows that do not include at least x and y coordinates.
            if len(parts) < 2:
                continue
            # Parse receptor x coordinate in kilometres.
            xval = float(parts[0])
            # Parse receptor y coordinate in kilometres.
            yval = float(parts[1])
            # Convert receptor x coordinate to nearest grid column.
            ix = int(round((xval - grid.x[0]) / dx))
            # Convert receptor y coordinate to nearest grid row.
            iy = int(round((yval - grid.y[0]) / dy))
            # Default output elevation when the receptor is outside the grid or missing.
            zval = -999.0
            # Replace the default when a finite terrain value is available.
            if 0 <= ix < grid.nx and 0 <= iy < grid.ny and np.isfinite(terrain[iy, ix]):
                zval = float(terrain[iy, ix])
            # Preserve optional receptor height from the fourth input column.
            height = float(parts[3]) if len(parts) >= 4 else 0.0
            # Write two-coordinate plus elevation output when requested by legacy NXYCOL.
            if ncols <= 2:
                fout.write(f"{xval:12.4f} {yval:12.4f} {zval:12.3f}\n")
            # Otherwise write x, y, terrain elevation, and receptor height.
            else:
                fout.write(f"{xval:12.4f} {yval:12.4f} {zval:12.3f} {height:12.3f}\n")
