"""Eine Versionsnummer für das ganze Programm – Python-Paket, Code und Oberfläche gleich."""

import json
import tomllib

from stammbaum import __version__
from stammbaum.config import PROJECT_ROOT


def test_version_is_the_same_everywhere():
    backend = tomllib.loads((PROJECT_ROOT / "backend" / "pyproject.toml").read_text("utf-8"))
    frontend = json.loads((PROJECT_ROOT / "frontend" / "package.json").read_text("utf-8"))
    assert backend["project"]["version"] == __version__ == frontend["version"]


def test_first_public_release_is_1_0_0():
    assert __version__ == "1.0.0"
