"""
Pytest loads this file before test modules. Point storage at a temp dir so tests
never touch the developer's real `storage/` folder.
"""

from __future__ import annotations

import os
import tempfile

_tmp = tempfile.mkdtemp(prefix="mastering_app_test_")
os.environ["STORAGE_DIR"] = _tmp
