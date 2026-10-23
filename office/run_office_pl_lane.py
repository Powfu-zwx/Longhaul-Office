#!/usr/bin/env python3
# prompt-limits arm copy (separate name so calib_easy.sh concurrency count does not see these lanes).
"""EASY-tier calibration wrapper (2026-10-22): like run_office_lane.py (private OpenCode data dir per lane, OFFICE_LANE)
but refuses any model that is not a free OpenCode model, and uses /workspace/tools/traj-opencode-free.json
(model + small_model = minimax free) so no paid model is ever touched, even for titles/compaction."""
import os, sys
TOOLS = os.environ.get("LONGHAUL_TOOLS", "/workspace/tools")  # agent runtime dir (opencode, isolate.sh, office-cli)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
FREE = ("opencode-go/minimax-m3.1-flash-free", "opencode-go/longcat-2.5-preview-free")
m = sys.argv[sys.argv.index("--model") + 1] if "--model" in sys.argv else ""
if m not in FREE: sys.exit(f"refusing non-free model {m!r}; allowed: {FREE}")
import run_office_task as R
d = TOOLS + "/opencode-data-lane-" + os.environ.get("OFFICE_LANE", "pl")
os.makedirs(d, exist_ok=True)
R.ENV["XDG_DATA_HOME"] = d
R.ENV["OPENCODE_CONFIG"] = TOOLS + "/traj-opencode-free.json"
R.main()
