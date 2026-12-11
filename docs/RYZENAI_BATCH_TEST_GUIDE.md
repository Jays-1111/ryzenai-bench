# RyzenAI 批量测试使用指南

本文档是早期 1.7.1 batch 路径的详细说明，保留用于排查旧 suite 和 `rai_bench.batch_171` 行为。当前主线请优先阅读 `docs/QUICKSTART.md` 和 `docs/DASHBOARD_GUIDE.md`：dashboard 已支持 1.8.0 LLM/VLM、功能/性能自动 runner 匹配、C++ `model_benchmark` wrapper、VLM benchmark、串行批量任务和 profile。

## 当前状态

当前 `configs/suites/qwen-smoke.json` 默认使用 `model_chat` runner，也就是 RyzenAI SDK 中的 Python OGA 示例脚本：

```text
components/ryzenai/1.7.1/sdk/LLM/example/model_chat.py
```

这条路径依赖 `ryzen-ai-1.7.1` conda 环境中的 Python、`onnxruntime_genai` 和相关依赖。当前项目会直接调用该 conda 环境中的 `python.exe`，避免 Windows `conda run` 在 GBK 输出下出现编码异常。

C++ OGA benchmark 路径已经由 `model_benchmark_wrapper.py` 封装，runner 名称是 `model_benchmark`，对应：

```text
components/ryzenai/1.7.1/sdk/LLM/example/model_benchmark.exe
```

wrapper 会准备临时运行目录和 SDK `deployment/` DLL，避免直接启动 exe 时加载系统旧版 DLL。

## 推荐使用顺序

新机器或新模型建议按这个顺序跑：

```powershell
python -m rai_bench.dashboard_server --project-root . --output-root real_output
python -m unittest discover -s tests -v
python -m rai_bench.batch_171 --config configs/suites/qwen-smoke.json --project-root . --output-root real_output --dry-run
python -m rai_bench.batch_171 --config configs/suites/qwen-smoke.json --project-root . --output-root real_output --only-model qwen2.5-3b-npu --only-case short-128-32 --stream-logs
python -m rai_bench.batch_171 --config configs/suites/qwen-smoke.json --project-root . --output-root real_output --stream-logs
```

第一条启动本地实时看板；第二条验证项目代码；第三条确认 suite 展开和模型 repo；第四条先验证 NPU 4K 短 case；第五条再跑完整 suite。

## 实时看板

启动：

```powershell
python -m rai_bench.dashboard_server --project-root . --output-root real_output
```

默认地址：

```text
http://127.0.0.1:8765
```

看板支持：

- 输入 Hugging Face repo id 或链接。
- 选择 `model_chat` 或 `model_benchmark` runner。
- 设置 prompt/output token。
- 启动自动下载和测试。
- 查看设备与 SDK 检测结果。
- 轮询显示任务状态和性能结果。
- 从 SQLite 自动加载历史性能结果，重启看板后仍可查看已有数据。
- 每次测试生成唯一 run/attempt 标识，同模型重复运行不会覆盖历史记录。

模型输入示例：

```text
amd/Qwen2.5_3B_Instruct_rai_1.7.1_npu_4K
https://huggingface.co/amd/Qwen2.5_3B_Instruct_rai_1.7.1_npu_4K
```

看板 API：

```text
GET  /api/environment?runner=model_chat
GET  /api/runs
POST /api/runs
GET  /api/runs/<job_id>
GET  /api/results
```

任务启动前会先检测设备和 SDK 条件。当前选择 `model_chat` 时，只强制检查 Python runner 所需条件；不会因为 C++ `model_benchmark` 路径尚未稳定而阻断 Python 测试。

看板中有两类数据：

- 任务状态：当前服务进程内的实时 job 状态，重启服务后会清空。
- 性能结果：从 `real_output/results/db/rai_bench.sqlite` 读取的持久化结果，重启服务后仍会展示。

## 环境检测

### 检查 Python/Conda 环境

```powershell
conda env list
```

确认存在：

```text
ryzen-ai-1.7.1
```

检查 OGA Python 包是否可用：

```powershell
conda run -n ryzen-ai-1.7.1 python -c "import onnxruntime_genai as og; print(og.__version__)"
```

### 检查项目内 SDK 组件

```powershell
Test-Path ".\components\ryzenai\1.7.1\sdk\LLM\example\model_chat.py"
Test-Path ".\components\ryzenai\1.7.1\sdk\deployment\onnx_custom_ops.dll"
```

如果组件缺失，重新从系统 SDK 导入：

```powershell
python -m rai_bench.components import --version 1.7.1 --source "C:\Program Files\RyzenAI\1.7.1" --project-root "."
```

### 检查模型 catalog

```powershell
python -m rai_bench.model_catalog refresh --project-root . --version 1.7.1
```

输出：

