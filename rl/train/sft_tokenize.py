"""Tokenize OpenAI-format agent trajectories for Qwen3 SFT with assistant-only labels (used by train_trl.py; CPU-testable).
Each assistant turn is rendered as at inference with enable_thinking=False:
  <|im_start|>assistant\n<think>\n\n</think>\n\n{content}{<tool_call>...</tool_call>}<|im_end|>
The empty think block is NOT trained (same as ms-swift loss_scale=ignore_empty_think); content, tool calls and <|im_end|> are.
Tool responses (rendered by the Qwen3 template as user turns with <tool_response>) are never trained."""
import json, re

ASSIST_OPEN = "<|im_start|>assistant\n"
EMPTY_THINK = "<think>\n\n</think>\n\n"
_SPAN = re.compile(re.escape(ASSIST_OPEN + EMPTY_THINK) + r"(.*?<\|im_end\|>)", re.S)


def to_template_msgs(messages):
    out = []
    for m in messages:
        m = dict(m)
        if m.get("tool_calls"):
            m["tool_calls"] = [{"type": "function", "function": {"name": t["function"]["name"],
                                                                 "arguments": json.loads(t["function"]["arguments"])}} for t in m["tool_calls"]]
        out.append(m)
    return out


def render(tok, rec):
    text = tok.apply_chat_template(to_template_msgs(rec["messages"]), tools=rec["tools"], tokenize=False)
    # the template only gives the LAST assistant turn an (empty) think block; give every turn one, as at inference
    return re.sub(re.escape(ASSIST_OPEN) + r"(?!<think>)", ASSIST_OPEN + EMPTY_THINK, text)


def encode(tok, rec, max_len=None):
    text = render(tok, rec)
    spans = [(m.start(1), m.end(1)) for m in _SPAN.finditer(text)]
    enc = tok(text, add_special_tokens=False, return_offsets_mapping=True)
    ids, offs = enc["input_ids"], enc["offset_mapping"]
    if max_len and len(ids) > max_len:
        return None
    labels, j = [], 0
    for tid, (s, e) in zip(ids, offs):
        while j < len(spans) and spans[j][1] <= s:
            j += 1
        labels.append(tid if (j < len(spans) and spans[j][0] <= s < spans[j][1]) else -100)
    return {"input_ids": ids, "labels": labels}
