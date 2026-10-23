#!/usr/bin/env python3
"""N-lane calibration driver: keeps running each task until it has TARGET audit==ok runs.
Waits while the box has >=11 opencode sessions (opencode.db breaks above ~12). INFRA runs are retried with a new run number.
usage: driver.py plan.json [lanes]"""
import json, os, subprocess, sys, threading, time, glob
O = os.path.dirname(os.path.abspath(__file__)); W = os.environ.get("CONTRACT_WORK", "/tmp/longhaul_contract")
plan = json.load(open(sys.argv[1]))  # {task: target}
LANES = int(sys.argv[2]) if len(sys.argv) > 2 else 3
BASE = int(sys.argv[3]) if len(sys.argv) > 3 else 0
lock = threading.Lock(); inflight = {}; nextrun = {}


def ok_count(t):
    n = 0
    for f in glob.glob(f"{O}/runs/{t}/*/result.json"):
        try:
            r_ = json.load(open(f))
            if r_["audit"] == "ok" and r_["tool_calls"] > 0 and "<analysis>" not in open(f.replace("result.json", "events.jsonl"), errors="ignore").read(): n += 1
        except Exception: pass
    return n


def attempts(t): return len(glob.glob(f"{O}/runs/{t}/*/result.json"))


def nsess():
    out = subprocess.run(["pgrep", "-fc", "opencode run"], capture_output=True, text=True).stdout.strip()
    return int(out or 0)


def mine():
    out = subprocess.run(["pgrep", "-fc", "contract/run_lane.py"], capture_output=True, text=True).stdout.strip()
    return int(out or 0)


def pick():
    with lock:
        for t, tgt in sorted(plan.items(), key=lambda kv: (ok_count(kv[0]) + inflight.get(kv[0], 0)) / kv[1]):
            if ok_count(t) + inflight.get(t, 0) < tgt and attempts(t) < 3 * tgt + 6:
                inflight[t] = inflight.get(t, 0) + 1
                ex = [int(os.path.basename(d)) for d in glob.glob(f"{O}/runs/{t}/*") if os.path.basename(d).isdigit()]
                r = max(ex + [nextrun.get(t, 0)]) + 1; nextrun[t] = r
                return t, r
    return None


def lane(i):
    time.sleep(i * 20)
    while True:
        while nsess() >= 30 or mine() >= LANES: time.sleep(15)
        p = pick()
        if not p: return
        t, r = p
        print("start", t, r, time.strftime("%T"), flush=True)
        subprocess.run(["bash", f"{W}/one.sh", t, str(r), str(i + BASE)])
        with lock: inflight[t] -= 1
        try: a = json.load(open(f"{O}/runs/{t}/{r}/result.json"))["audit"]
        except Exception: a = "noresult"
        print("end", t, r, a, time.strftime("%T"), flush=True)
        if a != "ok": time.sleep(30)


ths = [threading.Thread(target=lane, args=(i,)) for i in range(LANES)]
[t.start() for t in ths]; [t.join() for t in ths]
print("driver done", time.strftime("%T"), flush=True)
