"""Load the experimental API source parts in their original order."""
from pathlib import Path

_parts = sorted(Path(__file__).parent.glob("server.py.part*"))
if not _parts:
    raise RuntimeError("API source parts are missing")
_source = "".join(part.read_text(encoding="utf-8") for part in _parts)
exec(compile(_source, str(__file__), "exec"), globals())
