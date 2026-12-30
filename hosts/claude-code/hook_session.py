#!/usr/bin/env python3
"""Claude Code session hook: binds the shared hook body to this host's kit.

Claude Code hands out CLAUDE_ENV_FILE; the shared body appends KB_PLUGIN_ROOT to it.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

from kb_lib.session_hook import run  # noqa: E402

HOST = "claude-code"


if __name__ == "__main__":
    sys.exit(run(HOST, env_file_var="CLAUDE_ENV_FILE"))
