"""
Application configuration.

Provides :class:`AppConfig`, a dataclass that holds the three file-system
paths the application needs at runtime.  Instances are loaded from and saved
to a standard INI file (``paths.ini`` by default).
"""

from __future__ import annotations

import configparser
import os
from dataclasses import dataclass

_SECTION = "Paths"


@dataclass
class AppConfig:
    """Runtime resource paths for the Resolver Test Certificate Generator.

    Attributes
    ----------
    logo_path : str
        Absolute path to the company logo image file.
    limit_values_path : str
        Absolute path to the limiting-values Excel workbook.
    firmenname_database_path : str
        Absolute path to the company (Firmenname) database Excel workbook.
    """

    logo_path: str = ""
    limit_values_path: str = ""
    firmenname_database_path: str = ""

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------

    @classmethod
    def load(cls, cfg_file: str = "paths.ini") -> AppConfig:
        """Load an :class:`AppConfig` from *cfg_file*.

        If *cfg_file* does not exist a default file is created and an instance
        with empty paths is returned.

        Parameters
        ----------
        cfg_file : str
            Path to the INI configuration file.
        """
        parser = configparser.ConfigParser()

        if not os.path.exists(cfg_file):
            parser[_SECTION] = {
                "logo_path": "",
                "limit_values_path": "",
                "firmenname_database_path": "",
            }
            with open(cfg_file, "w", encoding="utf-8") as fh:
                parser.write(fh)
            print(f"Created default config file: {cfg_file}")
        else:
            parser.read(cfg_file, encoding="utf-8")

        return cls(
            logo_path=parser.get(_SECTION, "logo_path", fallback=""),
            limit_values_path=parser.get(_SECTION, "limit_values_path", fallback=""),
            firmenname_database_path=parser.get(
                _SECTION, "firmenname_database_path", fallback=""
            ),
        )

    def save(self, cfg_file: str = "paths.ini") -> None:
        """Persist the current paths to *cfg_file*.

        Parameters
        ----------
        cfg_file : str
            Destination INI file path.
        """
        parser = configparser.ConfigParser()
        parser[_SECTION] = {
            "logo_path": self.logo_path,
            "limit_values_path": self.limit_values_path,
            "firmenname_database_path": self.firmenname_database_path,
        }
        with open(cfg_file, "w", encoding="utf-8") as fh:
            parser.write(fh)
        print(f"Config saved: {cfg_file}")

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def is_complete(self) -> bool:
        """Return ``True`` when all three resource paths are non-empty."""
        return bool(
            self.logo_path
            and self.limit_values_path
            and self.firmenname_database_path
        )

    def missing_fields(self) -> list[str]:
        """Return a list of field names whose paths are not yet set."""
        missing = []
        if not self.logo_path:
            missing.append("logo_path")
        if not self.limit_values_path:
            missing.append("limit_values_path")
        if not self.firmenname_database_path:
            missing.append("firmenname_database_path")
        return missing
