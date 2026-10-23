# Qwen3-8B LoRA：在办公 Agent 基准上学会“收尾前主动重读”（ModelScope Notebook 操作手册）

> **Repo note (2026-10-23):** this packaged copy omits `rl/.venv`, `rl/tokenizer/`, `rl/dist/` (AutoDL deploy bundle + access notes) and the early SFT split `rl/data/out/`; regenerate the split with `data/build_dataset.py` (needs the raw `office/runs*`, not shipped) and the bundle with `make_bundle.sh`. `office_env/tasks/` is filled by `make_bundle.sh`.


> 准备于 2026-10-21。沙箱里没有 GPU，所以这里只做了 CPU 上能跑的部分：建数据、格式校验、评测环境回放自测。训练和 vLLM 评测都需要在 Notebook 上跑。
> 目标：把 harness 任务里的“完成后重读”提示从 prompt 里删掉，只保留模型的行为，用 SFT 把这个行为蒸馏进 Qwen3-8B；然后在**从未训练过的任务家族**上、**不给提示**的情况下，看静默变更任务的通过率能不能提高。

## 0. 目录（全部在 `rl/` 下）

| 路径 | 作用 |
|---|---|
| `common.py` | 训练和评测共用的 system prompt、bash 工具 schema、工具输出格式（JSON 压缩，单条上限 8000 字符）、harness 提示的正则、任务家族映射 |
| `data/build_dataset.py` | 从 `office/runs*`（只读）构建 SFT 数据，按家族切分，统计 token 长度（在沙箱上跑，Notebook 不需要） |
| `data/validate_dataset.py` | 格式 / 泄漏 / 切分检查；加 `--swift` 会用 ms-swift 的 qwen3 模板逐条编码，并检查 label |
| `data/out/` | 构建好的数据（未随仓库提供，用 `data/build_dataset.py` 重新生成）：`train/val/heldout.{swift,openai}.jsonl`、`probe_longest.*`、`manifest.csv`、`split.json`、`stats.md` |
| `train/train_swift.sh` | 主训练脚本（ms-swift，QLoRA，可跨会话续训） |
| `train/train_trl.py` + `train/sft_tokenize.py` | 备用训练脚本（TRL SFTTrainer；没装 TRL 时退回 transformers.Trainer），mask 规则和 swift 一致 |
| `eval/serve_vllm.sh` | 用 vLLM 起 OpenAI 兼容服务（base / base+LoRA / 合并后的模型） |
| `eval/agent_loop.py` | 评测 Lane A：一个任务跑一次。复刻 `run_office_task.py` 的环境搭建和打分，但用和训练数据**完全相同**的格式 |
| `eval/run_eval.py` + `eval/suites.json` | 按评测集批量跑，可断点续跑，并生成对比报告 |
| `eval/opencode_lane/` | 可选的 Lane B：用原基准的 OpenCode harness 去连 vLLM（自定义 provider 配置 + 改写后的 runner 副本） |
| `office_env/` | 办公环境副本（server.py / seed.py / schema.sql / 107 个任务 / office CLI / 参考通过率）。原 `office/` 没有改动 |
| `setup_notebook.sh` | 检查环境、补装小依赖，可选下载模型 |
| `make_bundle.sh` → `dist/rl_bundle.tar.gz` | 打包上传到 Notebook 用的压缩包（不含模型权重） |

## 1. 数据（快照：2026-10-21 约 17:05 CST）

**样本来源**：`result.json` 里 resolved=true 且 audit=="ok" 的轨迹，并且要和 summary CSV 的最后一行一致；`runs/` 里是 deepseek-v4.1-flash，`runs_x/` 里另有少量其他模型的通过轨迹（glm / minimax / qwen3.8-flash）。只用了 bash 和 todowrite 工具的轨迹才收录（因用 read/write/invalid 工具丢弃 8 条）。

**处理方式**
- harness 任务（t020/t031/t032/t033/t034；t035/t036 属于留出家族）：从 user prompt 里删掉 `工作方法（务必遵守）：…再结束。`。删完后的 prompt 已逐字核对，**和对应的静默任务 prompt.md 完全一致**（t031→t021、t020→t014、t032→t015p_s1、t033→t015p_s2、t034→t025、t035→t027_v2、t036→t029_v9）。助手文本里提到“工作方法”的 3 处一并改写，最终数据里不再出现“工作方法”和“务必遵守”。
- OpenCode 的并行工具调用：同一个 messageID 合成一条 assistant 消息，里面带多个 tool_calls。
- `todowrite` 转成 assistant 文本里的“计划：[✓]…”清单，保留“先列计划”的行为；评测时只有 bash 工具。
- 工具输出：把 office CLI 打印的缩进 JSON 重新压缩成紧凑 JSON，token 减少约 25%。评测环境做同样的处理，回放自测里训练记录和实时输出逐字一致。
- system prompt 是 `common.SYSTEM`；user 消息就是 `run_office_task.PROMPT`（规则 + 请求）。

