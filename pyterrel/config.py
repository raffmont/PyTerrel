# Enable postponed evaluation of annotations so type hints remain lightweight at runtime.
from __future__ import annotations

# Import dataclass helpers used to define small structured configuration objects.
from dataclasses import dataclass, field
# Import JSON support for the optional modern configuration format.
import json
# Import Path so every file-system value is handled consistently across platforms.
from pathlib import Path
# Import regular expressions for parsing legacy TERREL assignment records.
import re
# Import Any because legacy configuration values may be strings, booleans, ints, or floats.
from typing import Any

# Match legacy assignments written as ! KEY = VALUE ! or * KEY = VALUE * on any input line.
_ASSIGN_RE = re.compile(r"[!*]\s*([A-Za-z0-9_]+)\s*=\s*(.*?)\s*[!*]")
# Translate common Fortran-style logical tokens into Python booleans.
_BOOL = {"T": True, "TRUE": True, ".TRUE.": True, "F": False, "FALSE": False, ".FALSE.": False}
# List the TERREL terrain database keywords that point to external terrain data files.
_DATA_KEYS = {
    "USGS90",
    "USGS30",
    "ARM3",
    "3CD",
    "DMDF",
    "SRTM1",
    "SRTM3",
    "GTOPO30",
    "USGSLA",
    "NZGEN",
    "GEN",
}


# A terrain file is represented by its legacy kind and a path relative to the configuration file.
@dataclass
class TerrainFile:
    # Store the legacy terrain keyword, for example SRTM3 or GEN.
    kind: str
    # Store the terrain file path exactly after TERREL-style case handling.
    path: Path


# Config collects normalized scalar values and the list of terrain input files.
@dataclass
class Config:
    # Keep the configuration file path so relative paths can be resolved later.
    source: Path
    # Store all scalar control values with upper-case keys for legacy compatibility.
    values: dict[str, Any] = field(default_factory=dict)
    # Store terrain database references separately because multiple entries may share one keyword.
    terrain_files: list[TerrainFile] = field(default_factory=list)

    # Return a raw configuration value using case-insensitive legacy keys.
    def get(self, key: str, default: Any = None) -> Any:
        # Upper-case the requested key because TERREL control files are case-insensitive.
        return self.values.get(key.upper(), default)

    # Return a configuration value as a boolean using TERREL logical syntax.
    def bool(self, key: str, default: bool = False) -> bool:
        # Fetch the raw value first so JSON booleans and legacy text booleans both work.
        val = self.get(key, default)
        # Preserve already parsed JSON or legacy booleans.
        if isinstance(val, bool):
            return val
        # Parse text tokens such as T, F, .TRUE., and .FALSE..
        return _parse_bool(str(val), default)

    # Return a configuration value as an integer, accepting historical float-looking integers.
    def int(self, key: str, default: int = 0) -> int:
        # Fetch the raw value with the caller-provided default.
        val = self.get(key, default)
        # Convert through float first so values such as "5.0" are accepted.
        try:
            return int(float(str(val).strip()))
        # Fall back to the default when the legacy control file contains placeholders.
        except Exception:
            return default

    # Return a configuration value as a floating-point number.
    def float(self, key: str, default: float = 0.0) -> float:
        # Fetch the raw value with the caller-provided default.
        val = self.get(key, default)
        # Convert hemisphere notation such as 14E or 40N into signed numeric values.
        try:
            return float(_strip_hemisphere(str(val)))
        # Fall back to the default when conversion is impossible.
        except Exception:
            return default

    # Return a configuration value as a Path with TERREL-compatible case handling.
    def path(self, key: str, default: str) -> Path:
        # Read the raw path-like value and remove surrounding whitespace.
        raw = str(self.get(key, default)).strip()
        # Apply LCFILES case-folding rules before returning a Path object.
        return _normalize_case(Path(raw), self.bool("LCFILES", True))

    # Return the directory that contains the active configuration file.
    @property
    def base_dir(self) -> Path:
        # Relative TERREL paths are conventionally resolved from the control-file directory.
        return self.source.parent

    # Resolve a possibly relative path against the configuration directory.
    def resolve(self, p: Path) -> Path:
        # Absolute paths are already complete; relative paths inherit the run directory.
        return p if p.is_absolute() else (self.base_dir / p)


