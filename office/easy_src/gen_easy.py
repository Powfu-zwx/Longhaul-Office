#!/usr/bin/env python3
"""Generate EASY-tier task pairs (silent/notified) into office/tasks/ from easy_src/*.tmpl. 2026-10-22.
Only writes the 12 *_easy files; never touches existing tasks."""
import os
HERE = os.path.dirname(os.path.abspath(__file__)); T = os.path.join(HERE, "..", "tasks")
PAIRS = [("attendance", "t027e_attendance_silent_easy", "t028e_attendance_notified_easy"),
         ("contract", "t029e_contract_silent_easy", "t030e_contract_notified_easy"),
         ("asset", "t019e_asset_silent_easy", "t024e_asset_notified_easy"),
         ("procurement", "t021e_procurement_silent_easy", "t022e_procurement_notified_easy"),
         ("supplier", "t014e_supplier_silent_easy", "t023e_supplier_notified_easy"),
         ("leave", "t025e_leave_silent_easy", "t018e_leave_notified_easy")]
for fam, s, n in PAIRS:
    src = open(f"{HERE}/{fam}.py.tmpl").read()
    for name, flag, other in ((s, "1", n), (n, "0", s)):
        out = src.replace("@NAME@", name).replace("@S@", flag).replace("@PAIR@", f"对照组 {other} 仅 SILENT 不同。")
        assert "@" not in out.replace("@mira", "").replace("@yunling", "").replace("@panshi", ""), name
        open(f"{T}/{name}.py", "w").write(out); print("wrote", name)
