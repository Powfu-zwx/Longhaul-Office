#!/bin/bash
# Qwen3-8B QLoRA SFT with ms-swift on one 24GB GPU, resumable across 10h notebook sessions. 2026-10-21.
#   bash train/train_swift.sh probe     # 2 steps on the 4 longest samples: proves MAXLEN fits in memory (~10 min)
#   bash train/train_swift.sh           # full run; re-run the SAME command in a new session -> resumes from the latest checkpoint
# Env overrides: MODEL OUT MAXLEN QUANT(4|0) RANK LR EPOCHS GA ATTN(sdpa|flash_attn) LIGER(true|false) SAVE_STEPS
set -euo pipefail
RL=$(cd "$(dirname "$0")/.." && pwd)
MODE=${1:-train}
MODEL=${MODEL:-/mnt/workspace/models/Qwen3-8B}
OUT=${OUT:-/mnt/workspace/ckpt/qwen3-8b-office-lora}
MAXLEN=${MAXLEN:-24576}     # all 164 train samples are <= 24.3k tokens (see data/out/stats.md); 16384 would drop 30 (26 harness!)
QUANT=${QUANT:-4}           # 4 = QLoRA nf4 (required for 24k on 24GB); 0 = bf16 LoRA (only with MAXLEN<=8192, drops most data)
RANK=${RANK:-32}; ALPHA=${ALPHA:-64}
LR=${LR:-1e-4}; EPOCHS=${EPOCHS:-3}; GA=${GA:-16}
ATTN=${ATTN:-sdpa}          # flash_attn if the flash-attn wheel imports (python -c "import flash_attn")
LIGER=${LIGER:-true}        # fused linear+CE: without it the 24k x 152k logits alone need >14GB -> OOM
SAVE_STEPS=${SAVE_STEPS:-5} # ~1 optimizer step = 16 trajectories ≈ 190k tokens
mkdir -p "$OUT" /mnt/workspace/logs

QARGS=()
if [ "$QUANT" = "4" ]; then
  QARGS=(--quant_method bnb --quant_bits 4 --bnb_4bit_quant_type nf4 --bnb_4bit_use_double_quant true --bnb_4bit_compute_dtype bfloat16)
fi

if [ "$MODE" = "probe" ]; then
  DATA=(--dataset "$RL/data/out/probe_longest.swift.jsonl")
  RUN_OUT=/mnt/workspace/ckpt/_probe; rm -rf "$RUN_OUT"
  EXTRA=(--max_steps 2 --gradient_accumulation_steps 1 --save_strategy no --eval_strategy no)
else
  DATA=(--dataset "$RL/data/out/train.swift.jsonl" --val_dataset "$RL/data/out/val.swift.jsonl")
  RUN_OUT=$OUT
  EXTRA=(--num_train_epochs "$EPOCHS" --gradient_accumulation_steps "$GA" --save_steps "$SAVE_STEPS" --eval_steps "$SAVE_STEPS"
         --save_total_limit 4 --save_only_model false)
  # resume: newest checkpoint-N anywhere under OUT (ms-swift adds a vX-date subdir per launch)
  LATEST=$(find "$OUT" -maxdepth 2 -type d -name 'checkpoint-*' 2>/dev/null | awk -F'checkpoint-' '{print $NF" "$0}' | sort -n | tail -1 | cut -d' ' -f2- || true)
  if [ -n "${LATEST:-}" ] && [ -f "$LATEST/trainer_state.json" ]; then
    echo "resuming from $LATEST"; EXTRA+=(--resume_from_checkpoint "$LATEST")
  fi
fi

CMD=(swift sft
  --model "$MODEL" --template qwen3 --agent_template hermes --torch_dtype bfloat16
  --lora_rank "$RANK" --lora_alpha "$ALPHA" --lora_dropout 0.05 --target_modules all-linear
  "${QARGS[@]}"
  "${DATA[@]}"
  --loss_scale ignore_empty_think
  --max_length "$MAXLEN" --truncation_strategy delete
  --per_device_train_batch_size 1 --per_device_eval_batch_size 1
  --learning_rate "$LR" --lr_scheduler_type cosine --warmup_ratio 0.05 --weight_decay 0.0 --max_grad_norm 1.0
  --gradient_checkpointing true --use_liger_kernel "$LIGER" --attn_impl "$ATTN"
  --logging_steps 1 --output_dir "$RUN_OUT" --report_to tensorboard
  --dataloader_num_workers 2 --dataset_num_proc 2 --seed 42
  "${EXTRA[@]}")
echo "${CMD[@]}" | tee /mnt/workspace/logs/train_cmd_${MODE}.txt
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
if [ "$MODE" = "probe" ]; then
  "${CMD[@]}" 2>&1 | tee /mnt/workspace/logs/train_probe.log
  echo "probe finished. peak memory lines:"; grep -iE "memory|max_memory|OutOfMemory" /mnt/workspace/logs/train_probe.log | tail -5 || true
else
  nohup "${CMD[@]}" >> /mnt/workspace/logs/train.log 2>&1 &
  echo "training in background, pid $!  ->  tail -f /mnt/workspace/logs/train.log"
fi
