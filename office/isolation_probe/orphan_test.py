#!/usr/bin/env python3
"""Orphan test for pi_matrix.py (no model calls). mode=term|kill.
Starts a driver (pi_matrix.become_group_leader + start_throttle + launch) whose 'runner' is a fake that mimics run_office_task.py:
same SIGTERM handler and PDEATHSIG children (an office-server stand-in and an isolate_pi.sh namespace running sleep).
Then SIGTERMs or SIGKILLs the driver and lists survivors."""
import os, signal, subprocess, sys, time
TOOLS = os.environ.get("LONGHAUL_TOOLS", "/workspace/tools")  # agent runtime dir (opencode, isolate.sh, office-cli)
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
mode = sys.argv[1]
FAKE_RUNNER = r'''
import sys, signal, subprocess, time
sys.path.insert(0, %r)
import run_office_task as R
signal.signal(signal.SIGTERM, R._on_term)
R._CHILDREN.append(subprocess.Popen(["sleep", "4001"], preexec_fn=R._pdeathsig))
R._CHILDREN.append(subprocess.Popen([TOOLS + "/isolate_pi.sh", TOOLS + "/trajwork/office-pi-probe-t018_leave_delegation_sheet_v3", "sh", "-c", "sleep 4002 & sleep 4003"], preexec_fn=R._pdeathsig))
time.sleep(600)
''' % HERE
DRIVER = r'''
import sys, subprocess, time
sys.path.insert(0, %r)
import pi_matrix as M
M.ledger = lambda d: None
M.become_group_leader(); M.start_throttle()
p = subprocess.Popen([sys.executable, "-c", %r], preexec_fn=M._pdeathsig)
time.sleep(600)
''' % (HERE, FAKE_RUNNER)
d = subprocess.Popen([sys.executable, "-c", DRIVER])
time.sleep(6)
def live():
    o = subprocess.run(["ps", "-eo", "pid,args"], capture_output=True, text=True).stdout
    return [l.strip() for l in o.splitlines() if ("sleep 400" in l or "gw_throttle" in l or "_on_term" in l) and "ps -eo" not in l and "orphan_test" not in l]
print("before:", *live(), sep="\n  ")
os.kill(d.pid, signal.SIGTERM if mode == "term" else signal.SIGKILL)
time.sleep(9)
left = live()
print("after %s:" % mode, *(left or ["none"]), sep="\n  ")
sys.exit(1 if left else 0)
