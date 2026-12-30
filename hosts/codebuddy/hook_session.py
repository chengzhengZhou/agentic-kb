#!/usr/bin/env python3
"""CodeBuddy session hook: binds the shared hook body to this host's kit.

CodeBuddy documents no env file for plugin hooks, so nothing is persisted; the
shared scripts locate the plugin root from their own location.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

from kb_lib.session_hook import run  # noqa: E402

HOST = "codebuddy"


if __name__ == "__main__":
    sys.exit(run(HOST))
