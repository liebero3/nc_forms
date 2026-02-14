from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORE_SRC = ROOT / "packages" / "ncforms-core" / "src"
SCHOOL_SRC = ROOT / "packages" / "ncforms-school" / "src"

for path in (ROOT, CORE_SRC, SCHOOL_SRC):
    as_str = str(path)
    if as_str not in sys.path:
        sys.path.insert(0, as_str)
