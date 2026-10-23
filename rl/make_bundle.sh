#!/bin/bash
# Build rl_bundle.tar.gz: everything the ModelScope notebook needs (no model weights).
# Copies (read-only use) the office environment from ../office into rl/office_env/ — originals are never modified.
# usage: bash make_bundle.sh   ->  rl/dist/rl_bundle.tar.gz
set -euo pipefail
RL=$(cd "$(dirname "$0")" && pwd)
OFF="$(cd "$(dirname "$0")/../office" && pwd)"
ENV=$RL/office_env
rm -rf "$ENV"; mkdir -p "$ENV/tasks" "$ENV/bin"
cp "$OFF/server.py" "$OFF/seed.py" "$OFF/schema.sql" "$ENV/"
cp "$OFF"/tasks/t0*.py "$ENV/tasks/"
cp "$OFF"/tasks_archive/t0*.py "$ENV/tasks/" 2>/dev/null || true   # t027/t028/t029_v1-8 etc. live in tasks_archive
cp "$(dirname "$0")/../cli/office" "$ENV/bin/office"; chmod +x "$ENV/bin/office"
# reference pass rates of the benchmark model (deepseek-v4.1-flash via OpenCode) for the eval report
python3 - "$OFF/results/office_summary.csv" "$ENV/reference_pass_rates.json" <<'E'
import csv, json, sys, collections
c = collections.defaultdict(lambda: [0, 0])
for r in csv.DictReader(open(sys.argv[1])):
    if r["audit"] not in ("ok",) and not r["audit"].startswith("TRUNCATED"): continue   # same rule as the benchmark: INFRA/LEAK excluded
    c[r["task"]][1] += 1; c[r["task"]][0] += r["resolved"] == "1" and r["audit"] == "ok"
json.dump({t: {"pass": p, "n": n} for t, (p, n) in sorted(c.items())}, open(sys.argv[2], "w"), ensure_ascii=False, indent=0)
E
mkdir -p "$RL/dist"
cd "$(dirname "$RL")"
tar --exclude='rl/.venv' --exclude='rl/dist' --exclude='rl/data/cache' --exclude='__pycache__' --exclude='rl/tokenizer/Qwen3-8B/model.safetensors.index.json' -czf "$RL/dist/rl_bundle.tar.gz" rl
ls -la "$RL/dist/rl_bundle.tar.gz"