# Build the default scalar configuration values used when a file omits optional keys.
def default_values() -> dict[str, Any]:
    # Return a fresh dictionary so each Config instance can be mutated independently.
    return {
        "NTDF": 0,
        "OUTFIL": "terrel.dat",
        "LSTFIL": "terrel.lst",
        "PLTFIL": "qaterr.grd",
        "SAVEFIL": "terrel.sav",
        "PREVFIL": "prev.sav",
        "XYINP": "xyinp.dat",
        "XYOUT": "xyout.dat",
        "LCFILES": True,
        "PMAP": "UTM",
        "UTMHEM": "N",
        "DATUM": "WGS-84",
        "IGRID": 1,
        "IMODEL": 1,
        "IPROC": 2,
        "LXY": False,
        "LINTXY": False,
        "NXYCOL": 4,
        "XYRADKM": 3.0,
        "LVOIDFIL": False,
        "ITHRES": 75,
        "LCOAST": False,
        "LBLNREAD": False,
        "LRAWECHO": False,
        "NX": 0,
        "NY": 0,
        "DGRIDKM": None,
        "SIZEK": None,
        "XORIGKM": 0.0,
        "YORIGKM": 0.0,
        "XORGKM": 0.0,
        "YORGKM": 0.0,
        "IUTMZN": None,
        "ORIGIN_LONGITUDE": None,
        "ORIGIN_LATITUDE": None,
    }


# Parse a text logical token into a Python boolean.
def _parse_bool(text: str, default: bool = False) -> bool:
    # Normalize whitespace and case before consulting the token table.
    return _BOOL.get(text.strip().upper(), default)


# Convert optional N/S/E/W suffixes into signed numeric text.
def _strip_hemisphere(text: str) -> str:
    # Remove leading and trailing whitespace from the value.
    t = text.strip()
    # Return empty text unchanged so the caller can decide how to handle it.
    if not t:
        return t
    # Inspect only the final character because TERREL stores hemisphere as a suffix.
    hemi = t[-1:].upper()
    # Southern and western hemispheres are negative by convention.
    if hemi in {"S", "W"}:
        return "-" + t[:-1].strip()
    # Northern and eastern hemispheres are positive and therefore need no sign.
    if hemi in {"N", "E"}:
        return t[:-1].strip()
    # Values without a hemisphere suffix are returned unchanged.
    return t


# Parse a scalar assignment value from a legacy control file.
def _parse_value(raw: str) -> Any:
    # Remove whitespace and optional string quotes.
    raw = raw.strip().strip('"').strip("'")
    # Preserve empty assignments as empty strings.
    if raw == "":
        return ""
    # Normalize booleans through the legacy token map.
    upper = raw.upper()
    # Return Python booleans for recognized logical tokens.
    if upper in _BOOL:
        return _BOOL[upper]
    # Try numeric parsing while preserving non-numeric file names and labels.
    try:
        # Floats are needed for decimals, exponents, and hemisphere-suffixed coordinates.
        if any(c in raw for c in ".Ee") or raw[-1:].upper() in {"N", "S", "E", "W"}:
            return float(_strip_hemisphere(raw))
        # Plain integer tokens become int values.
        return int(raw)
    # Return the cleaned string when numeric parsing fails.
    except Exception:
        return raw.strip()


# Apply TERREL's historical filename case convention.
def _normalize_case(path: Path, lower: bool) -> Path:
    # Empty paths should remain empty rather than becoming the current directory.
    if str(path) == "":
        return path
    # Convert the complete path text, matching the old LCFILES behavior.
    s = str(path)
    # LCFILES true means lower-case filenames; false means upper-case filenames.
    return Path(s.lower() if lower else s.upper())


