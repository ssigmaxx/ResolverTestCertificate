"""
PDF certificate generation.

This module is intentionally free of any tkinter / GUI dependency.
All user interaction (file dialogs, rename prompts, confirmations) is handled
by the caller (see :mod:`resolver.gui.app`).  Errors that prevent processing a
single serial number are collected and returned as warnings so the caller can
decide how to surface them; fatal errors raise exceptions.
"""

from __future__ import annotations

import os
import tempfile
from collections.abc import Callable

import pandas as pd
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from .config import AppConfig
from .constants import (
    COLUMN_MAPPING,
    EXPECTED_ERROR_CURVE_POINTS,
    PREDEFINED_VALUES,
)
from .data import (
    convert_to_float_list,
    format_value,
    get_limiting_values_row,
    get_transform_tolerance,
    load_company_database,
    load_limiting_values,
)
from .plots import plot_combined_error_signal, plot_error_signal, plot_fft


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def generate_certificate(
    excel_path: str,
    serial_numbers: list[str],
    selected_params: list[str],
    pdf_save_path: str,
    min_harmonic: int,
    max_harmonic: int,
    config: AppConfig,
    company_name: str | None = None,
    type_overrides: dict[str, str] | None = None,
    confirm_param_override: Callable[[str], bool] | None = None,
    on_company_db_updated: Callable[[pd.DataFrame], None] | None = None,
) -> list[str]:
    """Generate a PDF resolver test certificate.

    For each serial number a dedicated page is rendered containing the
    selected measurement parameters, limit annotations, error-signal plot,
    and FFT spectrum.  When more than one serial number is processed a final
    comparison page is appended.

    Parameters
    ----------
    excel_path : str
        Path to the measurement results Excel workbook.
    serial_numbers : list[str]
        Serial numbers to include in the certificate.
    selected_params : list[str]
        Raw column keys (from :data:`~resolver.constants.COLUMN_MAPPING`) to
        display on each certificate page.
    pdf_save_path : str
        Destination path for the generated PDF.
    min_harmonic : int
        Lowest harmonic index shown in the FFT chart.
    max_harmonic : int
        Highest harmonic index shown in the FFT chart.
    config : AppConfig
        Application configuration carrying resource paths.
    company_name : str | None
        Customer company name — used for the company database update.
    type_overrides : dict[str, str] | None
        Mapping of ``serial_number → new_type_label`` for any resolver types
        the user wants renamed on the PDF.
    confirm_param_override : Callable[[str], bool] | None
        Called with the company name when its saved parameters differ from the
        current selection.  Should return ``True`` to overwrite the saved set.
        When ``None`` the existing parameters are always preserved.
    on_company_db_updated : Callable[[pd.DataFrame], None] | None
        Called with the updated company DataFrame after a successful database
        write.  Allows the GUI to refresh its in-memory state.

    Returns
    -------
    list[str]
        Warning messages for serial numbers that were skipped (e.g. not found
        in the workbook, or with unexpected data).  An empty list means all
        serial numbers were processed successfully.

    Raises
    ------
    FileNotFoundError
        When *excel_path* or the limiting-values file cannot be found.
    Exception
        Any unrecoverable error during PDF rendering is re-raised to the caller.
    """
    type_overrides = type_overrides or {}
    warnings: list[str] = []
    temp_files: list[str] = []

    data = pd.read_excel(excel_path, engine="openpyxl")
    limit_df = load_limiting_values(config.limit_values_path)

    error_curve_lists: list[list[float]] = []
    valid_sns: list[str] = []

    pdf = canvas.Canvas(pdf_save_path, pagesize=A4)
    width, height = A4
    first_page = True

    try:
        for sn in serial_numbers:
            row = _find_row(data, sn)
            if row is None:
                warnings.append(f"S/N {sn}: not found in workbook — skipped.")
                continue

            rtype = row["Resolvertyp\nBasisdaten-ID"].values[0]
            display_type = type_overrides.get(sn, rtype)
            limit_row = get_limiting_values_row(limit_df, rtype)

            fehler_str = row["FEHLERKURVE_ARCMIN\nAngular Measure"].values[0]
            fehler_list = convert_to_float_list(fehler_str)
            if len(fehler_list) != EXPECTED_ERROR_CURVE_POINTS:
                warnings.append(
                    f"S/N {sn}: expected {EXPECTED_ERROR_CURVE_POINTS} error points, "
                    f"got {len(fehler_list)} — skipped."
                )
                continue

            error_curve_lists.append(fehler_list)
            valid_sns.append(sn)

            if not first_page:
                pdf.showPage()
            first_page = False

            err_png = _temp_png(f"err_{sn}")
            fft_png = _temp_png(f"fft_{sn}")
            temp_files += [err_png, fft_png]

            plot_error_signal(fehler_list, sn, err_png)
            plot_fft(fehler_list, sn, fft_png, min_harmonic, max_harmonic)

            _render_certificate_page(
                pdf=pdf,
                width=width,
                height=height,
                sn=sn,
                row=row,
                rtype=rtype,
                display_type=display_type,
                limit_row=limit_row,
                selected_params=selected_params,
                logo_path=config.logo_path,
                err_png=err_png,
                fft_png=fft_png,
            )

        # Comparison page (multi-SN only)
        if len(valid_sns) > 1:
            combined_png = _temp_png("combined")
            temp_files.append(combined_png)
            plot_combined_error_signal(error_curve_lists, valid_sns, combined_png)

            pdf.showPage()
            pdf.setFont("Helvetica-Bold", 26)
            pdf.drawString(70, height - 50, "Comparison of Error Signals")
            pdf.drawImage(combined_png, 50, height / 2 - 2.5, width - 100, height / 2.5)
            pdf.setFont("Helvetica-Bold", 12)
            pdf.drawString(50, height / 2 - 50, "Note:")
            _add_footer(pdf, width, height)

        pdf.save()

    finally:
        for tmp in temp_files:
            if os.path.exists(tmp):
                os.remove(tmp)

    # Update company database after successful PDF save
    if company_name and company_name.strip():
        _update_company_database(
            path=config.firmenname_database_path,
            company_name=company_name.strip(),
            selected_params=selected_params,
            confirm_override=confirm_param_override,
            on_updated=on_company_db_updated,
        )

    return warnings


