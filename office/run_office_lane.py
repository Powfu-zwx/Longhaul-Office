#!/usr/bin/env python3
"""Wrapper (2026-10-20): identical to run_office_task.py but uses a private OpenCode data dir per lane
(OFFICE_LANE env, default 'x') to avoid 'database is locked' INFRA_ERRORs from sharing /workspace/tools/opencode-data/opencode.db.
Same model/prompt/config/key; only the session-storage sqlite differs."""
import os, sys
TOOLS = os.environ.get("LONGHAUL_TOOLS", "/workspace/tools")  # agent runtime dir (opencode, isolate.sh, office-cli)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run_office_task as R
d = TOOLS + "/opencode-data-lane-" + os.environ.get("OFFICE_LANE", "x")
os.makedirs(d, exist_ok=True)
R.ENV["XDG_DATA_HOME"] = d
R.main()
