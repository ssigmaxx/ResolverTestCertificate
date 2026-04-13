# Resolver Test Certificate Generator

A Windows desktop application that generates professional PDF test certificates
for resolver measurements from Excel-based test data.

Developed by Abhishek Bhardwaj

---

## Features

- **Interactive GUI** — four-quadrant Tkinter layout for an efficient workflow
- **Serial number search** — instant filtering across large measurement datasets
- **Per-customer parameter memory** — saves which certificate columns each company needs
- **PDF generation** — structured A4 certificate with error-signal plot and FFT harmonic chart
- **Multi-SN comparison** — appends a combined error-signal overlay page when multiple units are selected
- **Limit annotations** — automatically annotates each measured value with its pass/fail boundary
- **Single-instance guard** — prevents duplicate windows via a Windows named mutex

---

## Requirements

| Requirement | Version |
|---|---|
| Python | ≥ 3.11 |
| Windows | 10 / 11 (for PyWin32 single-instance guard) |

> The GUI can be developed and tested on macOS/Linux if PyWin32 is not installed,
> but the single-instance guard will not be active.

---

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/<your-org>/ResolverTestCertificate.git
cd ResolverTestCertificate
```

### 2. Create and activate a virtual environment (recommended)

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

---

## Configuration

On **first launch**, the application will prompt you to locate three resource files:

| Resource | Description |
|---|---|
| **Logo** | Company logo image (PNG, JPG, BMP, GIF) |
| **Limiting Values** | Excel workbook with nominal specs and tolerances per resolver type |
| **Company Database** | Excel workbook storing per-customer parameter preferences (`firmennamen.xlsx`) |

Paths are saved to `paths.ini` (excluded from version control via `.gitignore`).

To configure paths manually, copy `paths.ini.example` to `paths.ini` and fill in
the absolute file paths before launching.

```bash
cp paths.ini.example paths.ini
# then edit paths.ini with your paths
```

---

## Usage

```bash
python main.py
```

### Workflow

```
┌──────────────────────────────────────────────────────────┐
│  1. Top-left    Browse for the measurement Excel file.    │
│                 Use the search box to filter serial       │
│                 numbers, then tick the ones you need.     │
├──────────────────────────────────────────────────────────┤
│  2. Top-right   Review selected serial numbers.           │
│                 Click "Clear Selection" to start over.    │
├──────────────────────────────────────────────────────────┤
│  3. Bottom-left Select or add the customer company.       │
│                 Saved parameter sets restore instantly.   │
├──────────────────────────────────────────────────────────┤
│  4. Bottom-right Tick the parameters to include, set the  │
│                  FFT harmonic range, click Generate.      │
└──────────────────────────────────────────────────────────┘
```

The PDF is saved to a location of your choice via a Save As dialog.

---

## Project Structure

```
ResolverTestCertificate/
├── main.py                        # Entry point — run this
├── resolver/                      # Application package
│   ├── __init__.py
│   ├── constants.py               # Column mappings, tolerance tables
│   ├── config.py                  # AppConfig dataclass (paths.ini I/O)
│   ├── data.py                    # Excel loading & value formatting (no GUI)
│   ├── plots.py                   # Matplotlib plots (no GUI)
│   ├── pdf_builder.py             # Certificate generation (no GUI)
│   └── gui/
│       ├── __init__.py
│       ├── instance_guard.py      # Windows single-instance mutex
│       ├── startup.py             # First-run path setup dialogs
│       └── app.py                 # ResolverApp main window
├── requirements.txt
├── paths.ini.example              # Config template — commit this
├── paths.ini                      # Local config — do NOT commit
├── .gitignore
└── LICENSE
```

### Layer responsibilities

| Layer | Modules | Tkinter? |
|---|---|---|
| **Domain** | `constants`, `config`, `data`, `plots` | No |
| **Certificate** | `pdf_builder` | No |
| **GUI** | `gui/` | Yes |
| **Entry point** | `main.py` | No |

`pdf_builder` is intentionally free of Tkinter.  All user interaction
(file dialogs, rename prompts, confirmations) is handled in `gui/app.py`
and passed into `pdf_builder.generate_certificate` as plain arguments or
callbacks.  This makes the PDF generation logic independently testable.

---

## Data Format

### Measurement Excel (main input)

Must contain at minimum:

| Column | Description |
|---|---|
| `S/N` | Serial number |
| `Resolvertyp\nBasisdaten-ID` | Resolver type identifier |
| `Messung am` | Test date |
| `FEHLERKURVE_ARCMIN\nAngular Measure` | 1 024 semicolon-separated arc-minute error values |
| `FREQUENZ\nHz` | Test frequency (Hz) |
| `PRUEFSPANNUNG_EFF\nVolt` | Test voltage (V) |
| `TRANSFORM\nmin` / `TRANSFORM\nmax` | Transformation ratio (min/max) |
| `PHASENVERSCHIEBUNG …` | Phase shift (min/max, degrees) |
| `NULLSPANNUNG\nmax Volt` | Null voltage (V) |
| `STROMAUFNAHME\nAmp` | Input current (A) |
| `WIDERSTAND_EXC\nOhm` | Rotor resistance (Ω) |
| `WIDERSTAND_COS\nOhm` | Stator resistance (Ω) |
| `WINKELFEHLER\nmax DEG` | Accuracy (degrees) |
| `WINKELFEHLER_SPANNE\nDEG` | Spread (degrees) |
| `Auftrag` | Order number |

### Limiting Values Excel

Must contain a `ResolvertypBasisdaten-ID` column and nominal / tolerance columns
as mapped in `resolver/constants.py` (`LIMIT_COLUMN_MAPPING`).

---

## Contributing

1. Fork the repository and create a feature branch.
2. Make your changes with clear, focused commits.
3. Open a pull request describing what you changed and why.

---

## License

[MIT](LICENSE) © Abhishek Bhardwaj