# ---------------------------------------------------------------------------
# Private — page rendering
# ---------------------------------------------------------------------------

def _render_certificate_page(
    pdf: canvas.Canvas,
    width: float,
    height: float,
    sn: str,
    row: pd.DataFrame,
    rtype: str,
    display_type: str,
    limit_row: pd.Series,
    selected_params: list[str],
    logo_path: str,
    err_png: str,
    fft_png: str,
) -> None:
    """Render one certificate page onto *pdf*."""
    # Logo (top-right)
    if os.path.exists(logo_path):
        pdf.drawImage(logo_path, width - 150, height - 100, width=100, height=50)

    # Title
    pdf.setFont("Helvetica-Bold", 26)
    pdf.drawString(50, height - 130, "Resolver Test Certificate")

    y = height - 200
    x = 50

    # ---- Resolver info section ----
    pdf.setFont("Helvetica-Bold", 10)
    pdf.drawString(x, y, "Resolver")
    y -= 20

    for param in _RESOLVER_PARAMS:
        if param not in selected_params:
            continue
        label = COLUMN_MAPPING.get(param, param)
        if param == "Resolvertyp\nBasisdaten-ID":
            val: object = display_type
        else:
            val = format_value(param, row[param].values[0])
            if param == "Messung am":
                try:
                    val = pd.to_datetime(val).strftime("%d.%m.%Y")
                except Exception:  # noqa: BLE001
                    pass
        pdf.setFont("Helvetica", 9)
        pdf.drawString(x, y, f"{label}: {val}")
        y -= 20

    # ---- Electrical values section ----
    y -= 20
    pdf.setFont("Helvetica-Bold", 10)
    pdf.drawString(x, y, "Electrical values")
    y -= 20

    transform_nom = _safe_float(limit_row, "Transformation Ratio Nom")
    phase_nom = _safe_float(limit_row, "Phase Shift Nom [°]")

    for param in _ELECTRICAL_PARAMS:
        if param not in selected_params:
            continue
        label = COLUMN_MAPPING.get(param, param)
        val = format_value(param, row[param].values[0])
        display = _annotate_electrical(param, val, rtype, limit_row, transform_nom, phase_nom)
        pdf.setFont("Helvetica", 9)
        pdf.drawString(x, y, f"{label}: {display}")
        y -= 20

    # ---- DC Resistance section ----
    y -= 20
    pdf.setFont("Helvetica-Bold", 10)
    pdf.drawString(x, y, "DC Resistance")
    y -= 20

    rotor_val = round(float(row["WIDERSTAND_EXC\nOhm"].values[0]), 1)
    stator_val = round(float(row["WIDERSTAND_COS\nOhm"].values[0]), 1)

    pdf.setFont("Helvetica", 9)
    pdf.drawString(x + 10, y, f"Rotor: {_annotate_resistance(rotor_val, limit_row, 'Rotor [ohm]')}")
    y -= 20
    pdf.drawString(x + 10, y, f"Stator: {_annotate_resistance(stator_val, limit_row, 'Stator [ohm]')}")
    y -= 20

    # ---- Other predefined fields ----
    for field in ("Pole pairs", "Counting direction", "High voltage test"):
        if field == "High voltage test":
            display = PREDEFINED_VALUES[field]
        else:
            excel_val = limit_row[field] if field in limit_row.index else "N/A"
            display = f"{excel_val} {PREDEFINED_VALUES[field]}"
        pdf.setFont("Helvetica", 9)
        pdf.drawString(x, y, f"{field}: {display}")
        y -= 20

    # ---- QC stamp (bottom-right) ----
    qc_x = width - 200
    qc_y = 120
    pdf.setFont("Helvetica", 9)
    pdf.drawString(qc_x, qc_y, f"Final Inspection QC: {PREDEFINED_VALUES['Final Inspection QC']}")
    pdf.drawString(qc_x, qc_y - 20, f"Date of Issue: {PREDEFINED_VALUES['Date of Issue']}")
    pdf.setFont("Helvetica", 5)
    pdf.drawString(qc_x, qc_y - 40, "Certificate is valid without a signature.")

    # ---- Plots (right half) ----
    gx = width / 2
    gy = height - 200
    gw = (width / 2) - 80
    gh = height / 4

    pdf.setFont("Helvetica-Bold", 9)
    pdf.drawString(gx, gy, "Error Signal")
    pdf.drawImage(err_png, gx - 80, gy - gh - 20, gw + 150, gh)

    pdf.setFont("Helvetica-Bold", 9)
    pdf.drawString(gx, gy - gh - 40, "Harmonics (Ripple)")
    pdf.drawImage(fft_png, gx - 80, gy - 2 * gh - 60, gw + 140, gh)

    _add_footer(pdf, width, height)


