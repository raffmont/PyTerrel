# Enable modern type-hint syntax without forcing runtime evaluation of annotations.
from __future__ import annotations

# Import argparse for a standard command-line interface.
import argparse
# Import the package version printed by --version.
from . import __version__
# Import the high-level runner that performs the terrain workflow.
from .runner import run


# Define the console entry point used by the pyproject script declaration.
def main(argv: list[str] | None = None) -> int:
    # Create the parser with a concise program description.
    parser = argparse.ArgumentParser(
        prog="pyterrel",
        description="Python 3 TERREL-compatible terrain preprocessor",
    )
    # Accept either a legacy TERREL control file or a modern JSON configuration file.
    parser.add_argument("control_file", help="Legacy TERREL control file or JSON configuration file")
    # Allow NetCDF output to be requested without modifying the configuration file.
    parser.add_argument("--netcdf", help="Optional NetCDF CF output file")
    # Let validation runs fail immediately when terrain files or formats are unsupported.
    parser.add_argument("--strict", action="store_true", help="Fail on missing/unsupported terrain files")
    # Provide a standard version flag for reproducible command logs.
    parser.add_argument("--version", action="version", version=f"PyTerrel {__version__}")
    # Parse the provided argv list, or sys.argv when argv is None.
    args = parser.parse_args(argv)
    # Execute the complete workflow and collect generated file paths.
    outputs = run(args.control_file, netcdf_path=args.netcdf, strict=args.strict)
    # Print one output path per line so shell scripts can capture the run products.
    for key, path in outputs.items():
        print(f"{key}: {path}")
    # Return success to the operating system.
    return 0


# Support direct execution with python -m pyterrel.cli during development.
if __name__ == "__main__":
    # Convert the integer return code into a process exit status.
    raise SystemExit(main())