# Flatten common JSON configuration sections into TERREL-style upper-case keys.
def _flatten_json_values(data: dict[str, Any]) -> tuple[dict[str, Any], list[TerrainFile]]:
    # Start from the same defaults used by the legacy parser.
    values = default_values()
    # Prepare the terrain list that will be populated from JSON arrays or mappings.
    terrain: list[TerrainFile] = []
    # Accept either a top-level "values" object or direct top-level key-value pairs.
    scalar_source = data.get("values", data)
    # Copy scalar values while skipping nested sections handled below.
    for key, value in scalar_source.items():
        # Skip known nested JSON sections so they are not treated as scalar TERREL keys.
        if key.lower() in {"terrain_files", "terrain", "grid", "projection", "output", "values"}:
            continue
        # Store keys in upper case for compatibility with Config.get().
        values[key.upper()] = value
    # Merge a readable "grid" section into legacy grid keys.
    grid_section = data.get("grid", {})
    # Support a nested geographic origin for readability, for example
    # {"origin": {"longitude": 14.25, "latitude": 40.85}}.
    origin_section = grid_section.get("origin", {}) if isinstance(grid_section, dict) else {}
    # Store nested longitude under an explicit non-legacy key to avoid confusing it with projection RLON0.
    if isinstance(origin_section, dict) and "longitude" in origin_section:
        values["ORIGIN_LONGITUDE"] = origin_section["longitude"]
    # Store nested latitude under an explicit non-legacy key to avoid confusing it with projection RLAT0.
    if isinstance(origin_section, dict) and "latitude" in origin_section:
        values["ORIGIN_LATITUDE"] = origin_section["latitude"]
    # Iterate over all grid keys after the optional nested origin has been handled.
    for key, value in grid_section.items():
        # The nested origin object is decomposed above and should not become a scalar value.
        if key.lower() == "origin":
            continue
        # Examples include nx, ny, dgridkm, xorigkm, yorigkm, longitude, and latitude.
        values[key.upper()] = value
    # Merge a readable "projection" section into legacy projection keys.
    for key, value in data.get("projection", {}).items():
        # Examples include pmap, iutmzn, utmhem, datum, rlat0, and rlon0.
        values[key.upper()] = value
    # Merge a readable "output" section into legacy output filename keys.
    for key, value in data.get("output", {}).items():
        # Examples include outfil, lstfil, pltfil, savefil, xyout, and netcdf.
        values[key.upper()] = value
    # Read terrain file entries from either "terrain_files" or "terrain".
    terrain_entries = data.get("terrain_files", data.get("terrain", []))
    # Allow a dictionary form such as {"SRTM3": "n40e014.hgt"} for compact configs.
    if isinstance(terrain_entries, dict):
        terrain_entries = [{"kind": k, "path": v} for k, v in terrain_entries.items()]
    # Iterate over each normalized terrain entry.
    for entry in terrain_entries:
        # Support object entries with explicit kind/path fields.
        if isinstance(entry, dict):
            kind = str(entry.get("kind", entry.get("type", ""))).upper()
            path = entry.get("path", entry.get("file", ""))
        # Support two-item arrays such as ["SRTM3", "n40e014.hgt"].
        elif isinstance(entry, (list, tuple)) and len(entry) >= 2:
            kind = str(entry[0]).upper()
            path = entry[1]
        # Reject unrecognized entries with a clear error.
        else:
            raise ValueError(f"Invalid terrain entry in JSON configuration: {entry!r}")
        # Validate that the terrain kind is non-empty.
        if not kind:
            raise ValueError(f"Terrain entry is missing a kind/type: {entry!r}")
        # Apply LCFILES case handling to the JSON-provided path.
        terrain.append(TerrainFile(kind, _normalize_case(Path(str(path)), bool(values.get("LCFILES", True)))))
    # Return the scalar value map and terrain file list.
    return values, terrain


# Read a modern JSON configuration file.
def read_json_config(path: str | Path) -> Config:
    # Convert the incoming path-like value into a Path object.
    src = Path(path)
    # Parse the JSON text using the standard library for reproducibility.
    data = json.loads(src.read_text(encoding="utf-8"))
    # Require the JSON root to be an object because the schema is key based.
    if not isinstance(data, dict):
        raise ValueError("JSON configuration root must be an object")
    # Convert readable JSON sections into the internal TERREL-compatible representation.
    values, terrain = _flatten_json_values(data)
    # Return a Config object that the rest of the program can use unchanged.
    return Config(source=src, values=values, terrain_files=terrain)


# Read a legacy TERREL text control file.
def read_legacy_control_file(path: str | Path) -> Config:
    # Convert the incoming path-like value into a Path object.
    src = Path(path)
    # Start from documented defaults so sparse control files still run.
    values = default_values()
    # Prepare the terrain list that will be populated from database assignment lines.
    terrain: list[TerrainFile] = []
    # Read with replacement to survive historical encodings and damaged comments.
    text = src.read_text(errors="replace")
    # Process the file line by line because legacy assignments may be embedded in comments.
    for line in text.splitlines():
        # Find every assignment delimited by ! or * in the current line.
        for match in _ASSIGN_RE.finditer(line):
            # Normalize the key to TERREL's case-insensitive upper-case form.
            key = match.group(1).upper()
            # Parse the raw value into bool/int/float/string when possible.
            val = _parse_value(match.group(2))
            # Terrain database keys are stored as repeatable terrain file records.
            if key in _DATA_KEYS:
                terrain.append(
                    TerrainFile(key, _normalize_case(Path(str(val)), bool(values.get("LCFILES", True))))
                )
            # All other keys are scalar configuration values.
            else:
                values[key] = val
    # Return the parsed legacy configuration.
    return Config(source=src, values=values, terrain_files=terrain)


# Read either a legacy control file or a JSON configuration file.
def read_control_file(path: str | Path) -> Config:
    # Convert once to simplify suffix inspection.
    src = Path(path)
    # Dispatch to the JSON reader when the extension is .json.
    if src.suffix.lower() == ".json":
        return read_json_config(src)
    # Use the legacy parser for all historical TERREL input files.
    return read_legacy_control_file(src)
