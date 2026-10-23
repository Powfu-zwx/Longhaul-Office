#!/usr/bin/env python3
"""gw_throttle unit test against a fake upstream (no model calls): 2x 429 (one with Retry-After: 1, one without) then a chunked SSE 200;
checks retries, delays, streaming relay, and that two concurrent deepseek requests are serialized."""
import http.client, json, os, subprocess, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
state = {"n": 0, "inflight": 0, "max_inflight": 0}; lk = threading.Lock()
class U(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(self, *a): pass
    def do_POST(self):
        self.rfile.read(int(self.headers["Content-Length"]))
        with lk:
            state["n"] += 1; n = state["n"]; state["inflight"] += 1; state["max_inflight"] = max(state["max_inflight"], state["inflight"])
        try:
            if n in (1, 2):
                self.send_response(429)
                if n == 1: self.send_header("Retry-After", "1")
                self.send_header("Content-Length", "2"); self.end_headers(); self.wfile.write(b"no"); return
            time.sleep(0.5)
            self.send_response(200); self.send_header("Content-Type", "text/event-stream"); self.send_header("Transfer-Encoding", "chunked"); self.end_headers()
            for i in range(3):
                b = f"data: {i}\n\n".encode(); self.wfile.write(b"%x\r\n%s\r\n" % (len(b), b)); self.wfile.flush(); time.sleep(0.1)
            self.wfile.write(b"0\r\n\r\n")
        finally:
            with lk: state["inflight"] -= 1
up = ThreadingHTTPServer(("127.0.0.1", 3499), U); threading.Thread(target=up.serve_forever, daemon=True).start()
px = subprocess.Popen([sys.executable, f"{HERE}/gw_throttle.py", "--port", "3498", "--upstream", "127.0.0.1:3499"]); time.sleep(1.5)
out = {}
def call(k):
    c = http.client.HTTPConnection("127.0.0.1", 3498, timeout=60); t = time.time()
    c.request("POST", "/v1/chat/completions", body=json.dumps({"model": "workbuddy-ai/deepseek-v4.1-flash", "stream": True}), headers={"Content-Type": "application/json"})
    r = c.getresponse(); out[k] = (r.status, r.read().decode(), round(time.time() - t, 1))
try:
    ths = [threading.Thread(target=call, args=(k,)) for k in "ab"]; [x.start() for x in ths]; [x.join() for x in ths]
finally:
    px.terminate(); up.shutdown()
print(out, "upstream requests:", state["n"], "max upstream in-flight:", state["max_inflight"])
ok = all(v[0] == 200 and v[1].count("data:") == 3 for v in out.values()) and state["n"] == 4 and state["max_inflight"] == 1
print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
