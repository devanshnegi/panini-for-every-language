"""Where the language data is: beside the code in a copy of the project, or inside the installed package."""
from pathlib import Path

_PROJECT = Path(__file__).resolve().parent.parent
HOME = _PROJECT if (_PROJECT / "docs" / "data" / "index.js").exists() else Path(__file__).resolve().parent / "_files"
