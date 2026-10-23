"""Shared constants for SFT data + eval agent loop (keep train/eval format identical).
2026-10-21. Imported by data/build_dataset.py and eval/agent_loop.py."""
import json, re

# System prompt used BOTH in SFT data and in the eval agent loop. The office task prompt (rules + request) is the user turn,
# exactly as run_office_task.PROMPT renders it (minus the harness hint).
SYSTEM = ("你是一个在 Linux 终端里工作的智能体。你只能通过 bash 工具执行命令来完成用户交给你的任务，"
          "一次可以并行发出多个相互独立的命令。任务全部完成后，用简短的中文总结你做了什么。")

TOOLS = [{
    "type": "function",
    "function": {
        "name": "bash",
        "description": "在当前工作目录执行一条 bash 命令，返回标准输出和标准错误。",
        "parameters": {"type": "object",
                       "properties": {"command": {"type": "string", "description": "要执行的 bash 命令"}},
                       "required": ["command"]},
    },
}]

MAX_TOOL_OUTPUT = 8000          # chars; longer outputs are cut identically in train and eval
TRUNC_NOTE = "\n...[输出过长，已截断]"
BLOCKED_MSG = "错误：该命令被禁止（只能通过 office 命令访问公司系统）。"


def compact_json(text):
    """The office CLI prints pretty JSON (indent=1). Re-dump every top-level JSON value compactly (~25% fewer tokens).
    Applied identically to training data and to live tool output in the eval loop. Non-JSON text is returned unchanged."""
    s = (text or "").strip()
    if not s or s[0] not in "[{":
        return text
    dec, i, outs = json.JSONDecoder(), 0, []
    try:
        while i < len(s):
            o, i = dec.raw_decode(s, i)
            outs.append(json.dumps(o, ensure_ascii=False, separators=(",", ":")))
            while i < len(s) and s[i] in " \r\n\t":
                i += 1
    except ValueError:
        return text
    return "\n".join(outs)


def fmt_output(text, error=None):
    """Tool-result text shown to the model."""
    text = compact_json(text)
    if error:
        text = (text or "") + ("\n" if text else "") + "错误：" + str(error)
    text = text if text is not None else ""
    if len(text) > MAX_TOOL_OUTPUT:
        text = text[:MAX_TOOL_OUTPUT] + TRUNC_NOTE
    return text if text.strip() else "(无输出)"


# Harness hint appended to the instruction in the *_harness tasks:  "\n\n工作方法（务必遵守）：1) ... 再结束。"
HINT_RE = re.compile(r"\n*\s*工作方法（务必遵守）：.*?(?=\n\s*\n|\Z)", re.S)

# Assistant-side references to the hint (only a handful exist). Order matters.
ASSIST_SCRUB = [
    ("我先按工作方法列计划并核对所有信息来源", "我先列计划并核对所有信息来源"),
    ("按工作方法做最后一轮复查", "做最后一轮复查"),
    ("随后按工作方法复核发现", "随后复核发现"),
    ("按工作方法", ""),
    ("工作方法", "做法"),
    ("务必遵守", ""),
]


def strip_hint(prompt):
    return HINT_RE.sub("", prompt)


def scrub(text):
    for a, b in ASSIST_SCRUB:
        text = text.replace(a, b)
    return text


# Task -> family (base scenario). Held-out families are never trained on.
FAMILY_RULES = [
    (r"supplier_review|^t01[2345]|^t014p|^t015p|^t02[03]_|^t03[23]_", "supplier_review"),
    (r"procurement|^t021p|^t031", "procurement"),
    (r"leave|^t006|^t007|^t016|^t018|^t025|^t034", "leave_delegation"),
    (r"attendance|^t027|^t028|^t035", "attendance"),
    (r"contract|^t029|^t030|^t036", "contract"),
    (r"asset_onboarding|^t019|^t024", "asset_onboarding"),
    (r"^t00[189]_|^t010_|travel_reimburse|expense|fx_", "expense"),
    (r"^t003_|^t011_|manager_", "manager_approvals"),
    (r"^t002_|schedule_meeting", "scheduling"),
    (r"^t004_|ambiguous", "clarify"),
    (r"^t005_|client_event", "client_event"),
    (r"^t017_|teambuild", "teambuild"),
]


def family(task):
    for pat, fam in FAMILY_RULES:
        if re.search(pat, task):
            return fam
    return "other"


def kind(task):
    if "harness" in task:
        return "harness"
    if "notified" in task or task == "t018_leave_delegation_sheet_v3":  # v3: unread DM explicitly says the sheet/mail changed
        return "notified"
    if "silent" in task or re.match(r"t014p_|t015|t019p_|t021p_|t016_|t017_|t018_leave_delegation_sheet_v2", task):
        return "silent"
    return "normal"


def dumps(o):
    return json.dumps(o, ensure_ascii=False)