**切分（按家族，留出家族从不进入 train/val）**
- 训练/验证家族：supplier_review、procurement、leave_delegation、expense、scheduling、clarify、client_event、teambuild
- 留出家族：**attendance、contract、asset_onboarding、manager_approvals**。前三个是静默变更场景；manager_approvals 用来留出一组“正常任务”，检查模型有没有退化
- 平衡方式：harness 全部收录；notified 每个任务最多 12 条；normal 每个任务最多 6 条；silent 中自发通过的，每个任务最多 3 条；非 harness 样本总数不超过 1.5 × harness 数。val 按类型分层随机抽约 10%。

| split | 条数 | harness | notified | normal | silent |
|---|---|---|---|---|---|
| train | 171 | 68 | 32 | 30 | 41 |
| val | 19 | 8 | 4 | 3 | 4 |
| heldout（只算 loss 或作参考，不训练） | 261 | 41 | 110 | 38 | 72 |

**长度**（Qwen3-8B tokenizer 精确计数，含 tools 模板）：train 平均 12.0k，p50 11.2k，p90 18.5k，p95 21.7k，最长 25.7k。harness 样本最长（平均 15.1k，p90 21.9k）。
- 用 `max_length 16384` 会丢 35 条，其中 28 条是 harness，**不可取**。默认用 **24576**，只丢 1 条。
- 24k 长度在 24GB 显卡上只有 **QLoRA + liger-kernel（融合 lm_head+CE，避免 24k×152k 的 logits）+ gradient checkpointing** 这一种组合放得下。完整数字见 `data/out/stats.md` 和 `split.json`，每条样本的长度见 `manifest.csv`。

## 2. Notebook 上的步骤

假设镜像是 CUDA 12.8 + torch 2.10，GPU 24GB，持久化目录为 `/mnt/workspace`。pip 安装的包不跨会话保留，所以每个新会话都要先执行第 2 步。

```bash
# 1) 上传 dist/rl_bundle.tar.gz 到 /mnt/workspace 后：
cd /mnt/workspace && tar xzf rl_bundle.tar.gz && cd rl

# 2) 环境检查 + 补装 liger-kernel / bitsandbytes（阿里云 PyPI 镜像）；首次加 download 从 ModelScope 下载 Qwen3-8B（约 16.4GB）
bash setup_notebook.sh download          # 以后的会话：bash setup_notebook.sh

# 3) 数据校验（CPU，约 1-2 分钟）；--swift 会用 Notebook 上的 ms-swift 逐条编码并检查 label
python data/validate_dataset.py --swift --tokenizer /mnt/workspace/models/Qwen3-8B
python train/check_masks.py              # TRL 备用路径的 mask 检查
```

### 2.1 先跑基线：base 模型能不能正常操作工具（约 0.5 GPU 小时）
```bash
bash eval/serve_vllm.sh base                                     # 起服务，模型名 qwen3-8b，端口 8000
python eval/run_eval.py --suite baseline_normal --model qwen3-8b --tag base --n 1 --concurrency 3
```
**判断标准**：10 个普通任务里，至少有大部分 `audit=ok`（也就是调用了 finish、没有 TRUNCATED），且 result.json 里的 `malformed` 很低，就算“会用工具”。如果几乎全是 `TRUNCATED:no_finish` 或 malformed 很多，先排查工具解析（看 `/mnt/workspace/eval_runs/base/<task>/1/transcript.jsonl`），可以试 `--thinking`。工具都用不好的话，在上面做 SFT 意义不大。

### 2.2 base 的完整对照（约 1.5–2.5 GPU 小时，n=3）
```bash
python eval/run_eval.py --suite main --model qwen3-8b --tag base --n 3 --concurrency 3
python eval/run_eval.py --suite heldout_harness_hint --model qwen3-8b --tag base_hint --n 3 --keep-hint   # 可选：带提示的上限参考
kill $(cat /mnt/workspace/logs/vllm.pid)                          # 训练前释放显存
```

