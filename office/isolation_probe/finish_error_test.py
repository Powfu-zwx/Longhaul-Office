#!/usr/bin/env python3
"""gw_throttle: a provider stream ending with finish_reason "error" must reach a Node (undici fetch) client as a retryable
transport error ("terminated"), not as a clean stream. No model calls."""
import os, subprocess, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
class U(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(self, *a): pass
    def do_POST(self):
        self.rfile.read(int(self.headers["Content-Length"]))
        self.send_response(200); self.send_header("Content-Type", "text/event-stream"); self.send_header("Transfer-Encoding", "chunked"); self.end_headers()
        for b in [b'data: {"choices":[{"delta":{"content":"hi"}}]}\n\n', b'data: {"choices":[{"delta":{},"finish_reason":"error"}]}\n\n', b"data: [DONE]\n\n"]:
            self.wfile.write(b"%x\r\n%s\r\n" % (len(b), b)); self.wfile.flush(); time.sleep(0.2)
        self.wfile.write(b"0\r\n\r\n")
up = ThreadingHTTPServer(("127.0.0.1", 3497), U); threading.Thread(target=up.serve_forever, daemon=True).start()
px = subprocess.Popen([sys.executable, f"{HERE}/gw_throttle.py", "--port", "3496", "--upstream", "127.0.0.1:3497"]); time.sleep(1.5)
js = """(async()=>{try{const r=await fetch('http://127.0.0.1:3496/v1/chat/completions',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({model:'workbuddy-ai/deepseek-v4.1-flash',stream:true})});
let t='';for await (const c of r.body){t+=Buffer.from(c).toString()};console.log('CLEAN_END',JSON.stringify(t))}catch(e){console.log('ERROR',e.message,e.cause&&e.cause.code)}})()"""
try:
    o = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=30, env=dict(os.environ, NO_PROXY="127.0.0.1", HTTP_PROXY="", HTTPS_PROXY="")).stdout.strip()
finally:
    px.terminate(); up.shutdown()
print(o); ok = o.startswith("ERROR") and "terminated" in o
print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
