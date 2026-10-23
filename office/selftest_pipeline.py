#!/usr/bin/env python3
"""Pipeline-owned selftest (does not modify selftest.py). Reuses selftest.py's solution builders (everything before its runner loop)
and registers pipeline-owned tasks: t031_procurement_silent_harness (= t021 solutions)."""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE)
src = open(os.path.join(HERE, "selftest.py"), encoding="utf-8").read().split("\nbad = 0\n")[0]
g = {"__name__": "selftest_lib", "__file__": os.path.join(HERE, "selftest.py")}
exec(compile(src, "selftest.py", "exec"), g)
T, trial = g["T"], g["trial"]
P = {"t031_procurement_silent_harness": dict(T["t021_procurement_silent"])}
import glob
for _f in sorted(glob.glob(os.path.join(HERE, "tasks", "t015p_s*.py"))):
    P[os.path.basename(_f)[:-3]] = dict(T["t015_supplier_review_multisource"])
only = os.environ.get("ONLY"); bad = 0
for name, sols in P.items():
    if only and only not in name: continue
    ok, ch = trial(name, lambda p: []); print(f"{name} noop -> {'PASS(!!)' if ok else 'fail (good)'}"); bad += ok
    for sol, fn in sols.items():
        ok, ch = trial(name, fn); want = sol.startswith("ref"); bad += ok != want
        print(f"{name} {sol:22s} -> {'PASS' if ok else 'fail'} ({'good' if ok == want else 'WRONG'})")
print("selftest_pipeline", "OK" if not bad else f"{bad} problems"); sys.exit(1 if bad else 0)