### 2.3 训练
```bash
bash train/train_swift.sh probe        # 先用最长的 4 条样本跑 2 步，确认 24k 不爆显存（约 10 分钟）；记下 s/it 估算总时长
bash train/train_swift.sh              # 正式训练，后台运行：tail -f /mnt/workspace/logs/train.log
# 会话到 10 小时被关后：进入新会话，cd /mnt/workspace/rl && bash setup_notebook.sh && bash train/train_swift.sh   （自动从最新的 checkpoint 续训）
tensorboard --logdir /mnt/workspace/ckpt/qwen3-8b-office-lora --port 6006   # 可选
```
默认超参：QLoRA nf4，r=32，α=64，dropout 0.05，all-linear，lr 1e-4（cosine，warmup 5%），3 epoch，batch 1 × GA 16（每个 epoch 约 11 步，共约 33 步），每 5 步保存并在 val 上评估，`loss_scale ignore_empty_think`，`agent_template hermes`。
- 显存不够：`MAXLEN=20480 bash train/train_swift.sh`（会多丢约 10 条 harness），或 `RANK=16`。
- `--use_liger_kernel` 装不上：只能 `MAXLEN=12288`（会丢大半 harness），或换 unsloth。
- ms-swift 有问题时：`python train/train_trl.py --probe`，然后 `python train/train_trl.py`（输出到 `/mnt/workspace/ckpt/qwen3-8b-office-lora-trl`，续训方式相同）。

### 2.4 评测 LoRA
```bash
CK=$(ls -d /mnt/workspace/ckpt/qwen3-8b-office-lora/*/checkpoint-* | sort -t- -k2 -n | tail -1)   # 或者挑 val loss 最低的那个
bash eval/serve_vllm.sh lora "$CK"      # 同一个服务里有两个模型名：qwen3-8b（base）和 office-lora
python eval/run_eval.py --suite main --model office-lora --tag lora --n 3 --concurrency 3
python eval/run_eval.py --report base,lora     # 并排对比 -> /mnt/workspace/eval_runs/report_base_vs_lora.md
```
如果 vLLM 的 LoRA 有问题，可以先合并：`swift export --adapters "$CK" --merge_lora true`，再 `bash eval/serve_vllm.sh merged <合并目录>`，用 `--model office-merged`。

**没有 vLLM 时的备选（未验证）**：`swift deploy --model /mnt/workspace/models/Qwen3-8B --adapters office-lora=$CK --infer_backend pt --agent_template hermes --enable_thinking false --max_length 32768 --served_model_name qwen3-8b --port 8000`。pt 后端速度很慢，需要把 `--n` 降到 1。

### 2.5 评测集（`eval/suites.json`）及读法
| 组 | 任务 | 说明 |
|---|---|---|
| heldout_silent | t027_attendance_silent_v2, t029_contract_silent_v9, t019_asset_onboarding_silent, t019p_s2, t019p_s14 | **核心指标**：家族没参与训练，也不给提示。参考通过率（deepseek/OpenCode）：0/16, 0/16, 8/47, 4/16, 3/16 |
| heldout_notified | t028_v2, t030_v9, t024 | 同家族的通知版，用来对照 |
| heldout_normal | t003, t011 | 留出的普通任务，查退化 |
| infamily_normal | t001, t002, t008, t012 | 训练家族里的普通任务，查退化 |
| infamily_silent_contaminated | t021, t014, t025 | 这些任务的 harness 版本已经训练过，只能说明分布内效果，**不能当泛化证据** |
| heldout_harness_hint | t035, t036（带提示） | 带提示时的上限参考 |
| baseline_normal | 10 个普通任务 | 第 2.1 步的基线 |

`pass` 的定义：verify 通过，并且 audit=ok（调用了 finish、没有 LEAK）。n=3 时每格只有 3 次，方差很大，结论要看合计；可以的话 heldout_silent 跑 n=5。

## 3. 模型端点的选择方式（原基准 runner）
`office/run_office_task.py` 用的是 `opencode run -m <MODEL>`，环境变量 `OPENCODE_CONFIG=/workspace/tools/traj-opencode.json`、`XDG_DATA_HOME=/workspace/tools/opencode-data`（里面是 opencode-go 的鉴权）。MODEL 默认是 `opencode-go/deepseek-v4.1-flash`（带 `--variant max`）；传 `--model X` 会变成 `opencode-go/X`，结果写到 `runs_x/`；传 `--agent pi` 则走本地 magpie 网关（`pi-agent/models.json` 指向 gw_throttle 的 3426 端口）。**没有 base-URL 参数**，端点完全由 OPENCODE_CONFIG 里的 provider 决定。所以 Lane B 自带一份 `eval/opencode_lane/opencode-vllm.json`（`@ai-sdk/openai-compatible` provider 指向 `http://127.0.0.1:8000/v1`），配合 runner 副本 `run_office_task_vllm.py`，不修改原文件。
Lane B 需要在 Notebook 上装 node 和 opencode，还会额外引入约 5k token 的 OpenCode system prompt，这和训练格式不一致，所以只作为次要的“同 harness”核对。**主指标看 Lane A。**

