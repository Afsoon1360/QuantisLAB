"""Named sheets of the ICP-OES instrument export (source.xlsx), per spec v2.1 §2.1."""

PARSER_VERSION = "imports-parser-0.1.0"

# The nine named sheets the instrument export may contain. Emptiness of a sheet is
# informational, never a blocking error (spec v2.1 §6.2, A01).
EXPECTED_SHEETS = (
    "Corrected Intensities",
    "Corrected Intensities RSDs",
    "Conc. in Calib Units",
    "Conc. in Calib Units RSDs",
    "Conc. in Sample Units",
    "Conc. in Sample Units RSDs",
    "Internal Standards",
    "Calibration Curves",
    "QC",
)

# Sheets that may carry measurement columns (element + wavelength + unit headers).
MEASUREMENT_SHEETS = EXPECTED_SHEETS

# Device-level columns kept verbatim; their meaning is never interpreted here.
DEVICE_FIELD_LABELS = (
    "Sample Id",
    "R",
    "Acquisition Time",
    "QC Status",
    "Dataset File",
    "Method File",
)

# Safety limits for structural parsing. A file above these limits is reported as a
# structural error instead of being silently truncated.
MAX_ROWS_PER_SHEET = 50_000
MAX_COLUMNS_PER_SHEET = 2_000

# A row is treated as a repeated header row only when at least this many cells
# parse as "Element wavelength (unit)" headers.
MIN_HEADER_CELLS = 3
