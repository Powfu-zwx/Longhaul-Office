#!/usr/bin/env python3
"""Fallback trainer (if ms-swift is unavailable/broken): Qwen3-8B QLoRA SFT with TRL's SFTTrainer (or plain
transformers.Trainer if TRL is missing), same data (data/out/*.openai.jsonl), same masking as ms-swift
(assistant turns only, empty <think> not trained), resumable. 2026-10-21.
  python3 train/train_trl.py --probe            # 2 steps on the 4 longest samples (memory check)
  python3 train/train_trl.py                    # full run; re-run to resume from the newest checkpoint in --out
Needs: torch, transformers, peft, bitsandbytes, (trl), (liger-kernel strongly recommended)."""
import argparse, glob, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__)); RL = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from sft_tokenize import encode  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="/mnt/workspace/models/Qwen3-8B")
    ap.add_argument("--out", default="/mnt/workspace/ckpt/qwen3-8b-office-lora-trl")
    ap.add_argument("--max-len", type=int, default=24576); ap.add_argument("--rank", type=int, default=32)
    ap.add_argument("--lr", type=float, default=1e-4); ap.add_argument("--epochs", type=float, default=3); ap.add_argument("--ga", type=int, default=16)
    ap.add_argument("--save-steps", type=int, default=5); ap.add_argument("--no-4bit", action="store_true")
    ap.add_argument("--no-liger", action="store_true"); ap.add_argument("--attn", default="sdpa"); ap.add_argument("--probe", action="store_true")
    a = ap.parse_args()

    import torch
    from transformers import AutoTokenizer, AutoModelForCausalLM, BitsAndBytesConfig, TrainingArguments, Trainer
    from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
    from datasets import Dataset

    tok = AutoTokenizer.from_pretrained(a.model)
    def load(name):
        rows = [json.loads(l) for l in open(f"{RL}/data/out/{name}.openai.jsonl")]
        enc = [encode(tok, r, a.max_len) for r in rows]
        kept = [e for e in enc if e is not None]
        print(f"{name}: {len(kept)}/{len(rows)} samples <= {a.max_len} tokens")
        return Dataset.from_list(kept)
    train = load("probe_longest" if a.probe else "train"); val = None if a.probe else load("val")

    q = None if a.no_4bit else BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_use_double_quant=True,
                                                  bnb_4bit_compute_dtype=torch.bfloat16)
    model = AutoModelForCausalLM.from_pretrained(a.model, torch_dtype=torch.bfloat16, quantization_config=q, attn_implementation=a.attn, device_map={"": 0})
    if q is not None:
        model = prepare_model_for_kbit_training(model, use_gradient_checkpointing=True, gradient_checkpointing_kwargs={"use_reentrant": False})
    model = get_peft_model(model, LoraConfig(r=a.rank, lora_alpha=2 * a.rank, lora_dropout=0.05, task_type="CAUSAL_LM",
                                             target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]))
    model.print_trainable_parameters()

    def collate(batch):  # batch size 1 (no padding needed); kept generic
        L = max(len(b["input_ids"]) for b in batch)
        ids = torch.full((len(batch), L), tok.pad_token_id, dtype=torch.long); lab = torch.full((len(batch), L), -100, dtype=torch.long)
        att = torch.zeros((len(batch), L), dtype=torch.long)
        for i, b in enumerate(batch):
            n = len(b["input_ids"]); ids[i, :n] = torch.tensor(b["input_ids"]); lab[i, :n] = torch.tensor(b["labels"]); att[i, :n] = 1
        return {"input_ids": ids, "labels": lab, "attention_mask": att}

    args = dict(output_dir=a.out if not a.probe else "/mnt/workspace/ckpt/_probe_trl", per_device_train_batch_size=1, per_device_eval_batch_size=1,
                gradient_accumulation_steps=1 if a.probe else a.ga, learning_rate=a.lr, num_train_epochs=a.epochs, lr_scheduler_type="cosine",
                warmup_ratio=0.05, logging_steps=1, bf16=True, gradient_checkpointing=True, gradient_checkpointing_kwargs={"use_reentrant": False},
                save_strategy="no" if a.probe else "steps", save_steps=a.save_steps, save_total_limit=4,
                eval_strategy="no" if a.probe else "steps", eval_steps=a.save_steps, report_to="tensorboard", remove_unused_columns=False,
                use_liger_kernel=not a.no_liger, optim="paged_adamw_8bit" if q is not None else "adamw_torch", seed=42, max_steps=2 if a.probe else -1)
    try:
        from trl import SFTConfig, SFTTrainer
        cfg = SFTConfig(**args, dataset_kwargs={"skip_prepare_dataset": True})
        trainer = SFTTrainer(model=model, args=cfg, train_dataset=train, eval_dataset=val, data_collator=collate, processing_class=tok)
        print("using TRL SFTTrainer")
    except Exception as e:  # TRL missing or API drift -> plain Trainer (identical behaviour: data is pre-tokenized and pre-masked)
        print("TRL unavailable/incompatible -> transformers.Trainer:", repr(e)[:200])
        trainer = Trainer(model=model, args=TrainingArguments(**args), train_dataset=train, eval_dataset=val, data_collator=collate)
    ck = sorted(glob.glob(f"{args['output_dir']}/checkpoint-*"), key=lambda p: int(p.rsplit("-", 1)[1]))
    trainer.train(resume_from_checkpoint=ck[-1] if (ck and not a.probe) else None)
    if not a.probe:
        trainer.save_model(f"{a.out}/final")
    print("max GPU memory (GB):", round(torch.cuda.max_memory_allocated() / 2 ** 30, 2))


if __name__ == "__main__":
    main()
