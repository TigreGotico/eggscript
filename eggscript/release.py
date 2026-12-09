"""Package version, composed from the release block in version.py.

The release process rewrites version.py, so this module reads that file
as text. Importing the package would run eggscript/__init__.py, which
needs ovos-utils at build time.
"""
import re
from pathlib import Path

_text = Path(__file__).with_name("version.py").read_text(encoding="utf-8")
_values = {k: int(v) for k, v in re.findall(r"^(VERSION_\w+) = (\d+)$", _text, re.M)}

__version__ = f"{_values['VERSION_MAJOR']}.{_values['VERSION_MINOR']}.{_values['VERSION_BUILD']}"
if _values["VERSION_ALPHA"] > 0:
    __version__ += f"a{_values['VERSION_ALPHA']}"