## 4. GPU 时间预估（按 A10 级别 24GB 卡估算，实际以 probe 测得的 s/it 为准）
| 步骤 | 预计 |
|---|---|
| 环境 + 下载模型 | 0.3 h |
| 基线 baseline_normal（10 次） | 0.3–0.5 h |
| base main（17 个任务 × 3） | 1.5–2.5 h |
| 训练：171 条 × 约 12k token ≈ 2.0M token/epoch，3 epoch | 4–7 h（QLoRA 反量化 + 重计算开销大） |
| LoRA main（17 × 3） | 1.5–2.5 h |
| **合计** | **约 8–13 GPU 小时，分 2 个会话**：会话 1 跑基线、base 评测，然后启动训练；会话 2 续训，然后跑 LoRA 评测 |

## 5. 风险 / 未决问题
1. **显存**：24k QLoRA 的显存只是估算，沙箱里没 GPU，没实测。必须先跑 `probe`。liger-kernel 是硬依赖。
2. **基础能力**：Qwen3-8B 不一定能稳定使用 `office` 这套 CLI，所以 2.1 是闸门。
3. **数据量小**：只有 171 条（harness 68 条），全部来自更强的教师模型，而且大部分是 deepseek，有风格迁移和过拟合的风险。要看 val loss，挑 checkpoint 时参考评测结果，不要只看最后一步。
4. **非思考 SFT**：教师轨迹没有导出推理内容，所以按 enable_thinking=false 训练和评测。思考模式下的效果没有评估，SFT 也可能削弱思考模式。
5. **QLoRA adapter 挂在 bf16 base 上推理**（vLLM LoRA 或合并）：存在轻微的量化不一致，通常可以接受。
6. **隔离**：Notebook 上没有 isolate.sh 的挂载命名空间。agent_loop 会拦截访问环境内部的命令（`office_env`、`.db`、`sqlite`、`/tasks/`、`server.py`、网络等），并做输出审计，LEAK 计为失败。训练数据里的 20,335 条命令都没有被误拦。
7. **Lane A 和原基准 harness 不同**：参考通过率（deepseek + OpenCode）只作背景，base 和 LoRA 之间比较才公平。
8. **数据快照**：本次构建时 Longhaul 流水线还在产出新轨迹（runs_x）。想用新数据，需要在沙箱上重新跑 `data/build_dataset.py`（带缓存，可多次调用直到扫描完成），再执行 `make_bundle.sh`。
9. **ms-swift 版本**：脚本参数按 ms-swift 4.6 源码核对过（`loss_scale ignore_empty_think`、`agent_template hermes`、tool_call/tool_response 数据格式在 3.x 和 4.x 通用）。如果镜像上的版本较老，个别参数名可能不同（例如 `--torch_dtype`），报错时 `swift sft --help | grep` 对照修改。
10. **未在 GPU 上验证的部分**：vLLM 的 hermes 工具解析效果（agent_loop 有兜底解析）、Lane B、`swift deploy` 备选方案。

## 6. 已在 CPU 上完成的自测
- `data/validate_dataset.py`：结构、工具调用 ID 配对、无提示残留、无禁用字符串、留出家族无泄漏、harness 去提示后与静默版 prompt 逐字相同、Qwen3 官方 chat template 渲染正常 → **OK**。
- `train/check_masks.py`：190 条样本的 label 覆盖全部 tool_call 和 `<|im_end|>`，不含 tool_response 和空 think，label 占比约 26% → **0 错误**。
- `eval/selftest_replay.py`：用 mock OpenAI 服务回放 10 条录制轨迹，经过 agent_loop 和真实 office 环境：**10/10 通过 verify**；工具输出 669/672 与训练数据逐字一致（3 处差异来自 `ls -la` 时间戳和 `date` 输出）。其中 4 条 harness 轨迹（已去提示）是在对应的静默任务（t025、t015p_s1、t015p_s2、t027_v2）上回放并通过的。
- 没做的：ms-swift 编码检查（沙箱内存只有 7GB，又在跑流水线，torch + swift 被 OOM kill），已放到 Notebook 第 3 步执行。
