"""Puts the plugin's script folders on sys.path for the tests."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for folder in ("skills/app-bootstrap/scripts", "skills/brand-design/scripts", "skills/stack-profile/scripts", "skills/adopt/scripts"):
    path = str(ROOT / folder)
    if path not in sys.path:
        sys.path.insert(0, path)