```text
models/ryzenai/1.7.1/catalog.json
models/ryzenai/1.7.1/catalog.md
```

检查某个模型是否在 1.7.1 catalog 中：

```powershell
Select-String -Path ".\models\ryzenai\1.7.1\catalog.md" -Pattern "Qwen2.5_3B_Instruct"
```

### 单独下载模型

默认使用 Hugging Face SDK，不再默认 `git clone`：

```powershell
python -m rai_bench.model_catalog download amd/Qwen3-1.7B-awq-quant-onnx-hybrid --project-root . --version 1.7.1
```

下载当前 suite 的 Qwen2.5 3B NPU 4K 模型：

```powershell
python -m rai_bench.model_catalog download amd/Qwen2.5_3B_Instruct_rai_1.7.1_npu_4K --project-root . --version 1.7.1
```

必要时可用 git 兜底：

```powershell
python -m rai_bench.model_catalog download amd/Qwen3-1.7B-awq-quant-onnx-hybrid --project-root . --version 1.7.1 --method git
```

## 批量测试配置

默认 suite：

```text
configs/suites/qwen-smoke.json
```

它定义了：

- `models`: 要测试的模型列表和 alias。
- `cases`: prompt/output token 组合。
- `runner`: 当前默认是 `model_chat`。
- `auto_download`: 缺模型时自动下载。

当前模型范围：

```text
qwen3-1.7b-hybrid -> amd/Qwen3-1.7B-awq-quant-onnx-hybrid
qwen3-4b-hybrid -> amd/Qwen3-4B-awq-quant-onnx-ryzenai-1.7-hybrid
qwen2.5-3b-npu -> amd/Qwen2.5_3B_Instruct_rai_1.7.1_npu_4K
```

`qwen2.5-3b-npu` 当前使用 RyzenAI 1.7.1 官方 Full Fusion NPU 4K 模型，适合当前 `128+32`、`512+128` 这类短/中等 token case。若要测试长上下文，应切换到 `amd/Qwen2.5_3B_Instruct_rai_1.7.1_npu_16K`。

不要把 `amd/Qwen2.5-3B-Instruct-onnx-ryzenai-npu` 放进 1.7.1 suite。该 repo 不在当前 1.7.1 catalog 中，曾触发 `prefill.bin failed: 6` 这类初始化错误。

当前 case：

```text
short-128-32
medium-512-128
```

## 预览测试计划

只展开配置，不下载、不运行：

```powershell
python -m rai_bench.batch_171 --config configs/suites/qwen-smoke.json --project-root . --output-root real_output --dry-run
```

预期看到类似：

```text
Loaded suite qwen-smoke: 6 attempts
- qwen3-1.7b-hybrid-short-128-32: amd/Qwen3-1.7B-awq-quant-onnx-hybrid model_chat 128+32
```

## 正式运行

运行全量 suite：

```powershell
python -m rai_bench.batch_171 --config configs/suites/qwen-smoke.json --project-root . --output-root real_output --stream-logs
```

只跑一个模型：

```powershell
python -m rai_bench.batch_171 --config configs/suites/qwen-smoke.json --project-root . --output-root real_output --only-model qwen3-1.7b-hybrid --stream-logs
```

只跑一个 case：

```powershell
python -m rai_bench.batch_171 --config configs/suites/qwen-smoke.json --project-root . --output-root real_output --only-case short-128-32 --stream-logs
```

只跑一个模型的一个 case：

```powershell
python -m rai_bench.batch_171 --config configs/suites/qwen-smoke.json --project-root . --output-root real_output --only-model qwen3-1.7b-hybrid --only-case short-128-32 --stream-logs
```

只跑当前 Qwen2.5 3B NPU 4K 短 case：

```powershell
python -m rai_bench.batch_171 --config configs/suites/qwen-smoke.json --project-root . --output-root real_output --only-model qwen2.5-3b-npu --only-case short-128-32 --stream-logs
```

## 输出文件

批量测试会输出：

```text
real_output/results/raw/qwen-smoke.jsonl
real_output/results/db/rai_bench.sqlite
real_output/reports/qwen-smoke-summary.csv
real_output/reports/qwen-smoke-dashboard-data.js
real_output/artifacts/logs/qwen-smoke/*.stdout.txt
real_output/artifacts/logs/qwen-smoke/*.stderr.txt
real_output/artifacts/logs/qwen-smoke/*.preflight.json
```

推荐先看：

```text
real_output/reports/qwen-smoke-summary.csv
```

它包含看板兼容字段：

```text
model,baseModel,mode,platform,version,prompt,output,ttft,tokenSpeed,e2e,memory,status,attempt_id,runner
```

`--stream-logs` 的控制台输出是精简摘要。模型生成文本、SDK warning、完整 traceback 会保存到 `stdout.txt` 和 `stderr.txt`，不会直接刷屏。

