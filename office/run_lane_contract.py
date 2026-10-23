#!/usr/bin/env python3
"""private OpenCode data dir per lane (avoid shared opencode.db lock contention); otherwise identical to run_office_task.py"""
import os, sys
TOOLS = os.environ.get("LONGHAUL_TOOLS", "/workspace/tools")  # agent runtime dir (opencode, isolate.sh, office-cli)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run_office_task as R
d = TOOLS + "/opencode-data-lane-" + os.environ.get("OFFICE_LANE", "ctr")
os.makedirs(d, exist_ok=True)
R.ENV["XDG_DATA_HOME"] = d
R.main()
