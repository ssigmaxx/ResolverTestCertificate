"""
Windows single-instance guard.

Uses a named Win32 mutex to ensure only one instance of the application
runs at a time.  If a second instance is launched the existing window is
brought to the foreground and the new process exits.

This module imports ``pywin32`` (win32api, win32event, win32gui, winerror).
On non-Windows platforms those packages are absent, so import errors are
caught at the call-site or by the dependency check in ``main.py``.
"""

from __future__ import annotations

import sys
import tkinter as tk
from tkinter import messagebox

try:
    import win32api
    import win32event
    import win32gui
    import winerror
    _WIN32_AVAILABLE = True
except ImportError:
    _WIN32_AVAILABLE = False


_MUTEX_NAME = r"Local\resolver_app_single_instance_mutex"


def check_single_instance(window_title: str = "Resolver Test Certificate Generator") -> None:
    """Ensure only one instance of the application runs at a time (Windows only).

    Creates a named mutex.  When the mutex already exists (another instance is
    running) the existing window is restored and focused, a warning dialog is
    shown, and ``sys.exit(0)`` is called to terminate this new process.

    On non-Windows platforms (or when PyWin32 is not installed) the function
    returns immediately without any action.

    Parameters
    ----------
    window_title : str
        Title of the main application window, used by ``FindWindow`` to locate
        the existing instance.
    """
    if not _WIN32_AVAILABLE:
        return  # Single-instance guard not available outside Windows

    try:
        _handle = win32event.CreateMutex(None, False, _MUTEX_NAME)
        last_error = win32api.GetLastError()
    except Exception as exc:  # noqa: BLE001
        print(f"Warning: could not create single-instance mutex: {exc}")
        return  # Allow startup if mutex creation fails

    if last_error != winerror.ERROR_ALREADY_EXISTS:
        return  # This is the first (and only) instance — proceed normally

    # Another instance is already running — try to bring it to the foreground
    try:
        hwnd = win32gui.FindWindow(None, window_title)
        if hwnd:
            win32gui.ShowWindow(hwnd, 9)   # SW_RESTORE
            win32gui.SetForegroundWindow(hwnd)
    except Exception as exc:  # noqa: BLE001
        print(f"Warning: could not focus existing window: {exc}")

    _show_already_running_dialog(window_title)
    sys.exit(0)


def _show_already_running_dialog(window_title: str) -> None:
    """Display a modal warning informing the user the app is already running."""
    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    messagebox.showwarning(
        "Already Running",
        f"{window_title} is already running.\nPlease switch to the existing window.",
        parent=root,
    )
    root.destroy()