## 对接性能看板

默认生成：

```text
real_output/reports/qwen-smoke-dashboard-data.js
```

如果想直接覆盖性能看板的数据文件：

```powershell
python -m rai_bench.batch_171 --config configs/suites/qwen-smoke.json --project-root . --output-root real_output --dashboard-data-js C:\sj\SDK\llm_performance_dashboard\data.js --stream-logs
```

## Python runner 调用流程

入口命令：

```powershell
python -m rai_bench.batch_171 --config configs/suites/qwen-smoke.json --project-root . --output-root real_output --stream-logs
```

调用流程：

```text
rai_bench.batch_171.main()
  -> load_suite_config()
  -> expand_suite_attempts()
  -> run_suite()
     -> build_default_sdk_manifest()
     -> detect_host_profile()
     -> resolve_suite_model_dir()
        -> 检查模型是否完整
        -> 不完整时调用 huggingface_hub.snapshot_download()
     -> prepare_model_runtime_config()
        -> 把 custom_ops_library 改成 deployment DLL 的绝对路径
        -> 为 Qwen3 生成兼容 chat_template.jinja
     -> load_model_manifest_from_dir()
     -> evaluate_preflight.from_manifests()
     -> execute_benchmark_case()
        -> runners.build_command()
           -> build_model_chat_command()
        -> _conda_streaming_executor()
           -> 定位 ryzen-ai-1.7.1 环境 python.exe
           -> run_subprocess_streaming()
              -> python model_chat.py -m <model> -pr <prompt> -l <prompt_tokens> -or <output_tokens> --timings
     -> persist_attempt()
     -> write_suite_dashboard_export()
```

实际执行命令形态：

```powershell
C:\Users\devtech\miniconda3\envs\ryzen-ai-1.7.1\python.exe `
  C:\sj\RyzenAI\RAI171_agent\components\ryzenai\1.7.1\sdk\LLM\example\model_chat.py `
  -m C:\sj\RyzenAI\RAI171_agent\models\ryzenai\1.7.1\<model-dir> `
  -pr C:\sj\RyzenAI\RAI171_agent\components\ryzenai\1.7.1\sdk\LLM\example\amd_genai_prompt.txt `
  -l 128 `
  -mpt 4096 `
  -or 32 `
  --timings
```

## 当前 Python 路径为什么需要 chat template

`model_chat.py` 是 chat 示例脚本。它会把 system/user prompt 包装成 chat 模型格式，再送入 OGA tokenizer。

Qwen3 模型自带的 `tokenizer_config.json` 中 chat template 使用了部分当前 OGA tokenizer 不支持的写法，因此 batch 会在模型目录生成兼容的：

```text
chat_template.jinja
```

如果后续改成纯 C++ `model_benchmark.exe` 路径，原则上不应该依赖这一步。

## 当前 Python 路径为什么需要 conda

因为 `model_chat.py` 会导入：

```python
import onnxruntime_genai as og
```

因此需要 `ryzen-ai-1.7.1` conda 环境提供：

- Python 解释器。
- `onnxruntime_genai` Python 包。
- `onnxruntime` 相关包。
- conda 环境中的 DLL 搜索路径。

为避免 `conda run` 在 Windows GBK 输出上崩溃，batch 当前直接调用目标环境中的：

```text
C:\Users\devtech\miniconda3\envs\ryzen-ai-1.7.1\python.exe
```

并设置：

```text
PYTHONUTF8=1
PYTHONIOENCODING=utf-8
```

## 模型选择规则

RyzenAI 1.7.1 测试应优先使用 catalog 中带 `_rai_1.7.1_` 的官方模型 repo。NPU 模型分两类：

- Full Fusion NPU 4K：repo 通常包含 `_rai_1.7.1_npu_4K`，总 token 数不超过 4096，适合短上下文吞吐测试。
- Token Fusion NPU 16K：repo 通常包含 `_rai_1.7.1_npu_16K`，支持长上下文，适合 16K 以内场景。

当前 `qwen-smoke` 的 `128+32` 和 `512+128` 都远低于 4096，因此默认选择 `amd/Qwen2.5_3B_Instruct_rai_1.7.1_npu_4K`。

## 已验证的 Python runner 结果

已验证命令：

```powershell
python -m rai_bench.batch_171 --config configs/suites/qwen-smoke.json --project-root . --output-root real_output --only-model qwen3-1.7b-hybrid --only-case short-128-32 --stream-logs
```

结果：

```text
Completed suite qwen-smoke: 1/1 passed
```

示例指标：

```text
model=Qwen3-1.7B
prompt=128
output=32
ttft=0.36s
tokenSpeed=25.83 tokens/s
e2e=5.53s
memory=5.72GB
```

当前 suite 配置 dry-run 已验证会展开为：

```text
qwen2.5-3b-npu-short-128-32: amd/Qwen2.5_3B_Instruct_rai_1.7.1_npu_4K model_chat 128+32
qwen2.5-3b-npu-medium-512-128: amd/Qwen2.5_3B_Instruct_rai_1.7.1_npu_4K model_chat 512+128
```

首次运行新的 1.7.1 NPU 4K 模型时会自动下载模型，耗时取决于 Hugging Face LFS 下载速度。

## 常见问题

### 看到 `prefill.bin failed: 6`

优先检查模型 repo 是否正确。如果 suite 使用的是：

```text
amd/Qwen2.5-3B-Instruct-onnx-ryzenai-npu
```

请改成 1.7.1 catalog 中的：

```text
amd/Qwen2.5_3B_Instruct_rai_1.7.1_npu_4K
```

或者长上下文版本：

```text
amd/Qwen2.5_3B_Instruct_rai_1.7.1_npu_16K
```

### 控制台没有完整模型输出

这是预期行为。`--stream-logs` 只显示模型加载、timing、attempt 状态和关键错误。完整 stdout/stderr 在：

```text
real_output/artifacts/logs/qwen-smoke/
```

### 重跑 suite 后 raw JSONL 没有历史记录

同名 suite 每次运行会重置 `real_output/results/raw/qwen-smoke.jsonl`，避免历史 attempt 混进本次结果。SQLite 会用 `attempt_id` 做 upsert，便于 dashboard 查询最新结果。

## C++ OGA benchmark 补齐目标

客户部署场景更常用 C++，所以后续应把 `model_benchmark` 路径补成一等能力。

目标调用形态：

```powershell
C:\sj\RyzenAI\RAI171_agent\components\ryzenai\1.7.1\sdk\LLM\example\model_benchmark.exe `
  -i C:\sj\RyzenAI\RAI171_agent\models\ryzenai\1.7.1\<model-dir> `
  -f C:\sj\RyzenAI\RAI171_agent\components\ryzenai\1.7.1\sdk\LLM\example\amd_genai_prompt.txt `
  -l 128 `
  -g 32
