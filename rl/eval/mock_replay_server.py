#!/usr/bin/env python3
"""CPU self-test for eval/agent_loop.py: a fake OpenAI /v1/chat/completions server that replays the assistant turns of
one recorded SFT trajectory. Lets us check, without a GPU, that the live environment + agent loop reproduce the training
format byte-for-byte (tool outputs compared against the recorded ones) and that a recorded passing trajectory still
passes task.verify. 2026-10-21.
usage: python3 eval/mock_replay_server.py <openai.jsonl> <trajectory id> [port]   (prints the port, serves until killed)
       mismatch report is written to /tmp/replay_<port>.json"""
import json, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

path, rid = sys.argv[1], sys.argv[2]
port = int(sys.argv[3]) if len(sys.argv) > 3 else 0
rec = next(json.loads(l) for l in open(path) if json.loads(l)["id"] == rid)
assist = [m for m in rec["messages"] if m["role"] == "assistant"]
tools_rec = [m["content"] for m in rec["messages"] if m["role"] == "tool"]
REPORT = {"compared": 0, "equal": 0, "diffs": []}


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_POST(self):
        req = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        ms = req["messages"]
        k = sum(m["role"] == "assistant" for m in ms)
        live = [m["content"] for m in ms if m["role"] == "tool"]
        REPORT["compared"] = len(live)
        REPORT["equal"] = sum(a == b for a, b in zip(live, tools_rec))
        REPORT["diffs"] = [{"i": i, "live": a[:300], "recorded": b[:300]} for i, (a, b) in enumerate(zip(live, tools_rec)) if a != b][:10]
        REPORT["user_prompt_equal"] = ms[1]["content"].rstrip() == rec["messages"][1]["content"].rstrip()
        json.dump(REPORT, open(f"/tmp/replay_{self.server.server_port}.json", "w"), ensure_ascii=False, indent=1)
        m = assist[k] if k < len(assist) else {"role": "assistant", "content": "done"}
        msg = {"role": "assistant", "content": m.get("content") or ""}
        if m.get("tool_calls"):
            msg["tool_calls"] = m["tool_calls"]
        body = json.dumps({"choices": [{"message": msg, "finish_reason": "tool_calls" if m.get("tool_calls") else "stop"}],
                           "usage": {"prompt_tokens": 0, "completion_tokens": 0}}, ensure_ascii=False).encode()
        self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers(); self.wfile.write(body)


s = ThreadingHTTPServer(("127.0.0.1", port), H)
print(s.server_port, flush=True)
s.serve_forever()
