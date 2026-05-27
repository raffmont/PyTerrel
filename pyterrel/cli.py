# Enable postponed evaluation of annotations.
from __future__ import annotations

# Import argparse for a standard command-line interface.
import argparse
# Import sys so errors can be written to stderr without tracebacks in normal CLI use.
import sys
# Import the package version printed by --version.
from . import __version__
# Import the configuration reader for validate-only workflows.
from .config import read_control_file
# Import the high-level runner that performs the terrain workflow.
from .runner import run
# Import validation helpers for production pre-flight checks.
from .validation import validate_config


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
    # Support a validate-only mode for CI and operational pre-flight checks.
    parser.add_argument("--validate", action="store_true", help="Validate configuration and exit without writing outputs")
    # Provide a standard version flag for reproducible command logs.
    parser.add_argument("--version", action="version", version=f"PyTerrel {__version__}")
    # Parse the provided argv list, or sys.argv when argv is None.
    args = parser.parse_args(argv)
    # Convert expected runtime failures into concise CLI diagnostics.
    try:
        # Validate-only mode is useful before launching long workflow chains.
        if args.validate:
            # Read the configuration using the same dispatcher as production runs.
            cfg = read_control_file(args.control_file)
            # Execute validation with the caller-selected strictness level.
            issues = validate_config(cfg, strict=args.strict)
            # Print every validation issue in a stable format.
            for issue in issues:
                print(f"{issue.severity.upper()}: {issue.message}")
            # Return failure when any validation error was found.
            return 1 if any(issue.severity == "error" for issue in issues) else 0
        # Execute the complete workflow and collect generated file paths.
        outputs = run(args.control_file, netcdf_path=args.netcdf, strict=args.strict)
    # Report failures without exposing a traceback unless users rerun under a debugger.
    except Exception as exc:
        # Prefix with the program name so logs remain understandable when many tools run together.
        print(f"pyterrel: error: {exc}", file=sys.stderr)
        # Return the conventional command-line error code for bad input or runtime failure.
        return 2
    # Print one output path per line so shell scripts can capture the run products.
    for key, path in outputs.items():
        print(f"{key}: {path}")
    # Return success to the operating system.
    return 0


# Support direct execution with python -m pyterrel.cli during development.
if __name__ == "__main__":
    # Convert the integer return code into a process exit status.
    raise SystemExit(main())
