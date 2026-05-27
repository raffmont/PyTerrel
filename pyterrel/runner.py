# Enable postponed evaluation of annotations.
from __future__ import annotations

# Import Path for configuration and output file paths.
from pathlib import Path
# Import NumPy for terrain missing-value operations.
import numpy as np
# Import the configuration reader that accepts both legacy and JSON files.
from .config import read_control_file
# Import the grid builder.
from .grid import build_grid
# Import DEM loading and rasterization helpers.
from .dem import load_points, rasterize
# Import legacy output writers.
from .io_legacy import write_dat, write_grd, write_lst, write_save, write_xy
# Import optional NetCDF writer.
from .netcdf import write_netcdf
# Import validation so production runs fail before writing partial outputs.
from .validation import raise_for_errors, validate_config


# Run the complete PyTerrel terrain preprocessing workflow.
def run(
    control_file: str | Path,
    netcdf_path: str | Path | None = None,
    strict: bool = False,
) -> dict[str, Path]:
    # Read either a legacy TERREL control file or a JSON configuration file.
    cfg = read_control_file(control_file)
    # Validate the normalized configuration before creating any output files.
    raise_for_errors(validate_config(cfg, strict=strict))
    # Build the modelling grid from the normalized configuration.
    grid = build_grid(cfg)
    # Accumulate warnings and informational messages for the list file.
    messages: list[str] = []
    # Accumulate loaded point clouds before rasterization.
    clouds = []
    # Iterate over every terrain file configured by the user.
    for terrain_file in cfg.terrain_files:
        # Resolve relative terrain paths against the configuration directory.
        path = cfg.resolve(terrain_file.path)
        # Handle missing files according to strict or permissive mode.
        if not path.exists():
            # Build a human-readable diagnostic message.
            message = f"missing terrain file skipped: {terrain_file.kind} {path}"
            # In strict mode, missing data should stop validation immediately.
            if strict:
                raise FileNotFoundError(message)
            # In permissive mode, record the warning and continue.
            messages.append(message)
            continue
        # Try to load the terrain file into a point cloud.
        try:
            clouds.append(load_points(terrain_file.kind, path))
        # Unsupported historical terrain formats are expected during staged migration.
        except NotImplementedError as exc:
            # In strict mode, unsupported formats are fatal.
            if strict:
                raise
            # In permissive mode, record the limitation and continue.
            messages.append(str(exc))
        # Other loading errors may indicate damaged files or wrong format declarations.
        except Exception as exc:
            # In strict mode, preserve the original exception for debugging.
            if strict:
                raise
            # In permissive mode, record the failure and continue.
            messages.append(f"failed to load {path}: {exc}")
    # Rasterize all loaded point clouds onto the requested grid.
    terrain = rasterize(clouds, grid, default=np.nan, radius_km=cfg.float("XYRADKM", 3.0))
    # Read the default terrain value used to replace unresolved cells.
    terdef = cfg.float("TERDEF", np.nan)
    # Apply TERDEF only when it is finite.
    if np.isfinite(terdef):
        terrain = np.where(np.isfinite(terrain), terrain, terdef)
    # Prepare the output dictionary returned to CLI and tests.
    outputs: dict[str, Path] = {}
    # Resolve and write the main terrain ASCII output.
    dat_path = cfg.resolve(cfg.path("OUTFIL", "terrel.dat"))
    write_dat(dat_path, grid, terrain, cfg)
    outputs["dat"] = dat_path
    # Resolve and write the Surfer grid QA output.
    grd_path = cfg.resolve(cfg.path("PLTFIL", "qaterr.grd"))
    write_grd(grd_path, grid, terrain)
    outputs["grd"] = grd_path
    # Resolve and write the Python-native save file.
    save_path = cfg.resolve(cfg.path("SAVEFIL", "terrel.sav"))
    write_save(save_path, cfg, grid, terrain)
    outputs["sav"] = save_path
    # Resolve and write the diagnostic list file.
    lst_path = cfg.resolve(cfg.path("LSTFIL", "terrel.lst"))
    write_lst(lst_path, cfg, grid, terrain, messages)
    outputs["lst"] = lst_path
    # Optionally process discrete receptor elevations.
    if cfg.bool("LXY", False):
        # Resolve the receptor input file.
        xyin_path = cfg.resolve(cfg.path("XYINP", "xyinp.dat"))
        # Resolve the receptor output file.
        xyout_path = cfg.resolve(cfg.path("XYOUT", "xyout.dat"))
        # Write receptor elevations using nearest grid-cell values.
        write_xy(xyout_path, xyin_path, grid, terrain, cfg.int("NXYCOL", 4))
        # Record the receptor output path.
        outputs["xy"] = xyout_path
    # Prefer the command-line NetCDF path, then fall back to the configuration NETCDF key.
    netcdf_name = netcdf_path or cfg.get("NETCDF", None)
    # Write NetCDF only when requested.
    if netcdf_name:
        # Resolve configuration-provided paths relative to the run directory.
        nc_path = Path(str(netcdf_name)) if netcdf_path else cfg.resolve(Path(str(netcdf_name)))
        # Write the CF-oriented NetCDF file.
        write_netcdf(nc_path, cfg, grid, terrain)
        # Record the NetCDF output path.
        outputs["netcdf"] = nc_path
    # Return every generated output path.
    return outputs
