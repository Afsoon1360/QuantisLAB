"""Named sheets of the ICP-OES instrument export (source.xlsx), per spec v2.1 §2.1."""

PARSER_VERSION = "imports-parser-0.1.0"

# Row kinds a reading may take. ``unknown`` is the default and the kind is never
# inferred from a sample name or prefix (002 FR-001, FR-005): it comes from an explicit
# instrument column or from a recorded expert decision.
KIND_UNKNOWN = "unknown"
KIND_SAMPLE = "sample"
KIND_BLANK = "blank"
KIND_CALIBRATION_STANDARD = "calibration_standard"
KIND_ICV_CCV = "icv_ccv"
KIND_CRM_LCS = "crm_lcs"
KIND_MS_MSD = "ms_msd"
KIND_DUPLICATE = "duplicate"
KIND_STRUCTURAL = "structural"

ROW_KINDS = (
    KIND_SAMPLE,
    KIND_BLANK,
    KIND_CALIBRATION_STANDARD,
    KIND_ICV_CCV,
    KIND_CRM_LCS,
    KIND_MS_MSD,
    KIND_DUPLICATE,
    KIND_STRUCTURAL,
    KIND_UNKNOWN,
)

KIND_LABELS = {
    KIND_SAMPLE: "نمونه",
    KIND_BLANK: "بلنک",
    KIND_CALIBRATION_STANDARD: "استاندارد کالیبراسیون",
    KIND_ICV_CCV: "ICV/CCV",
    KIND_CRM_LCS: "CRM/LCS",
    KIND_MS_MSD: "MS/MSD",
    KIND_DUPLICATE: "تکرار",
    KIND_STRUCTURAL: "ردیف ساختاری",
    KIND_UNKNOWN: "نامشخص",
}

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
