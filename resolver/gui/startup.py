"""
First-run path setup dialogs.

Prompts the user to locate any resource files that are not yet configured,
then returns the updated :class:`~resolver.config.AppConfig`.

This module is the only place in the GUI layer where Tkinter dialogs run
*before* the main application window is created.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import filedialog, messagebox

from ..config import AppConfig


def prompt_for_missing_paths(config: AppConfig) -> AppConfig:
    """Interactively ask the user to locate any unconfigured resource files.

    Opens a file-chooser dialog for each path that is currently empty:

    * Company logo image (PNG / JPG / BMP / GIF)
    * Limiting-values Excel workbook
    * Company (Firmenname) database Excel workbook

    If the user cancels any dialog the corresponding path is left empty; the
    application will prompt again on the next launch.

    Parameters
    ----------
    config : AppConfig
        The current configuration, possibly with empty path fields.

    Returns
    -------
    AppConfig
        A new :class:`AppConfig` instance with any newly selected paths filled in.
    """
    if config.is_complete():
        return config  # Nothing to do

    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)

    logo_path = config.logo_path
    limit_values_path = config.limit_values_path
    firmenname_database_path = config.firmenname_database_path

    if not logo_path:
        messagebox.showinfo(
            "Setup — Logo Required",
            "Please select the company logo image file.",
            parent=root,
        )
        path = filedialog.askopenfilename(
            title="Select Logo File",
            filetypes=[("Image files", "*.png *.jpg *.jpeg *.bmp *.gif")],
            parent=root,
        )
        if path:
            logo_path = path

    if not limit_values_path:
        messagebox.showinfo(
            "Setup — Limiting Values Required",
            "Please select the Limiting Values Excel file.",
            parent=root,
        )
        path = filedialog.askopenfilename(
            title="Select Limiting Values File",
            filetypes=[("Excel files", "*.xlsx *.xls")],
            parent=root,
        )
        if path:
            limit_values_path = path

    if not firmenname_database_path:
        messagebox.showinfo(
            "Setup — Company Database Required",
            "Please select the company database Excel file (firmennamen.xlsx).",
            parent=root,
        )
        path = filedialog.askopenfilename(
            title="Select Company Database File",
            filetypes=[("Excel files", "*.xlsx *.xls")],
            parent=root,
        )
        if path:
            firmenname_database_path = path

    root.destroy()

    return AppConfig(
        logo_path=logo_path,
        limit_values_path=limit_values_path,
        firmenname_database_path=firmenname_database_path,
    )
