#!/bin/bash
# One-time (per session: pip installs are NOT persistent on ModelScope notebooks) environment check + setup. 2026-10-21.
#   bash setup_notebook.sh            # check GPU / packages, install missing small deps from the PyPI mirror
#   bash setup_notebook.sh download   # also download Qwen3-8B from ModelScope to /mnt/workspace/models/Qwen3-8B (~16.4GB)
set -uo pipefail
MODEL_DIR=${MODEL_DIR:-/mnt/workspace/models/Qwen3-8B}
PIP_INDEX=${PIP_INDEX:-https://mirrors.aliyun.com/pypi/simple}
echo "== GPU"; nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv || echo "no GPU?"
echo "== python/torch"; python -c "import torch,sys;print(sys.version.split()[0],'torch',torch.__version__,'cuda',torch.version.cuda,'avail',torch.cuda.is_available())"
check() { python -c "import $1;print('$1',getattr($1,'__version__','?'))" 2>/dev/null || { echo "$1 MISSING"; return 1; }; }
for m in transformers peft swift vllm bitsandbytes liger_kernel flash_attn trl modelscope datasets; do check $m; done
# small, torch-independent deps: install if missing (never reinstall torch: --no-deps for liger)
python -c "import liger_kernel" 2>/dev/null || pip install -q -i "$PIP_INDEX" --no-deps liger-kernel
python -c "import bitsandbytes" 2>/dev/null || pip install -q -i "$PIP_INDEX" bitsandbytes
python -c "import swift" 2>/dev/null || pip install -q -i "$PIP_INDEX" 'ms-swift>=3.8'
echo "NOTE: if vllm is MISSING, do NOT 'pip install vllm' blindly (it pins its own torch). Use the fallback in README (swift deploy)."
if [ "${1:-}" = "download" ]; then
  python - <<E
from modelscope import snapshot_download
p = snapshot_download('Qwen/Qwen3-8B', local_dir='$MODEL_DIR')
print('model at', p)
E
  du -sh "$MODEL_DIR"
fi
echo "== disk"; df -h /mnt/workspace | tail -1
