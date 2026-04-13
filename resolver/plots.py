"""
Matplotlib plotting functions for the resolver error signal and FFT spectrum.

All functions are pure (no GUI / tkinter dependency) and write their output
directly to a file path supplied by the caller.

The non-interactive ``Agg`` backend is activated at module level so these
functions work in headless environments.
"""

from __future__ import annotations

import matplotlib
matplotlib.use("Agg")  # must be set before any pyplot import

import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import numpy as np
from scipy.fft import fft
from scipy.signal import detrend

# Degree labels shared by error-signal plots
_ANGLE_TICKS = [0, 45, 90, 135, 180, 225, 270, 315, 360]
_ANGLE_LABELS = [f"{a}°" for a in _ANGLE_TICKS]


def plot_error_signal(
    data: list[float],
    serial_number: str,
    filename: str,
) -> None:
    """Save an error-signal plot (arc minutes vs. mechanical angle).

    Parameters
    ----------
    data : list[float]
        Error values in arc minutes (1 024 points expected).
    serial_number : str
        Used in the plot title and legend label.
    filename : str
        Destination file path for the PNG image (high-resolution, 900 dpi).
    """
    arr = np.asarray(data, dtype=float)
    angles = np.linspace(0, 360, len(arr))

    d_min, d_max = arr.min(), arr.max()
    span = d_max - d_min
    margin = 0.1 * span if span else 1.0

    fig, ax = plt.subplots(figsize=(10, 7))
    ax.plot(angles, arr, color="green", label=f"Error  S/N {serial_number}")
    ax.set_xlabel("Angle (degrees)")
    ax.set_ylabel("Error (arcmin)")
    ax.set_title(f"Error Signal — S/N {serial_number}")
    ax.set_xlim(0, 360)
    ax.set_ylim(d_min - margin, d_max + margin)
    ax.set_xticks(_ANGLE_TICKS)
    ax.set_xticklabels(_ANGLE_LABELS)
    ax.legend()
    ax.grid(True)
    fig.tight_layout()
    fig.savefig(filename, dpi=900)
    plt.close(fig)


def plot_fft(
    data: list[float],
    serial_number: str,
    filename: str,
    min_harmonic: int,
    max_harmonic: int,
) -> None:
    """Save a bar chart of the single-sided FFT spectrum of the error curve.

    Processing steps:

    1. Remove linear trend (``scipy.signal.detrend``).
    2. Compute real FFT and build a normalised single-sided spectrum.
    3. Zero frequency bins below 1 % of the peak to suppress noise.
    4. Clip the display to ``[min_harmonic, max_harmonic]``.

    Parameters
    ----------
    data : list[float]
        Error values in arc minutes.
    serial_number : str
        Used in the plot title and legend label.
    filename : str
        Destination file path for the PNG image (900 dpi).
    min_harmonic : int
        First harmonic index to display.
    max_harmonic : int
        Last harmonic index to display.
    """
    arr = detrend(np.asarray(data, dtype=float))
    n = len(arr)

    # Normalised single-sided FFT magnitude
    raw = np.abs(fft(arr)) / n
    raw[1 : n // 2] *= 2
    magnitude = raw[: n // 2 + 1]
    bins = np.arange(len(magnitude))

    # Suppress noise floor
    magnitude[magnitude < 0.01 * magnitude.max()] = 0.0

    # Clip to requested harmonic window
    lo = max(0, min_harmonic)
    hi = min(max_harmonic, len(bins) - 1)
    mask = (bins >= lo) & (bins <= hi)
    bins, magnitude = bins[mask], magnitude[mask]

    peak = magnitude.max()
    y_top = max(peak * 1.05, 1.0)

    fig, ax = plt.subplots(figsize=(10, 7))
    ax.bar(bins, magnitude, width=0.7, color="orange", label=f"FFT  S/N {serial_number}")
    ax.set_xlabel(f"Harmonic  {lo}–{hi}")
    ax.set_ylabel("Magnitude")
    ax.set_title(f"FFT Spectrum — S/N {serial_number}")
    ax.set_xlim(lo - 0.5, hi + 0.5)
    ax.set_ylim(0, y_top)
    ax.set_xticks(np.arange(lo, hi + 1, 5))
    ax.yaxis.set_major_formatter(ticker.FormatStrFormatter("%.2f"))

    # Value labels on top of each non-zero bar
    for x, y in zip(bins, magnitude):
        if y > 0:
            ax.text(
                x, y + 0.02 * y_top, f"{y:.3f}",
                ha="center", va="bottom", fontsize=8, rotation=90,
            )

    ax.grid(True)
    ax.legend()
    fig.tight_layout()
    fig.savefig(filename, dpi=900)
    plt.close(fig)


def plot_combined_error_signal(
    data_lists: list[list[float]],
    serial_numbers: list[str],
    filename: str,
) -> None:
    """Overlay multiple error-signal curves for side-by-side comparison.

    Parameters
    ----------
    data_lists : list[list[float]]
        One error-value list per serial number.
    serial_numbers : list[str]
        Serial numbers corresponding to each entry in *data_lists*.
    filename : str
        Destination file path for the PNG image (900 dpi).
    """
    angles = np.linspace(0, 360, len(data_lists[0]))
    all_values = np.concatenate([np.asarray(d) for d in data_lists])
    d_min, d_max = all_values.min(), all_values.max()
    span = d_max - d_min
    margin = 0.1 * span if span else 1.0

    fig, ax = plt.subplots(figsize=(10, 7))
    for d, sn in zip(data_lists, serial_numbers):
        ax.plot(angles, d, label=f"S/N {sn}")
    ax.set_xlabel("Angle (degrees)")
    ax.set_ylabel("Error (arcmin)")
    ax.set_title("Comparison of Error Signals")
    ax.set_xlim(0, 360)
    ax.set_ylim(d_min - margin, d_max + margin)
    ax.set_xticks(_ANGLE_TICKS)
    ax.set_xticklabels(_ANGLE_LABELS)
    ax.legend()
    ax.grid(True)
    fig.tight_layout()
    fig.savefig(filename, dpi=900)
    plt.close(fig)