```

C++ 路径应该做到：

- 不依赖 `model_chat.py`。
- 不依赖 chat template 修正。
- 不依赖 Python package。
- 只依赖 C++ exe、模型文件、`genai_config.json` 和 deployment DLL。
- 能正确解析 C++ stdout 中的 TTFT、TPS、E2E 等指标。
- 能输出同样的 JSONL、SQLite、summary CSV、dashboard data。

## C++ OGA benchmark 当前差距

本机已观察到 C++ runner 直接启动失败：

```text
0xC0000135
```

这是 Windows DLL 依赖加载失败的典型错误。

需要补齐：

- C++ runner 的工作目录策略。
- `PATH` 注入 `deployment` 目录。
- `genai_config.json` 中 `custom_ops_library` 的绝对路径处理。
- `model_benchmark.exe` 所需 DLL 的完整性检查。
- C++ runner 的最小 `--help` 或 smoke 启动验证。
- C++ runner 输出解析与 dashboard 字段映射。

## 建议的 C++ 补齐实现步骤

1. 新增 C++ runtime preflight。
   - 检查 `model_benchmark.exe`。
   - 检查 `deployment\onnx_custom_ops.dll`、`onnxruntime-genai.dll`、`onnxruntime.dll`、`DirectML.dll` 等 DLL。
   - 检查模型 `genai_config.json` 声明的 `model.onnx`、`.data`、`model.pb.bin`。

2. 新增 C++ execution wrapper。
   - `cwd` 设置为可找到 DLL 的 runtime 目录，或直接设置 `PATH`。
   - 禁止使用 `conda run`。
   - 使用 UTF-8 容错采集 stdout/stderr。

3. 为 `configs/suites/` 增加 C++ suite。

   示例：

   ```text
   configs/suites/qwen-smoke-cpp.json
   ```

   其中 case 使用：

   ```json
   "runner": "model_benchmark"
   ```

4. 用一个小模型或短 case 验证 C++ runner。

   推荐先跑：

   ```powershell
   python -m rai_bench.batch_171 --config configs/suites/qwen-smoke-cpp.json --only-model qwen3-1.7b-hybrid --only-case short-128-32 --stream-logs
   ```

5. 确认 C++ 和 Python runner 的指标口径。
   - `model_chat`: `New tokens per second` 映射到 `decode_tps`。
   - `model_benchmark`: `TPS` 或 `tokens/s` 映射到 `tokens_per_sec`。
   - 看板 `tokenSpeed` 优先用 `decode_tps`，否则用 `tokens_per_sec`。

## 回归测试

运行全部单测：

```powershell
python -m unittest discover -s tests -v
```

当前验证过：

```text
67 tests OK
```
