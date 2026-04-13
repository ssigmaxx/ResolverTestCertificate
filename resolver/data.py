"""
Data loading and value-formatting utilities.

All functions in this module are pure (no GUI / tkinter dependency).
Callers are responsible for handling exceptions and presenting errors to users.
"""

from __future__ import annotations

import os

import pandas as pd

from .constants import (
    DEFAULT_TRANSFORM_TOLERANCE,
    LIMIT_COLUMN_MAPPING,
    SPECIAL_TOLERANCE_RANGES,
)


# ---------------------------------------------------------------------------
# Value helpers
# ---------------------------------------------------------------------------

def get_transform_tolerance(resolver_type: str) -> tuple[float, float]:
    """Return the transformation-ratio tolerance multipliers for *resolver_type*.

    Parameters
    ----------
    resolver_type : str
        Resolver type identifier (e.g. ``'21-1-V99'``).

    Returns
    -------
    tuple[float, float]
        ``(lower_multiplier, upper_multiplier)`` applied to the nominal value.
        Falls back to :data:`~resolver.constants.DEFAULT_TRANSFORM_TOLERANCE`
        for unknown types.
    """
    return SPECIAL_TOLERANCE_RANGES.get(resolver_type, DEFAULT_TRANSFORM_TOLERANCE)


def convert_to_float_list(data_str: str) -> list[float]:
    """Parse a semicolon-separated string of numbers into a list of floats.

    Decimal commas are normalised to decimal points before parsing.
    Non-numeric tokens are silently skipped.

    Parameters
    ----------
    data_str : str
        Raw string, e.g. ``"1.2;2.4;3.6"`` or ``"1,2;2,4;3,6"``.

    Returns
    -------
    list[float]
    """
    result: list[float] = []
    for token in str(data_str).split(";"):
        try:
            result.append(float(token.strip().replace(",", ".")))
        except ValueError:
            pass
    return result


def format_value(param: str, value: object) -> int | float | str:
    """Convert a raw Excel cell value to a display-ready scalar.

    Unit conversions applied:

    * Frequency ``FREQUENZ\\nHz``                  → Hz ÷ 1 000 (kHz)
    * Angle error / spread ``WINKELFEHLER…``       → degrees × 60 (arc minutes)
    * Input current ``STROMAUFNAHME\\nAmp``         → amperes × 1 000 (mA)

    Parameters
    ----------
    param : str
        Raw Excel column name used to select the conversion.
    value : object
        Raw cell value.

    Returns
    -------
    int | float | str
    """
    if param in ("S/N", "Auftrag"):
        try:
            return int(float(value))  # type: ignore[arg-type]
        except (ValueError, TypeError):
            return value  # type: ignore[return-value]

    try:
        val = float(value)  # type: ignore[arg-type]
    except (ValueError, TypeError):
        return value  # type: ignore[return-value]

    if param == "FREQUENZ\nHz":
        return round(val / 1_000, 3)
    if param in ("WINKELFEHLER\nmax DEG", "WINKELFEHLER_SPANNE\nDEG"):
        return round(val * 60, 3)
    if param == "STROMAUFNAHME\nAmp":
        return round(val * 1_000, 3)
    return round(val, 3)


# ---------------------------------------------------------------------------
# Data loaders
# ---------------------------------------------------------------------------

def load_limiting_values(path: str) -> pd.DataFrame:
    """Load the limiting-values reference workbook and normalise column names.

    Parameters
    ----------
    path : str
        Absolute path to the Excel workbook.

    Returns
    -------
    pd.DataFrame
        DataFrame with columns renamed according to
        :data:`~resolver.constants.LIMIT_COLUMN_MAPPING`.

    Raises
    ------
    FileNotFoundError
        When *path* does not exist.
    """
    if not os.path.exists(path):
        raise FileNotFoundError(f"Limiting values file not found: {path}")
    df = pd.read_excel(path, engine="openpyxl")
    return df.rename(columns=LIMIT_COLUMN_MAPPING)


def get_limiting_values_row(limit_df: pd.DataFrame, resolver_type: str) -> pd.Series:
    """Retrieve the specification row for *resolver_type*.

    Parameters
    ----------
    limit_df : pd.DataFrame
        Loaded limiting-values DataFrame (from :func:`load_limiting_values`).
    resolver_type : str
        Resolver type identifier to look up.

    Returns
    -------
    pd.Series
        First matching row, or an empty Series if the type is not found.
    """
    matches = limit_df[limit_df["Type"] == resolver_type]
    return matches.iloc[0] if not matches.empty else pd.Series(dtype=float)


def load_company_database(path: str) -> pd.DataFrame:
    """Load the company (Firmenname) database.

    Returns an empty DataFrame (rather than raising) when the file is absent
    or cannot be read, because the database is non-critical — the application
    can operate without previously saved company parameters.

    Parameters
    ----------
    path : str
        Absolute path to the Excel workbook.

    Returns
    -------
    pd.DataFrame
    """
    if not os.path.exists(path):
        return pd.DataFrame()
    try:
        return pd.read_excel(path, engine="openpyxl")
    except Exception as exc:  # noqa: BLE001
        print(f"Warning: could not load company database ({path}): {exc}")
        return pd.DataFrame()
