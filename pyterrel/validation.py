# Enable postponed evaluation of annotations so the module remains light on Python 3.10+.
from __future__ import annotations

# Import dataclass for structured validation results.
from dataclasses import dataclass
# Import Config because validation operates on normalized TERREL/JSON settings.
from .config import Config
# Import grid helpers so validation uses the same projection rules as production runs.
from .grid import build_grid


# Store one validation finding in a stable, testable representation.
@dataclass(frozen=True)
class ValidationIssue:
    # Severity is either "error" or "warning".
    severity: str
    # Message is written for users, not only developers.
    message: str


# Validate a configuration without writing any output files.
def validate_config(cfg: Config, strict: bool = False) -> list[ValidationIssue]:
    # Collect all findings so users can fix several issues in one edit cycle.
    issues: list[ValidationIssue] = []
    # Check grid dimensions before attempting to allocate arrays.
    if cfg.int("NX", 0) <= 0:
        issues.append(ValidationIssue("error", "NX must be a positive integer"))
    # Check the y dimension independently for precise diagnostics.
    if cfg.int("NY", 0) <= 0:
        issues.append(ValidationIssue("error", "NY must be a positive integer"))
    # Check that at least one supported cell-size key is present.
    if cfg.get("DGRIDKM", cfg.get("SIZEK", cfg.get("SIZEKM", None))) in (None, ""):
        issues.append(ValidationIssue("error", "DGRIDKM, SIZEK, or SIZEKM must be configured"))
    # Warn when no terrain files are configured because the run will produce TERDEF/default terrain.
    if not cfg.terrain_files:
        issues.append(ValidationIssue("warning", "No terrain files are configured; output will use TERDEF or missing values"))
    # Validate terrain file references without forcing every staged migration format to exist.
    for terrain_file in cfg.terrain_files:
        # Resolve relative paths exactly as a production run would.
        path = cfg.resolve(terrain_file.path)
        # Missing terrain files are warnings in permissive mode and errors in strict mode.
        if not path.exists():
            severity = "error" if strict else "warning"
            issues.append(ValidationIssue(severity, f"Terrain file does not exist: {path}"))
    # Try to build the grid to validate projection and geographic-origin settings together.
    try:
        build_grid(cfg)
    # Convert grid construction failures into validation errors.
    except Exception as exc:
        issues.append(ValidationIssue("error", f"Grid/projection validation failed: {exc}"))
    # Return the complete finding list for CLI and tests.
    return issues


# Raise ValueError when validation found an error.
def raise_for_errors(issues: list[ValidationIssue]) -> None:
    # Extract only fatal findings.
    errors = [issue.message for issue in issues if issue.severity == "error"]
    # Leave successful or warning-only validations untouched.
    if not errors:
        return
    # Combine messages in deterministic order for reproducible failures.
    raise ValueError("Configuration validation failed: " + "; ".join(errors))
