"""Test bootstrap: put ``backend/`` on the path and point the app at a temp data dir.

Env must be set before importing ``config`` (it resolves paths at import time).
These tests exercise the spotdl-free modules (config / store / media) so they run
without spotdl or ffmpeg installed.
"""

import os
import sys
import tempfile
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]
_BACKEND = _ROOT / "backend"
sys.path.insert(0, str(_BACKEND))

_TMP = Path(tempfile.mkdtemp(prefix="spotdlweb-test-"))
os.environ["DATA_DIR"] = str(_TMP / "data")
os.environ["DOWNLOAD_DIR"] = str(_TMP / "music")
os.environ.pop("SPOTDL_COOKIE_PATH", None)
