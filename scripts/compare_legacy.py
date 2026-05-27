#!/usr/bin/env python3
# Enable postponed evaluation of annotations.
from __future__ import annotations

# Import sys for command-line argument access.
import sys
# Import NumPy for vectorized difference statistics.
import numpy as np

# Provide a compact usage message for incorrect invocations.
USAGE = """Compare two whitespace/tabular terrain outputs by elevation column.

Usage:
    python scripts/compare_legacy.py old_terrel.dat new_terrel.dat
"""


# Load the last numeric column from a whitespace-delimited text file.
def load_last_column(path: str) -> np.ndarray:
    # Accumulate values in a Python list before creating a NumPy array.
    vals = []
    # Open with replacement so historical encodings do not stop validation.
    with open(path, errors="replace") as file:
        # Process one line at a time for low memory use.
        for line in file:
            # Split the row into whitespace-delimited fields.
            parts = line.split()
            # Skip blank rows and comment rows.
            if not parts or parts[0].startswith("#"):
                continue
            # Try to parse the last column as a floating-point elevation.
            try:
                vals.append(float(parts[-1]))
            # Ignore headers and other non-numeric rows.
            except ValueError:
                pass
    # Return the collected values as a NumPy vector.
    return np.asarray(vals, dtype=float)


# Execute the command-line comparison.
def main() -> int:
    # Require exactly two file arguments.
    if len(sys.argv) != 3:
        print(USAGE)
        return 2
    # Load elevation values from the reference output.
    reference = load_last_column(sys.argv[1])
    # Load elevation values from the candidate output.
    candidate = load_last_column(sys.argv[2])
    # Compare only the overlapping number of rows.
    n = min(reference.size, candidate.size)
    # Fail when no numeric rows can be compared.
    if n == 0:
        print("No comparable numeric rows found")
        return 1
    # Compute candidate-minus-reference differences.
    diff = candidate[:n] - reference[:n]
    # Print the number of rows included in the comparison.
    print(f"rows compared: {n}")
    # Print the mean signed difference.
    print(f"mean difference: {np.nanmean(diff):.6g}")
    # Print the root mean square error.
    print(f"rmse: {np.sqrt(np.nanmean(diff * diff)):.6g}")
    # Print the maximum absolute difference.
    print(f"max abs difference: {np.nanmax(np.abs(diff)):.6g}")
    # Return success after printing statistics.
    return 0


# Run main() when the file is executed as a script.
if __name__ == "__main__":
    # Convert the return code into a process exit status.
    raise SystemExit(main())
