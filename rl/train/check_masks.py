"""CPU check of train/sft_tokenize.py masking on all train/val rows (labels cover every tool call + final answer; no tool output / empty think)."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from sft_tokenize import encode
from transformers import AutoTokenizer
tok = AutoTokenizer.from_pretrained(os.path.join(os.path.dirname(HERE), "tokenizer/Qwen3-8B"))
bad = 0; n = 0; lab_frac = []
for split in ("train", "val"):
    for l in open(os.path.join(os.path.dirname(HERE), f"data/out/{split}.openai.jsonl")):
        r = json.loads(l); e = encode(tok, r); n += 1
        lab = [t for t in e["labels"] if t != -100]; txt = tok.decode(lab)
        nc = sum(len(m.get("tool_calls") or []) for m in r["messages"]); na = sum(m["role"] == "assistant" for m in r["messages"])
        ok = txt.count("<tool_call>") == nc and txt.count("<|im_end|>") == na and "<tool_response>" not in txt and "<think>" not in txt
        bad += not ok; lab_frac.append(len(lab) / len(e["input_ids"]))
print(f"{n} rows, mask errors: {bad}, label-token fraction mean {sum(lab_frac)/len(lab_frac):.3f} (min {min(lab_frac):.3f}, max {max(lab_frac):.3f})")
