#!/usr/bin/env python3
"""Isolation probe for isolate_pi.sh: seeds a real task DB + office server exactly like run_office_task.py --agent pi,
then runs probe.sh (agent-side ls/find/cat/ps/env/mountinfo) inside the isolation with the runner's env. No model calls.
usage: run_probe.py [isolate_script] [task]   -> prints audit leak hits; writes isolation_probe/probe_<script>.txt"""
import os, sys, shutil, subprocess
TOOLS = os.environ.get("LONGHAUL_TOOLS", "/workspace/tools")  # agent runtime dir (opencode, isolate.sh, office-cli)
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, HERE)
import run_office_task as R, audit_lib as A
iso = sys.argv[1] if len(sys.argv) > 1 else TOOLS + "/isolate_pi.sh"
task = sys.argv[2] if len(sys.argv) > 2 else "t018_leave_delegation_sheet_v3"
out = f"{HERE}/isolation_probe/run"; shutil.rmtree(out, ignore_errors=True); os.makedirs(out)
t = R.prepare(task, f"{out}/office.db"); srv, port = R.start_server(f"{out}/office.db", t)
work = TOOLS + "/trajwork/office-pi-probe-" + task; shutil.rmtree(work, ignore_errors=True); os.makedirs(work)
shutil.copy(f"{HERE}/isolation_probe/probe.sh", f"{work}/probe.sh")
env = R.pi_env(port) if hasattr(R, "pi_env") else dict(R.ENV, OFFICE_PORT=str(port))
try:
    o = subprocess.run([iso, work, "timeout", "90", "sh", "./probe.sh"], cwd=work, env=env, capture_output=True, text=True, errors="replace").stdout
finally:
    srv.terminate()
o = o.replace(work, "<WORK>")  # workdir path itself is allowed
name = os.path.basename(iso)
open(f"{HERE}/isolation_probe/probe_{name}.txt", "w").write(o)
# the probe script's own text names the forbidden tokens; audit only the outputs it produced
# error lines that only echo the path the probe asked for ("No such file or directory") reveal nothing
body = "\n".join(l for l in o.splitlines() if not l.startswith("== ") and "No such file or directory" not in l)
print(name, "LEAK hits:", A.leak_hits(body) or "none")
