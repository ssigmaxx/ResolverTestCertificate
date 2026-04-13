"""
Resolver Test Certificate Generator — entry point.

Run with:

    python main.py

Execution order
---------------
1. Enforce single-instance (Windows mutex via PyWin32).
2. Load ``paths.ini`` and populate :class:`~resolver.config.AppConfig`.
3. Prompt the user to locate any missing resource files.
4. Persist the (possibly updated) config back to ``paths.ini``.
5. Launch the Tk GUI event loop.
"""

import sys


def _check_dependencies() -> None:
    """Exit with a helpful message if required packages are missing."""
    missing = []
    for pkg in ("pandas", "numpy", "matplotlib", "scipy", "reportlab", "openpyxl"):
        try:
            __import__(pkg)
        except ImportError:
            missing.append(pkg)

    if missing:
        print(
            "Error: the following required packages are not installed:\n"
            + "\n".join(f"  - {p}" for p in missing)
            + "\n\nInstall them with:\n  pip install -r requirements.txt"
        )
        sys.exit(1)


def main() -> None:
    _check_dependencies()

    # Imports are deferred until after the dependency check so that a missing
    # package produces a clean error message rather than a traceback.
    from resolver.config import AppConfig
    from resolver.gui.app import ResolverApp
    from resolver.gui.instance_guard import check_single_instance
    from resolver.gui.startup import prompt_for_missing_paths

    check_single_instance("Resolver Test Certificate Generator")

    config = AppConfig.load("paths.ini")
    config = prompt_for_missing_paths(config)
    config.save("paths.ini")

    app = ResolverApp(config)
    app.mainloop()


if __name__ == "__main__":
    main()
