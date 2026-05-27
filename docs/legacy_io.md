# Legacy input and output compatibility

PyTerrel preserves the practical parts of the legacy TERREL control-file interface while remaining an independently authored Python project.

## Input syntax

Legacy assignments are parsed when they appear between `!` or `*` markers:

```text
! NX = 100 !
! NY = 80 !
! DGRIDKM = 1.0 !
! OUTFIL = terrel.dat !
1 !SRTM3 = ./data/N40E014.hgt ! !END!
```

Keys are case-insensitive. Common Fortran logical tokens such as `T`, `F`, `.TRUE.`, and `.FALSE.` are converted to Python booleans.

## Supported scalar keys

The current implementation recognizes common grid, projection, output, and receptor keys including:

- `NX`, `NY`, `DGRIDKM`, `SIZEK`, `SIZEKM`
- `XORIGKM`, `YORIGKM`, `XORGKM`, `YORGKM`
- `ORIGIN_LONGITUDE`, `ORIGIN_LATITUDE`, `LON`, `LAT`, `XORIGDEG`, `YORIGDEG`
- `PMAP`, `IUTMZN`, `IZONE`, `UTMHEM`, `DATUM`
- `OUTFIL`, `LSTFIL`, `PLTFIL`, `SAVEFIL`, `XYINP`, `XYOUT`
- `LCFILES`, `LXY`, `NXYCOL`, `XYRADKM`, `TERDEF`

## Supported terrain records

Implemented readers:

- `SRTM1`, `SRTM3`: SRTM HGT tiles.
- `GEN`, `NZGEN`: simple numeric text triples.

Other historical terrain keywords are parsed and reported as unsupported until independent readers are implemented.

## Output files

PyTerrel writes:

- main terrain ASCII file (`OUTFIL`);
- diagnostic list file (`LSTFIL`);
- Surfer ASCII grid (`PLTFIL`);
- Python pickle save file (`SAVEFIL`);
- optional receptor elevation file (`XYOUT`) when `LXY` is true.

The output is intentionally simple, documented, and stable for downstream Python/GIS workflows. It is not a byte-for-byte reproduction of any historical binary or formatted output.
