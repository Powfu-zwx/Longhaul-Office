#!/bin/bash
# Serve Qwen3-8B (+ optional LoRA) as an OpenAI-compatible endpoint on the notebook. 2026-10-21.
#   bash eval/serve_vllm.sh base                     -> model name "qwen3-8b"
#   bash eval/serve_vllm.sh lora <adapter_dir>       -> "qwen3-8b" (base) AND "office-lora" (adapter) on one server
#   bash eval/serve_vllm.sh merged <merged_dir>      -> "office-merged" (after swift export --merge_lora true)
# Logs: /mnt/workspace/logs/vllm_<mode>.log ; health: curl -s localhost:8000/v1/models
set -euo pipefail
MODE=${1:-base}; ARG=${2:-}
MODEL=${MODEL:-/mnt/workspace/models/Qwen3-8B}
PORT=${PORT:-8000}
MAXLEN=${MAXLEN:-32768}          # trajectories reach ~24-32k tokens; do not go below 32768 for the silent tasks
GPU_UTIL=${GPU_UTIL:-0.92}
MAX_SEQS=${MAX_SEQS:-4}
LORA_RANK=${LORA_RANK:-32}       # must be >= the rank used in training
mkdir -p /mnt/workspace/logs
COMMON=(--port "$PORT" --max-model-len "$MAXLEN" --gpu-memory-utilization "$GPU_UTIL" --max-num-seqs "$MAX_SEQS"
        --enable-prefix-caching --dtype bfloat16
        --enable-auto-tool-choice --tool-call-parser hermes)
# Tool-call parser: Qwen3 emits <tool_call>{json}</tool_call> = hermes format. No --reasoning-parser: eval runs with
# enable_thinking=false (training format); agent_loop strips any <think> block itself.
case "$MODE" in
  base)   CMD=(vllm serve "$MODEL" --served-model-name qwen3-8b "${COMMON[@]}") ;;
  lora)   [ -n "$ARG" ] || { echo "need adapter dir"; exit 1; }
          CMD=(vllm serve "$MODEL" --served-model-name qwen3-8b --enable-lora --max-lora-rank "$LORA_RANK" --max-loras 1
               --lora-modules "office-lora=$ARG" "${COMMON[@]}") ;;
  merged) [ -n "$ARG" ] || { echo "need merged dir"; exit 1; }
          CMD=(vllm serve "$ARG" --served-model-name office-merged "${COMMON[@]}") ;;
  *) echo "mode: base|lora|merged"; exit 1 ;;
esac
echo "${CMD[@]}"
nohup "${CMD[@]}" > /mnt/workspace/logs/vllm_${MODE}.log 2>&1 &
echo $! > /mnt/workspace/logs/vllm.pid
for i in $(seq 1 180); do
  if curl -s "localhost:$PORT/v1/models" >/dev/null 2>&1; then curl -s "localhost:$PORT/v1/models"; echo; echo "vLLM up (pid $(cat /mnt/workspace/logs/vllm.pid))"; exit 0; fi
  sleep 5
done
echo "vLLM did not come up in 15 min; tail of log:"; tail -50 /mnt/workspace/logs/vllm_${MODE}.log; exit 1
