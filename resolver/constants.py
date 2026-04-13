"""
Application-wide constants: column mappings, tolerance tables, and fixed values.

Nothing in this module has side-effects; it is safe to import anywhere.
"""

from datetime import datetime

# ---------------------------------------------------------------------------
# Column mappings
# ---------------------------------------------------------------------------

# Maps raw Excel column names (measurement workbook) → human-readable PDF labels.
COLUMN_MAPPING: dict[str, str] = {
    "Auftrag":                          "Order number",
    "Resolvertyp\nBasisdaten-ID":       "Type",
    "Messung am":                       "Test Date [dd.mm.yyyy]",
    "FREQUENZ\nHz":                     "Test Frequency[kHz]",
    "PRUEFSPANNUNG_EFF\nVolt":          "Test Voltage [V]",
    "TRANSFORM\nmin":                   "Transformation Ratio Min",
    "TRANSFORM\nmax":                   "Transformation Ratio Max",
    "PHASENVERSCHIEBUNG \nmin DEG":     "Phase Shift Min [°]",
    "PHASENVERSCHIEBUNG\nmax DEG":      "Phase Shift Max [°]",
    "NULLSPANNUNG\nmax Volt":           "Max Null Voltage[V]",
    "STROMAUFNAHME\nAmp":               "Input current[mA]",
    "WIDERSTAND_EXC\nOhm":             "Rotor [ohm]",
    "WIDERSTAND_COS\nOhm":             "Stator [ohm]",
    "WINKELFEHLER\nmax DEG":           "Accuracy [minute arc]",
    "WINKELFEHLER_SPANNE\nDEG":        "Spread [minute arc]",
    "S/N":                              "Serial Number",
}

# Maps raw column names in the limiting-values workbook → unified internal names.
LIMIT_COLUMN_MAPPING: dict[str, str] = {
    "ResolvertypBasisdaten-ID":         "Type",
    "POLPAARE":                         "Pole pairs",
    "ROTOR_R1R2":                       "Rotor wiring config",
    "DREHSINN":                         "Counting direction",
    "PRUEFSPANNUNG_EFF_V":              "Test Voltage [V]",
    "FREQUENZ_HZ":                      "Test Frequency[kHz]",
    "STROMAUFNAHME_TYP_A":             "Input current[mA]",
    "STROMAUFNAHME_MIN_A":             "Input current Min[mA]",
    "STROMAUFNAHME_MAX_A":             "Input current Max[mA]",
    "TRANSFORM_NOM":                    "Transformation Ratio Nom",
    "TRANSFORM_MIN_PERC":               "Transformation Ratio Min",
    "TRANSFORM_MAX_PERC":               "Transformation Ratio Max",
    "PHASENVERSCHIEBUNG_NOM":           "Phase Shift Nom [°]",
    "PHASENVERSCHIEBUNG_MIN":           "Phase Shift Min [°]",
    "PHASENVERSCHIEBUNG_MAX":           "Phase Shift Max [°]",
    "WINKELFEHLER_ABS":                 "Accuracy [minute arc]",
    "WINKELFEHLER_SPANNE":              "Spread [minute arc]",
    "NULLSPANNUNG_MAX_V":               "Max Null Voltage[V]",
    "ROTORWIDERSTAND_NOM_OHM":         "Rotor [ohm]",
    "ROTORWIDERSTAND_MIN_PERC":        "Rotor [ohm] Min tolerance",
    "ROTORWIDERSTAND_MAX_PERC":        "Rotor [ohm] Max tolerance",
    "STATORWIDERSTAND_NOM_OHM":        "Stator [ohm]",
    "STATORWIDERSTAND_MIN_PERC":       "Stator [ohm] Min tolerance",
    "STATORWIDERSTAND_MAX_PERC":       "Stator [ohm] Max tolerance",
    "HV_WW_VAC":                        "HV W/W [VAC]",
    "HV_WW_A":                          "HV W/W [A]",
    "HV_WG_VAC":                        "HV W/G [VAC]",
    "HV_WG_A":                          "HV W/G [A]",
    "ISOLATIONSWIDERSTAND_WW_VDC":     "Isolation W/W [VDC]",
    "ISOLATIONSWIDERSTAND_WW_OHM":     "Isolation W/W [Ohm]",
    "ISOLATIONSWIDERSTAND_WG_VDC":     "Isolation W/G [VDC]",
    "ISOLATIONSWIDERSTAND_WG_OHM":     "Isolation W/G [Ohm]",
    "HV_MESSZEIT_S":                    "HV Measurement Time [s]",
    "_ROWID":                           "Row ID",
    "BEMERKUNG":                        "Remark",
}

# ---------------------------------------------------------------------------
# Transformation ratio tolerances
# ---------------------------------------------------------------------------

# Default tolerance multipliers applied to the nominal transformation ratio.
DEFAULT_TRANSFORM_TOLERANCE: tuple[float, float] = (0.90, 1.10)

# Resolver types that deviate from the default tolerance.
# Key: resolver type ID — Value: (lower_multiplier, upper_multiplier)
SPECIAL_TOLERANCE_RANGES: dict[str, tuple[float, float]] = {
    "30-1-A01-7":    (0.95, 1.05),
    "30-1-A01-7c":   (0.95, 1.05),
    "21-1-V99":      (0.95, 1.05),
    "21-1-V88":      (0.95, 1.05),
    "21-1-V88cw":    (0.95, 1.05),
    "21-1-V70":      (0.95, 1.05),
    "21-1-V70-01":   (0.95, 1.05),
    "21-1-V50":      (0.95, 1.05),
    "21-1-V50-01":   (0.95, 1.05),
    "21-1-V52":      (0.95, 1.05),
    "21-1-V52-01":   (0.95, 1.05),
    "21-1-V52-01cw": (0.95, 1.05),
    "21-1-V57":      (0.95, 1.05),
    "21-1-S24":      (0.95, 1.05),
    "21-1-V01":      (0.95, 1.05),
    "21-1-S07":      (0.95, 1.05),
    "21-1-K02":      (0.95, 1.05),
    "15-1-K02":      (0.95, 1.05),
    "15-1-S34":      (0.95, 1.05),
    "15-1-V89":      (0.80, 1.20),
    "21-1-A02":      (0.94, 1.06),
}

# ---------------------------------------------------------------------------
# Predefined certificate values
# ---------------------------------------------------------------------------

# Fixed values printed on every certificate regardless of measurement data.
# Date of Issue is captured once at import time so it stays constant within a run.
PREDEFINED_VALUES: dict[str, str] = {
    "Pole pairs":        "(1,2,3,4,5)",
    "Counting direction": "(cw, ccw)",
    "High voltage test": "Passed",
    "Final Inspection QC": "Passed",
    "Date of Issue":     datetime.now().strftime("%d.%m.%Y"),
}

# ---------------------------------------------------------------------------
# Error curve
# ---------------------------------------------------------------------------

EXPECTED_ERROR_CURVE_POINTS: int = 1024