# ---------------------------------------------------------------------------
# Private — annotation helpers
# ---------------------------------------------------------------------------

def _annotate_electrical(
    param: str,
    val: object,
    rtype: str,
    limit_row: pd.Series,
    transform_nom: float | None,
    phase_nom: float | None,
) -> str:
    """Build the display string for an electrical parameter, appending limit info."""
    # Look up the ideal/limit value from the limiting-values row
    mapped = COLUMN_MAPPING.get(param, param)
    ideal = None
    if mapped in limit_row.index:
        ideal = limit_row[mapped]
    elif param in limit_row.index:
        ideal = limit_row[param]

    if param == "TRANSFORM\nmin" and transform_nom is not None:
        lo, _ = get_transform_tolerance(rtype)
        return f"{val} (> {round(transform_nom * lo, 3)})"
    if param == "TRANSFORM\nmax" and transform_nom is not None:
        _, hi = get_transform_tolerance(rtype)
        return f"{val} (< {round(transform_nom * hi, 3)})"
    if param == "PHASENVERSCHIEBUNG \nmin DEG" and phase_nom is not None:
        return f"{val} (> {phase_nom}°)"
    if param == "PHASENVERSCHIEBUNG\nmax DEG" and phase_nom is not None:
        return f"{val} (< {phase_nom}°)"
    if param == "NULLSPANNUNG\nmax Volt" and ideal is not None:
        return f"{val} (< {ideal})"
    if param == "STROMAUFNAHME\nAmp" and ideal is not None:
        return f"{val} (> {ideal * 1000})"
    if param in ("WINKELFEHLER\nmax DEG", "WINKELFEHLER_SPANNE\nDEG") and ideal is not None:
        return f"{val} (< {ideal:.2f})"
    return str(val)


def _annotate_resistance(measured: float, limit_row: pd.Series, key: str) -> str:
    """Build the display string for a DC resistance with tolerance annotation."""
    nom = _safe_float(limit_row, key)
    lo = _safe_float(limit_row, f"{key} Min tolerance")
    hi = _safe_float(limit_row, f"{key} Max tolerance")
    if nom is not None and lo is not None and hi is not None:
        return (
            f"{measured} "
            f"(> {round(nom * (1 + lo / 100), 3)} "
            f"& < {round(nom * (1 + hi / 100), 3)})"
        )
    return str(measured)


# ---------------------------------------------------------------------------
# Private — company database
# ---------------------------------------------------------------------------

