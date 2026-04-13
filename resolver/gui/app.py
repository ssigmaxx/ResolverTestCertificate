"""
Main application window.

:class:`ResolverApp` is a ``tk.Tk`` subclass that organises the interface
into four coloured quadrants:

* **Q2** (top-left)    — Excel file browser, serial-number filter, checkbox list.
* **Q1** (top-right)   — Currently selected serial numbers.
* **Q3** (bottom-left) — Company selection / creation.
* **Q4** (bottom-right)— Certificate parameter selection, harmonic range,
  and the *Generate Certificate* button.

A status bar spans the full window width at the bottom.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk

import pandas as pd

from ..config import AppConfig
from ..constants import COLUMN_MAPPING
from ..data import load_company_database
from ..pdf_builder import generate_certificate


class ResolverApp(tk.Tk):
    """Main GUI window for the Resolver Test Certificate Generator."""

    # Quadrant background colours
    _BG_Q1 = "#FCE4D6"   # peach
    _BG_Q2 = "#DDEBF7"   # light blue
    _BG_Q3 = "#E2EFDA"   # light green
    _BG_Q4 = "#FFF2CC"   # pale yellow

    def __init__(self, config: AppConfig) -> None:
        super().__init__()

        self.app_config = config
        self.df: pd.DataFrame | None = None
        self.company_df: pd.DataFrame = load_company_database(config.firmenname_database_path)
        self.serial_numbers: set[str] = set()
        self.checkbox_vars: dict[str, tk.BooleanVar] = {}
        self.param_checkbox_vars: dict[str, tk.BooleanVar] = {}

        self.title("Resolver Test Certificate Generator")
        self.geometry("1350x800")

        # Bring to front on launch, then release always-on-top
        self.attributes("-topmost", True)
        self.after(300, lambda: self.attributes("-topmost", False))

        self._configure_styles()
        self._build_menubar()
        self._build_layout()
        self.set_status("Please select an Excel file to begin.")

    # ------------------------------------------------------------------
    # Setup helpers
    # ------------------------------------------------------------------

    def _configure_styles(self) -> None:
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure(
            "App.TButton",
            font=("Arial", 11, "bold"),
            foreground="white",
            background="#007ACC",
            padding=6,
        )
        style.map(
            "App.TButton",
            foreground=[("active", "white")],
            background=[("active", "#005A9E")],
        )

    def _build_menubar(self) -> None:
        menubar = tk.Menu(self)
        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="Usage Guide", command=self._show_help)
        menubar.add_cascade(label="Help", menu=help_menu)
        self.config(menu=menubar)

    def _build_layout(self) -> None:
        self.q2_frame = tk.Frame(self, bd=1, relief="groove", bg=self._BG_Q2)
        self.q1_frame = tk.Frame(self, bd=1, relief="groove", bg=self._BG_Q1)
        self.q3_frame = tk.Frame(self, bd=1, relief="groove", bg=self._BG_Q3)
        self.q4_frame = tk.Frame(self, bd=1, relief="groove", bg=self._BG_Q4)

        self.q2_frame.grid(row=0, column=0, sticky="nsew")
        self.q1_frame.grid(row=0, column=1, sticky="nsew")
        self.q3_frame.grid(row=1, column=0, sticky="nsew")
        self.q4_frame.grid(row=1, column=1, sticky="nsew")

        self.grid_rowconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        self.grid_rowconfigure(2, weight=0)
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)

        self.status_var = tk.StringVar(value="Ready.")
        tk.Label(
            self, textvariable=self.status_var, bd=1, relief="sunken", anchor="w"
        ).grid(row=2, column=0, columnspan=2, sticky="ew")

        self._build_q2()
        self._build_q1()
        self._build_q3()
        self._build_q4()

    # ------------------------------------------------------------------
    # Status bar
    # ------------------------------------------------------------------

    def set_status(self, message: str) -> None:
        """Update the status bar text and force an immediate UI refresh."""
        self.status_var.set(message)
        self.update_idletasks()

    # ------------------------------------------------------------------
    # Help
    # ------------------------------------------------------------------

    def _show_help(self) -> None:
        messagebox.showinfo(
            "Usage Guide",
            (
                "Resolver Test Certificate Generator — Usage Guide\n\n"
                "1. Top-left:    Browse for the measurement Excel file.\n"
                "                Use the filter box to search serial numbers.\n"
                "                Tick the ones you want to certify.\n\n"
                "2. Top-right:   Review the selected serial numbers.\n"
                "                'Clear Selection' resets all ticks.\n\n"
                "3. Bottom-left: Select or add the customer company.\n"
                "                Previously saved parameter sets load automatically.\n\n"
                "4. Bottom-right: Tick the parameters to include in the PDF.\n"
                "                 Set the FFT harmonic range, then click\n"
                "                 'Generate Certificate'.\n\n"
                "The status bar at the bottom shows live progress messages."
            ),
            parent=self,
        )

    # ------------------------------------------------------------------
    # Q1 — Selected serial numbers
    # ------------------------------------------------------------------

    def _build_q1(self) -> None:
        tk.Label(
            self.q1_frame, text="Selected Serial Numbers",
            font=("Arial", 12, "bold"), bg=self._BG_Q1,
        ).pack(pady=5)

        self._selected_counter = tk.StringVar(value="Count: 0")
        tk.Label(self.q1_frame, textvariable=self._selected_counter, bg=self._BG_Q1).pack()

        self._selected_listbox = tk.Listbox(
            self.q1_frame, height=25, bg="white", selectbackground="#FFD966"
        )
        self._selected_listbox.pack(fill="both", expand=True, padx=5, pady=5)

        ttk.Button(
            self.q1_frame, text="Clear Selection",
            style="App.TButton", command=self._clear_selection,
        ).pack(pady=5)

    def _clear_selection(self) -> None:
        self.set_status("Clearing all selected serial numbers…")
        for var in self.checkbox_vars.values():
            var.set(False)
        self.serial_numbers.clear()
        self._refresh_selected_display()
        self.set_status("All serial numbers cleared.")

    # ------------------------------------------------------------------
    # Q2 — File picker + search + serial checkboxes
    # ------------------------------------------------------------------

    def _build_q2(self) -> None:
        # Row 1: file path
        file_row = tk.Frame(self.q2_frame, bg=self._BG_Q2)
        file_row.pack(side="top", fill="x", pady=5)
        tk.Label(file_row, text="Excel file:", bg=self._BG_Q2).pack(side="left", padx=5)
        self._file_path_var = tk.StringVar()
        tk.Entry(file_row, textvariable=self._file_path_var, width=50).pack(side="left", padx=5)
        ttk.Button(
            file_row, text="Browse…", style="App.TButton", command=self._browse_excel
        ).pack(side="left", padx=5)

        # Row 2: search / filter
        search_row = tk.Frame(self.q2_frame, bg=self._BG_Q2)
        search_row.pack(side="top", fill="x", pady=5)
        tk.Label(search_row, text="Filter Serial Number:", bg=self._BG_Q2).pack(
            side="left", padx=(10, 5)
        )
        self._search_var = tk.StringVar()
        tk.Entry(search_row, textvariable=self._search_var, width=15).pack(side="left", padx=5)
        self._search_var.trace("w", self._update_serial_list)

        # Scrollable checkbox grid
        sn_canvas = tk.Canvas(self.q2_frame, bg=self._BG_Q2)
        sn_canvas.pack(side="left", fill="both", expand=True)
        scrollbar = tk.Scrollbar(self.q2_frame, orient="vertical", command=sn_canvas.yview)
        scrollbar.pack(side="right", fill="y")
        sn_canvas.configure(yscrollcommand=scrollbar.set)

        self._serials_frame = tk.Frame(sn_canvas, bg=self._BG_Q2)
        sn_canvas.create_window((0, 0), window=self._serials_frame, anchor="nw")
        self._serials_frame.bind(
            "<Configure>",
            lambda _: sn_canvas.configure(scrollregion=sn_canvas.bbox("all")),
        )
        self._sn_canvas = sn_canvas

    def _browse_excel(self) -> None:
        path = filedialog.askopenfilename(
            title="Select Measurement Excel File",
            filetypes=[("Excel files", "*.xlsx *.xls")],
        )
        if path:
            self._file_path_var.set(path)
            self._load_excel(path)

    def _load_excel(self, path: str) -> None:
        try:
            self.df = pd.read_excel(path, engine="openpyxl")
            self.set_status(f"Loaded: {path}")
            self._update_serial_list()
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror("Error", f"Could not load Excel file:\n{exc}", parent=self)
            self.set_status("Error loading Excel file.")

    def _update_serial_list(self, *_: object) -> None:
        if self.df is None:
            return

        self.set_status("Filtering serial numbers…")
        for widget in self._serials_frame.winfo_children():
            widget.destroy()

        term = self._search_var.get().lower().strip()
        all_sns = self.df["S/N"].dropna().astype(str)
        matches = list(dict.fromkeys(sn for sn in all_sns if term in sn.lower()))
        matches.sort(key=self._sn_sort_key)

        for sn in matches:
            if sn not in self.checkbox_vars:
                self.checkbox_vars[sn] = tk.BooleanVar(value=(sn in self.serial_numbers))

        n_cols = 10
        for idx, sn in enumerate(matches):
            tk.Checkbutton(
                self._serials_frame,
                text=sn,
                variable=self.checkbox_vars[sn],
                bg=self._BG_Q2,
                selectcolor="#FFD966",
                command=lambda s=sn, v=self.checkbox_vars[sn]: self._toggle_sn(s, v),
            ).grid(row=idx // n_cols, column=idx % n_cols, sticky="w", padx=5, pady=2)

        self._sn_canvas.update_idletasks()
        self._sn_canvas.configure(scrollregion=self._sn_canvas.bbox("all"))
        self._refresh_selected_display()
        self.set_status(f"{len(matches)} matching serial number(s) found.")

    def _sn_sort_key(self, sn: str) -> tuple:
        not_selected = sn not in self.serial_numbers
        try:
            return (not_selected, 0, float(sn))
        except ValueError:
            return (not_selected, 1, sn.lower())

    def _toggle_sn(self, sn: str, var: tk.BooleanVar) -> None:
        if var.get():
            self.serial_numbers.add(sn)
        else:
            self.serial_numbers.discard(sn)
        self._refresh_selected_display()

    def _refresh_selected_display(self) -> None:
        self._selected_listbox.delete(0, tk.END)
        for sn in self._sorted_selected():
            self._selected_listbox.insert(tk.END, sn)
        count = len(self.serial_numbers)
        self._selected_counter.set(f"Count: {count}")
        self.set_status(f"{count} serial number(s) selected.")

    def _sorted_selected(self) -> list[str]:
        def key(s: str) -> float | str:
            try:
                return float(s)
            except ValueError:
                return s
        return sorted(self.serial_numbers, key=key)

    # ------------------------------------------------------------------
    # Q3 — Company selection
    # ------------------------------------------------------------------

    def _build_q3(self) -> None:
        tk.Label(
            self.q3_frame, text="Select / Add Company",
            font=("Arial", 12, "bold"), bg=self._BG_Q3,
        ).pack(pady=5)

        co_canvas = tk.Canvas(self.q3_frame, bg=self._BG_Q3)
        co_canvas.pack(side="left", fill="both", expand=True, padx=5, pady=5)
        sb = tk.Scrollbar(self.q3_frame, orient="vertical", command=co_canvas.yview)
        sb.pack(side="right", fill="y")
        co_canvas.configure(yscrollcommand=sb.set)

        self._company_frame = tk.Frame(co_canvas, bg=self._BG_Q3)
        co_canvas.create_window((0, 0), window=self._company_frame, anchor="nw")
        self._company_frame.bind(
            "<Configure>",
            lambda _: co_canvas.configure(scrollregion=co_canvas.bbox("all")),
        )

        self._selected_company_var = tk.StringVar(value="__none__")
        self._populate_company_list()

        ttk.Button(
            self.q3_frame, text="Add New Company",
            style="App.TButton", command=self._ask_new_company,
        ).pack(pady=5)

    def _populate_company_list(self) -> None:
        """Render radio buttons for all known companies."""
        for widget in self._company_frame.winfo_children():
            widget.destroy()

        if self.company_df.empty:
            return

        firms = sorted(
            self.company_df["Firmenname"].dropna().unique(), key=str.lower
        )
        for firm in firms:
            tk.Radiobutton(
                self._company_frame,
                text=firm,
                variable=self._selected_company_var,
                value=firm,
                anchor="w",
                justify="left",
                bg=self._BG_Q3,
                command=lambda c=firm: self._on_company_selected(c),
            ).pack(anchor="w", padx=5, pady=2)

    def _ask_new_company(self) -> None:
        name = simpledialog.askstring("New Company", "Enter new company name:", parent=self)
        if not name or not name.strip():
            return
        name = name.strip()
        tk.Radiobutton(
            self._company_frame,
            text=name,
            variable=self._selected_company_var,
            value=name,
            anchor="w",
            justify="left",
            bg=self._BG_Q3,
            command=lambda c=name: self._on_company_selected(c),
        ).pack(anchor="w", padx=5, pady=2)
        self._selected_company_var.set(name)
        self._on_company_selected(name, is_new=True)
        self.set_status(f"New company added: {name}")

    def _on_company_selected(self, company_name: str, is_new: bool = False) -> None:
        if is_new:
            for var in self.param_checkbox_vars.values():
                var.set(False)
            self.set_status(f"New company '{company_name}' — no saved parameters yet.")
            return

        match = self.company_df.loc[self.company_df["Firmenname"] == company_name]
        if match.empty:
            for var in self.param_checkbox_vars.values():
                var.set(False)
            self.set_status(f"Company '{company_name}' not in database — parameters cleared.")
        else:
            entry = match.iloc[0]
            for key, var in self.param_checkbox_vars.items():
                var.set(bool(entry.get(key, 0)))
            self.set_status(f"Loaded saved parameters for '{company_name}'.")

    # ------------------------------------------------------------------
    # Q4 — Parameter selection + generate
    # ------------------------------------------------------------------

    def _build_q4(self) -> None:
        tk.Label(
            self.q4_frame, text="Select Certificate Parameters",
            font=("Arial", 12, "bold"), bg=self._BG_Q4,
        ).pack(pady=5)

        param_canvas = tk.Canvas(self.q4_frame, bg=self._BG_Q4)
        param_canvas.pack(side="left", fill="both", expand=True, padx=5, pady=5)
        sb = tk.Scrollbar(self.q4_frame, orient="vertical", command=param_canvas.yview)
        sb.pack(side="right", fill="y")
        param_canvas.configure(yscrollcommand=sb.set)

        param_frame = tk.Frame(param_canvas, bg=self._BG_Q4)
        param_canvas.create_window((0, 0), window=param_frame, anchor="nw")
        param_frame.bind(
            "<Configure>",
            lambda _: param_canvas.configure(scrollregion=param_canvas.bbox("all")),
        )

        for raw_col, label in COLUMN_MAPPING.items():
            var = tk.BooleanVar(value=False)
            tk.Checkbutton(
                param_frame, text=label, variable=var,
                bg=self._BG_Q4, selectcolor="#FFD966",
            ).pack(anchor="w", padx=5, pady=2)
            self.param_checkbox_vars[raw_col] = var

        # Controls: harmonic range + generate button
        controls = tk.Frame(self.q4_frame, bg=self._BG_Q4)
        controls.pack(side="bottom", pady=10)

        tk.Label(controls, text="Min Harmonic:", bg=self._BG_Q4).pack(side="left", padx=5)
        self._min_harmonic_var = tk.IntVar(value=7)
        tk.Entry(controls, textvariable=self._min_harmonic_var, width=5).pack(side="left")

        tk.Label(controls, text="Max Harmonic:", bg=self._BG_Q4).pack(side="left", padx=5)
        self._max_harmonic_var = tk.IntVar(value=85)
        tk.Entry(controls, textvariable=self._max_harmonic_var, width=5).pack(side="left")

        ttk.Button(
            controls, text="Generate Certificate",
            style="App.TButton", command=self._on_generate,
        ).pack(side="left", padx=20)

    # ------------------------------------------------------------------
    # Certificate generation — orchestrates all user interaction
    # ------------------------------------------------------------------

    def _on_generate(self) -> None:
        """Validate inputs, collect user choices, then call generate_certificate."""
        if self.df is None:
            messagebox.showwarning(
                "No File Loaded", "Please load an Excel file before generating.", parent=self
            )
            return

        if not self.serial_numbers:
            messagebox.showwarning(
                "No Serial Numbers", "Please select at least one serial number.", parent=self
            )
            self.set_status("Cannot generate — no serial numbers selected.")
            return

        selected_params = [col for col, var in self.param_checkbox_vars.items() if var.get()]
        company = self._selected_company_var.get().strip()
        company_name: str | None = company if company and company != "__none__" else None

        # Step 1: ask where to save
        pdf_path = self._ask_save_path(company_name)
        if not pdf_path:
            self.set_status("Certificate generation cancelled.")
            return

        # Step 2: collect type renames upfront (avoids interrupting PDF rendering)
        type_overrides = self._collect_type_overrides(selected_params)

        # Step 3: generate
        self.config(cursor="watch")
        self.update_idletasks()
        self.set_status("Generating certificate…")

        try:
            warnings = generate_certificate(
                excel_path=self._file_path_var.get(),
                serial_numbers=list(self.serial_numbers),
                selected_params=selected_params,
                pdf_save_path=pdf_path,
                min_harmonic=self._min_harmonic_var.get(),
                max_harmonic=self._max_harmonic_var.get(),
                config=self.app_config,
                company_name=company_name,
                type_overrides=type_overrides,
                confirm_param_override=lambda name: messagebox.askyesno(
                    "Override Parameters?",
                    (
                        f"Company '{name}' already has saved parameters.\n"
                        "Override with the currently selected parameters?"
                    ),
                    parent=self,
                ),
                on_company_db_updated=lambda df: setattr(self, "company_df", df),
            )
        except PermissionError as exc:
            messagebox.showerror("Permission Error", str(exc), parent=self)
            self.set_status("Error: could not save company database.")
            return
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror("Error", f"Certificate generation failed:\n{exc}", parent=self)
            self.set_status("Certificate generation failed.")
            return
        finally:
            self.config(cursor="")
            self.update_idletasks()

        if warnings:
            messagebox.showwarning(
                "Warnings",
                "The following serial numbers were skipped:\n\n" + "\n".join(warnings),
                parent=self,
            )

        messagebox.showinfo("Done", f"Certificate saved:\n{pdf_path}", parent=self)
        self.set_status("Certificate generation complete.  Ready.")

    def _ask_save_path(self, company_name: str | None) -> str:
        """Show a Save As dialog and return the chosen path (empty string = cancelled)."""
        sn_label = "_".join(str(sn) for sn in self._sorted_selected())
        co = (company_name or "NoCompany").strip()
        default_name = f"{co}_resolver_test_certificate_{sn_label}.pdf"

        path = filedialog.asksaveasfilename(
            parent=self,
            defaultextension=".pdf",
            initialfile=default_name,
            filetypes=[("PDF files", "*.pdf")],
            title="Save Certificate As…",
        )
        return path or ""

    def _collect_type_overrides(self, selected_params: list[str]) -> dict[str, str]:
        """
        Ask the user upfront whether to rename the resolver type for each selected S/N.

        Returns a mapping of ``serial_number → custom_type_label``.
        """
        overrides: dict[str, str] = {}

        if "Resolvertyp\nBasisdaten-ID" not in selected_params or self.df is None:
            return overrides

        for sn in self.serial_numbers:
            try:
                row = self.df[self.df["S/N"] == int(float(sn))]
            except (ValueError, TypeError):
                row = self.df[self.df["S/N"] == sn]

            if row.empty:
                continue

            rtype = row["Resolvertyp\nBasisdaten-ID"].values[0]
            if messagebox.askyesno(
                "Rename Type?",
                f"S/N {sn}: rename resolver type '{rtype}' on the certificate?",
                parent=self,
            ):
                new_name = simpledialog.askstring(
                    "Rename Type", f"New name for '{rtype}':", parent=self
                )
                if new_name and new_name.strip():
                    overrides[sn] = new_name.strip()

        return overrides