def _update_company_database(
    path: str,
    company_name: str,
    selected_params: list[str],
    confirm_override: Callable[[str], bool] | None,
    on_updated: Callable[[pd.DataFrame], None] | None,
) -> None:
    """Add or update the company entry in the Firmenname database."""
    new_params = set(selected_params)

    company_df = load_company_database(path)
    if company_df.empty:
        company_df = pd.DataFrame(columns=["Firmenname"] + list(COLUMN_MAPPING.keys()))

    existing = company_df[company_df["Firmenname"] == company_name]

    if existing.empty:
        new_row: dict[str, object] = {"Firmenname": company_name}
        for key in COLUMN_MAPPING:
            new_row[key] = 1 if key in new_params else 0
        company_df = pd.concat([company_df, pd.DataFrame([new_row])], ignore_index=True)
    else:
        idx = existing.index[0]
        old_params = {k for k in COLUMN_MAPPING if existing.at[idx, k] == 1}
        if old_params != new_params:
            should_override = confirm_override(company_name) if confirm_override else False
            if should_override:
                for key in COLUMN_MAPPING:
                    company_df.at[idx, key] = 1 if key in new_params else 0

    try:
        company_df.to_excel(path, index=False)
    except PermissionError as exc:
        # Re-raise so the GUI can inform the user
        raise PermissionError(
            f"Could not save company database — close the file if it is open.\n\n{exc}"
        ) from exc

    if on_updated:
        on_updated(company_df)


# ---------------------------------------------------------------------------
# Private — PDF footer
# ---------------------------------------------------------------------------

def _add_footer(c: canvas.Canvas, width: float, height: float) -> None:  # noqa: ARG001
    """Draw the LTN Servotechnik GmbH footer on the current page."""
    c.setFont("Helvetica", 5)

    c.drawString(50, 40, "LTN Servotechnik GmbH")
    c.drawString(50, 30, "Georg-Hardt-Straße 4")
    c.drawString(50, 20, "83624 Otterfing, Germany")

    c.drawString(width / 4 + 25, 40, "Geschäftsführer:")
    c.drawString(width / 4 + 25, 30, "Alexander Tewes")
    c.drawString(width / 4 + 25, 20, "Dr. Thomas Zentis")

    c.drawString(width / 2 + 10, 40, "Registergericht München, HRB 121158")
    c.drawString(width / 2 + 10, 30, "USt-Id-Nr. DE 812426393")
    c.drawString(width / 2 + 10, 20, "IBAN-Nr.: DE 89710221826310200989")

    c.drawString(3 * width / 4 + 30, 40, "HypoVereinsbank AG, Traunstein")
    c.drawString(3 * width / 4 + 30, 30, "Konto-Nr. 6310200989, BLZ 71022182")
    c.drawString(3 * width / 4 + 30, 20, "Swift (BIC): HYVEDEMM453")


# ---------------------------------------------------------------------------
# Private — misc utilities
# ---------------------------------------------------------------------------

def _find_row(data: pd.DataFrame, sn: str) -> pd.DataFrame | None:
    """Return the DataFrame slice for *sn*, or ``None`` if not found."""
    try:
        result = data[data["S/N"] == int(float(sn))]
    except (ValueError, TypeError):
        result = data[data["S/N"] == sn]
    return result if not result.empty else None


def _safe_float(series: pd.Series, key: str) -> float | None:
    """Return ``float(series[key])`` or ``None`` if absent or non-numeric."""
    if key not in series.index:
        return None
    try:
        return float(series[key])
    except (ValueError, TypeError):
        return None


def _temp_png(tag: str) -> str:
    """Create a named temporary PNG file and return its path."""
    fd, path = tempfile.mkstemp(prefix=f"resolver_{tag}_", suffix=".png")
    os.close(fd)
    return path


# ---------------------------------------------------------------------------
# Private — parameter groupings (order matches the original layout)
# ---------------------------------------------------------------------------

_RESOLVER_PARAMS = [
    "Resolvertyp\nBasisdaten-ID",
    "S/N",
    "Auftrag",
    "Messung am",
    "FREQUENZ\nHz",
    "PRUEFSPANNUNG_EFF\nVolt",
]

_ELECTRICAL_PARAMS = [
    "TRANSFORM\nmin",
    "TRANSFORM\nmax",
    "PHASENVERSCHIEBUNG \nmin DEG",
    "PHASENVERSCHIEBUNG\nmax DEG",
    "NULLSPANNUNG\nmax Volt",
    "STROMAUFNAHME\nAmp",
    "WINKELFEHLER\nmax DEG",
    "WINKELFEHLER_SPANNE\nDEG",
]
