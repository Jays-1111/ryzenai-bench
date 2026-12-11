# RyzenAI 自动化测试平台设计

> 历史设计快照：本文记录 1.8.0 接入初期的设计目标。当前实现状态以根目录 `README.md`、`docs/QUICKSTART.md`、`docs/DASHBOARD_GUIDE.md` 和 `docs/MODEL_CATALOG.md` 为准。

## 背景

当前项目已经具备 RyzenAI 1.7.1 OGA 文本模型测试能力，包括模型 catalog、Hugging Face 下载、batch suite、preflight、SQLite 持久化、dashboard 和报告导出。

新的目标是将它升级为产品级自动化测试平台，支持 RyzenAI SDK 持续更新后的自动发现、安装/导入、模型下载、功能验证和性能测试。当前 1.8.0 catalog 已覆盖 LLM/VLM：本地 catalog 中共有 71 个模型，其中 VLM 3 个。

## 产品目标

平台应像一个本地测试产品，而不是一组脚本。用户启动 dashboard 后，可以完成以下闭环：

1. 自动检测本机 RyzenAI SDK 版本。
2. 如果目标 SDK 未安装，提示并支持一键启动本地安装包。
3. 安装完成后重新检测 SDK、runner、驱动和设备状态。
4. 自动刷新对应 SDK 版本的模型 catalog。
5. 下载或修复不完整模型。
6. 根据模型类型选择正确测试 runner。
7. 分别执行功能验证和性能基准。
8. 将结果持久化到 SQLite，并在 dashboard 中展示历史和实时任务。

## 非目标

首期不做以下能力：

- 不绕过 AMD 官方下载页面的登录、许可或人工确认。
- 不强制静默安装 MSI，因为这通常需要管理员权限和厂商 installer 参数确认。
- 不自行实现完整 OGA C++ 应用，只优先使用 RyzenAI SDK 自带 sample runner。
- 不把 VLM 的图片/视频质量评估做成自动打分，只做基础功能正确性验证和性能采集。

## 推荐路线

继续改造当前项目，不新建项目。

原因：

- 当前项目已有下载、preflight、batch、结果持久化、dashboard 和报告链路。
- 新需求主要是架构泛化，不是完全不同的产品。
- 保留现有 1.7.1 能力，可以用作回归基线。

项目会从“1.7.1 文本 OGA benchmark 工具”升级为“多 SDK 版本 RyzenAI 模型自动化测试平台”。

## Lemonade 方案借鉴

Lemonade 的定位是本地 AI runtime/server。它提供安装包、GUI、CLI、API endpoint，并将文本、视觉、图片、语音等能力统一到本地服务中。公开资料显示，它强调 OpenAI-compatible API、本地隐私、多模态、可嵌入 SDK，以及根据硬件自动选择后端。参考：

- https://lemonade-server.ai/
- https://github.com/lemonade-sdk/lemonade
- https://github.com/lemonade-sdk/ryzenai-server

Lemonade 对本项目最有价值的借鉴点不是 UI，而是架构边界：

1. Runtime/backend manager

   Lemonade 会管理底层后端，例如 RyzenAI server、llama.cpp、whisper.cpp、stable diffusion backend 等。对本项目来说，应把 RyzenAI SDK、sample runner、未来 C++ server 都抽象成 backend，而不是在业务逻辑里直接写死路径。

2. OpenAI-compatible facade

   Lemonade 通过 OpenAI-compatible API 让应用不关心底层是 NPU、GPU、CPU 还是具体引擎。对本项目来说，首期不需要完整实现 OpenAI API，但应预留 `api_runner` / `server_runner` 类型。未来可以测试 Lemonade Server、ryzenai-server 或自研 OGA server。

3. Backend 自动安装和进程管理

   Lemonade 的 backend 可以被下载、安装、启动和监控。对本项目来说，SDK manager 不应只检测静态目录，还应支持“安装包发现、启动安装、安装后检测、runner 进程管理、端口检测、日志采集”。

4. Model router

   Lemonade 会根据模型、recipe、硬件选择 backend。对本项目来说，catalog entry 应声明 `recipe`、`backend`、`runner` 和 `modalities`，由调度层自动选择测试方式。

5. 多模态统一入口

   Lemonade 把 chat、vision、image、speech、embedding 等统一到一个产品入口。对本项目来说，dashboard 不应只围绕 token benchmark 设计，而要升级为“模型类型 + 输入模态 + 测试目的”的组合。

### 本项目不直接照搬的部分

首期不直接把 Lemonade 作为唯一运行层。

原因：

- 当前目标是验证 RyzenAI SDK 本身和 AMD 官方模型，直接调用 SDK sample runner 更容易定位 SDK 问题。
- Lemonade 可能封装掉部分底层细节，不利于判断是 SDK、runner、模型还是 Lemonade backend 的问题。
- VLM 新模型需要先确认 RyzenAI 1.8 官方脚本和模型仓库是否能跑通。

成熟路线是增加一个可选 Lemonade/backend 兼容层：

1. `direct_sdk_runner`：直接调用 RyzenAI SDK sample runner，作为 SDK 原生验证。
2. `ryzenai_server_runner`：启动 C++ `ryzenai-server` 后走 HTTP/OpenAI-compatible API，作为部署形态验证。
3. `lemonade_runner`：连接 Lemonade Server API，作为生态集成验证。

这样可以同时回答三个问题：

- RyzenAI SDK 原生是否正常？
- C++ server 部署形态是否正常？
- Lemonade/OpenAI-compatible 生态接入是否正常？

## 核心架构

### SDK Registry

新增 SDK 版本注册表，替代当前散落在 `real_171.py`、`model_catalog.py`、`dashboard_server.py` 里的硬编码版本。

每个 SDK 版本描述：

- SDK version，例如 `1.7.1`、`1.8.0`
- OGA version，例如 `0.11.2`、`0.14.0`
- 默认安装路径，例如 `C:\Program Files\RyzenAI\1.8.0`
- 项目内导入路径，例如 `components\ryzenai\1.8.0`
- Conda 环境名，例如 `ryzen-ai-1.8.0`
- runner 路径，例如 `LLM\example\model_chat.py`
- 模型 collection URL
- 兼容的模型类型和执行模式
- 已知 breaking changes
- backend/recipe 描述，例如 `direct_sdk`、`ryzenai_server`、`lemonade`

建议新增文件：

- `rai_bench/sdk_registry.py`
- `configs/sdk/ryzenai-1.7.1.json`
- `configs/sdk/ryzenai-1.8.0.json`

### 新版本兼容策略

未来 RyzenAI SDK 会持续发布新版本。平台不能每次都通过改业务代码来接入新版本，而应通过“配置 + 能力探测 + 契约测试”完成版本适配。

核心原则：

1. 版本信息配置化

   每个 SDK 版本都有独立配置文件。新增版本时，优先只增加：

   ```text
   configs\sdk\ryzenai-<version>.json
   ```

   配置文件声明安装路径、Conda 环境、runner、OGA version、collection、支持模型类型和 breaking changes。

2. 能力自动探测

   平台不只相信配置，还要实际探测 SDK 目录：

   - runner 文件是否存在
   - `LLM\example` 是否存在
   - `LLM\example\vlm` 是否存在
   - `deployment` 是否存在
   - Conda 环境是否存在
   - OGA Python package 是否可 import
   - runner 是否能打印 help

   探测结果会形成 capability snapshot。

3. Runner contract 稳定

   不同 SDK 的 sample runner 参数可能变化。平台内部不直接散落命令行参数，而是为每类 runner 定义 contract：

   - `build_command`
   - `parse_metrics`
   - `classify_error`
   - `supports_case`
   - `probe`

   新 SDK 参数变化时，只需要新增或调整该版本的 runner adapter。

4. 兼容性矩阵

   平台维护 SDK、模型、runner、设备、输入模态之间的兼容矩阵。任务提交前先查矩阵，避免运行明显不兼容的组合。

   兼容维度：

   - SDK version
   - OGA version
   - model repo/version
   - model type
   - execution mode
   - input modality
   - runner
   - host APU
   - OS

5. 契约测试

   每新增一个 SDK 版本，先跑 contract tests，而不是直接跑大模型：

   - SDK manifest 能加载
   - runner 路径能解析
   - runner help 能运行
   - catalog 能刷新或加载 seed
   - preflight 能给出 ready/missing/blocked
   - dummy case 能生成正确命令
   - 不安装 SDK 时 dashboard 不崩溃

6. Smoke first

   新版本接入后，先跑小模型或最短 case。只有 smoke 通过后，dashboard 才把该版本标记为 `testable`。

7. 结果强隔离

   所有结果必须带 SDK version、OGA version、runner adapter version 和 model revision。不同 SDK 版本的结果不能混写成同一个基线。

8. 向后兼容策略

   已经可运行的旧版本不因新增 SDK 版本被破坏。新版本 adapter 不能修改旧版本配置含义。共享逻辑必须由回归测试覆盖 1.7.1、1.8.0 和未来版本。

### SDK 配置示例

SDK 配置文件建议采用稳定 schema，例如：

```json
{
  "version": "1.8.0",
  "oga_version": "0.14.0",
  "install_candidates": [
    "components/ryzenai/1.8.0",
    "C:/Program Files/RyzenAI/1.8.0"
  ],
  "conda_env": "ryzen-ai-1.8.0",
  "runners": {
    "model_chat": {
      "path": "LLM/example/model_chat.py",
      "adapter": "model_chat_v18",
      "case_types": ["functional"],
      "modalities": ["text"]
    },
    "model_benchmark": {
      "path": "LLM/example/model_benchmark.exe",
      "adapter": "model_benchmark_v18",
      "case_types": ["performance"],
      "modalities": ["text"]
    },
    "vlm_run": {
      "path": "LLM/example/vlm/vlm_run.py",
      "adapter": "vlm_run_v18",
      "case_types": ["functional"],
      "modalities": ["text", "image"]
    },
    "vlm_benchmark": {
      "path": "LLM/example/vlm/vlm_benchmark.py",
      "adapter": "vlm_benchmark_v18",
      "case_types": ["performance"],
      "modalities": ["text", "image"]
    }
  },
  "collections": {
    "hybrid": "https://huggingface.co/api/collections/amd/ryzen-ai-180-hybrid",
    "npu_16k": "https://huggingface.co/api/collections/amd/ryzen-ai-180-npu-16k",
    "npu_4k": "https://huggingface.co/api/collections/amd/ryzen-ai-180-npu-4k"
  },
  "breaking_changes": [
    "Models from earlier releases are not compatible with 1.8.0",
    "OGA runtime updated to 0.14.0"
  ]
}
```

### Capability Snapshot

每次检测 SDK 后生成 snapshot，并保存到 SQLite 或 JSON artifact：

```json
{
  "sdk_version": "1.8.0",
  "status": "ready",
  "install_path": "C:/Program Files/RyzenAI/1.8.0",
  "oga_version": "0.14.0",
  "runners": {
    "model_chat": "ready",
    "model_benchmark": "ready",
    "vlm_run": "ready",
    "vlm_benchmark": "missing"
  },
  "modalities": ["text", "image"],
  "blockers": []
}
```

dashboard 根据 snapshot 决定按钮是否可点击，而不是硬编码版本判断。

### 新 SDK 版本接入流程

新增 RyzenAI SDK 版本时，标准流程如下：

1. 添加 SDK 配置。
2. 运行 SDK detect。
3. 生成 capability snapshot。
4. 刷新或 seed catalog。
5. 跑 contract tests。
6. 跑 smoke tests。
7. 标记版本为 `testable`。
8. 开放 dashboard 批量测试。

如果某个 runner 缺失，例如 `vlm_benchmark.py` 不存在，该版本仍可部分可用：

- 功能验证可用。
- 性能测试 blocked。
- dashboard 清晰显示 blocked 原因。

### SDK Manager

新增 SDK 生命周期管理模块。

职责：

- 检测 SDK 是否安装。
- 检测 SDK 是否可用。
- 检测 runner 文件是否存在。
- 检测 Conda 环境是否存在。
- 检测 OGA/runtime 版本是否匹配。
- 支持本地安装包发现。
- 支持 dashboard 一键启动安装包。
- 支持将已安装 SDK 导入或映射到项目目录。
- 支持后端 runtime 安装状态检测，例如未来的 `ryzenai-server` 或 Lemonade。
- 支持后端进程启动、端口检测、停止和日志采集。

建议新增文件：

- `rai_bench/sdk_manager.py`

检测顺序：

1. 用户显式指定路径。
2. 环境变量 `RYZEN_AI_INSTALLATION_PATH`。
3. 项目目录 `components\ryzenai\<version>`。
4. 系统目录 `C:\Program Files\RyzenAI\<version>`。

未安装时行为：

- 标记 SDK 状态为 `missing`。
- dashboard 展示缺失原因。
- 如果存在本地 MSI/EXE 安装包，展示“一键安装”按钮。
- 如果不存在安装包，展示“打开 AMD 下载页面”和“重新检测”按钮。

安装包目录约定：

```text
installers\ryzenai\1.8.0\
```

安装后不假设一定成功，而是重新执行完整检测。

### SDK 导入到项目目录

用户希望“各个版本安装后实际依赖的 SDK 都抽象到当前文件夹”。建议做成“组件引用层”，而不是默认复制整个 SDK。

当前支持三种方式：

- `partial_copy`：默认方式，复制必要 runtime、example runner、deployment 文件到项目内。
- `junction`：临时链接完整 SDK，适合调试。
- `full_copy`：复制完整 SDK，通常不推荐。

当前推荐 `partial_copy`。

原因：

- SDK 体积可能较大，不应默认 full copy。
- 测试链路主要依赖 `LLM/`、`quicktest/` 和 `deployment/`，可以通过 partial copy 固化项目内路径。
- 系统 installer 更新后，可以重新执行导入脚本刷新项目内 SDK 子集。

项目内保存 manifest：

```text
components\ryzenai\1.8.0\component-manifest.json
```

manifest 内容包括：

- 原始安装路径
- 检测时间
- SDK version
- OGA version
- runner 列表
- deployment 路径
- 是否为 link/copy 模式

## Model Catalog

现有 catalog 只适合 1.7.1 OGA 文本模型。需要扩展为版本化、类型化 catalog。

目录结构：

```text
models\ryzenai\1.7.1\catalog.json
models\ryzenai\1.8.0\catalog.json
models\ryzenai\1.8.0\catalog.md
```

每个模型 entry 增加：

- `repo_id`
- `sdk_version`
- `model_type`: `llm`、`vlm`、`tts`、`embedding`
- `input_modalities`: `text`、`image`、`video`
- `execution_mode`: `hybrid`、`npu_token_fusion`、`npu_full_fusion`
- `context_limit`
- `compatible_sdk_versions`
- `supported_runners`
- `functional_cases`
- `performance_cases`
- `local_dir`
- `downloaded`
- `testable`
- `blockers`

首期对 1.8.0 可以采用混合 catalog 策略：

1. 从 AMD/Hugging Face collection 自动刷新 LLM/NPU 模型。
2. 对 release notes 新增模型做 seed entry。
3. 用户也可以手动输入 repo id 或 URL。

## Runner 抽象

现有 runner：

- `model_chat`
- `model_benchmark`

新增 runner：

- `vlm_run`
- `vlm_benchmark`
- `ryzenai_server`
- `lemonade_api`

runner 不再只接收 token 参数，而是接收通用 test case：

- prompt 文本
- prompt 文件
- image 文件
- video 文件
- prompt token 数
- output token 数
- image size
- runner timeout
- expected output policy
- endpoint URL
- backend recipe

### 文本 LLM 推理选择

功能验证：

- 使用 Python `model_chat.py`
- 原因是它支持 chat template，更适合判断 instruct/chat 模型是否能正常输出

性能测试：

- 使用 C++ `model_benchmark.exe`
- 原因是它更适合采集 TTFT、TPS、latency 等性能指标

### VLM 推理选择

功能验证：

- 使用 `LLM\example\vlm\vlm_run.py`
- 输入固定图片和固定问题
- 通过退出码、非空输出、错误分类判断功能是否正常

性能测试：

- 优先使用 `vlm_benchmark.py`
- 如果 SDK 中没有该脚本，则退化为对 `vlm_run.py` 的端到端耗时和进程内存采集

### C++ OGA 路线

C++ 是部署更常见的方式，但首期不建议自行编写完整 VLM C++ runner。

原因：

- 官方文档当前对 VLM 明确指向 `LLM\example\vlm` Python 脚本。
- 文本 LLM 已有 `model_benchmark.exe` 可覆盖性能。
- 自研 C++ VLM app 会引入 CMake、headers、libs、DLL 打包和 chat/image preprocess 问题。

成熟路线是：

1. 首期使用官方 sample runner。
2. 后续新增 `cpp_oga_sample` runner，用于产品化部署验证。
3. 再增加 `ryzenai_server` runner，通过 OpenAI-compatible HTTP API 验证 C++ server 部署形态。
4. C++ runner 的 build/test 作为独立阶段纳入 CI。

### Lemonade/OpenAI API 路线

未来可以新增 `lemonade_api` runner。该 runner 不直接关心 SDK 安装目录，而是连接本机 Lemonade Server，例如：

```text
http://localhost:13305/api/v1
```

测试目的：

- 验证 Lemonade 能否加载 RyzenAI 后端模型。
- 验证 OpenAI-compatible API 是否可用于上层应用。
- 对比同一模型在 `direct_sdk_runner` 和 `lemonade_api` 下的功能与性能差异。

该路线属于生态集成测试，不替代 SDK 原生测试。

### Backend Manager

借鉴 Lemonade 的 backend 管理思想，平台内部新增 backend manager 概念。

backend 类型：

- `direct_sdk`: 直接调用 RyzenAI SDK 安装目录下的 runner。
- `ryzenai_server`: 启动 C++ RyzenAI server 后通过 HTTP 测试。
- `lemonade`: 连接 Lemonade Server API。

backend 状态：

- `missing`
- `installed`
- `ready`
- `running`
- `failed`

backend 能力：

- detect
- install
- start
- stop
- healthcheck
- run case
- collect logs

## 测试用例模型

建议将现有 `BenchmarkCase` 升级为通用 `TestCase`。

字段：

- `name`
- `case_type`: `functional` 或 `performance`
- `runner`
- `prompt_file`
- `prompt_text`
- `prompt_tokens`
- `output_tokens`
- `image_file`
- `video_file`
- `input_modalities`
- `repeats`
- `warmups`
- `timeout_seconds`
- `success_policy`

首期内置用例：

- `llm-functional-short-chat`
- `llm-performance-128-32`
- `llm-performance-1024-128`
- `vlm-functional-image-caption`
- `vlm-functional-image-question`
- `vlm-performance-image-question`

测试资产目录：

```text
assets\vlm\images\
assets\vlm\videos\
assets\prompts\
```

VLM 功能验证应使用固定小图片，保证下载和运行成本可控。

## Dashboard 设计

dashboard 增加以下页面区域：

### SDK 管理

展示：

- 已检测 SDK 版本
- 当前选中版本
- 安装状态
- runner 状态
- Conda 状态
- driver 状态
- 安装包状态

操作：

- 重新检测
- 打开 AMD 下载页面
- 选择本地安装包
- 一键启动安装
- 导入/链接 SDK 到项目目录

### 模型库

新增筛选：

- SDK 版本
- 模型类型：LLM/VLM
- 输入类型：text/image/video
- 执行模式：hybrid/NPU 16K/NPU 4K
- 是否已下载
- 是否可测试

### 测试任务

支持：

- 单模型测试
- 多模型批量测试
- 功能验证
- 性能测试
- 功能 + 性能组合测试

### 结果展示

结果分两类：

- 功能结果：pass/fail、错误类型、输出摘要、日志路径
- 性能结果：TTFT、prefill TPS、decode TPS、E2E latency、内存、模型大小

## API 设计

新增或扩展 dashboard API：

- `GET /api/sdks`
- `GET /api/sdks/<version>`
- `POST /api/sdks/<version>/detect`
- `GET /api/sdks/<version>/installers`
- `POST /api/sdks/<version>/install`
- `POST /api/sdks/<version>/import`
- `GET /api/models?version=1.8.0&type=vlm`
- `POST /api/models/refresh`
- `POST /api/runs`
- `POST /api/runs/batch`
- `GET /api/runs`
- `GET /api/results`

## 数据持久化

SQLite 中新增或扩展表：

- `sdk_installations`
- `model_catalog`
- `test_runs`
- `test_attempts`
- `result_metrics`
- `artifacts`

结果记录要保留：

- SDK version
- OGA version
- model repo id
- local model path
- runner
- case type
- input modalities
- prompt/image/video
- status
- metrics
- stdout/stderr log path

## Preflight

preflight 从单一 OGA NPU 检测升级为分层检测：

1. Host 检测：OS、APU、driver、power mode。
2. SDK 检测：安装路径、runner、OGA version。
3. Model 检测：模型目录、`genai_config.json`、外部权重文件。
4. Case 检测：runner 是否支持该模型和输入模态。
5. Token/Context 检测：Full Fusion 4K、Token Fusion 16K、模型 context limit。

对于未安装 SDK：

- dashboard 不允许启动真实测试。
- 允许刷新 catalog。
- 允许下载模型。
- 允许生成待运行任务草稿。

## 实现阶段

### 阶段 1：SDK 版本管理

目标：

- 支持检测 1.7.1 和 1.8.0。
- 支持 SDK registry。
- 支持 dashboard 展示 SDK 状态。
- 支持未安装时提示。

产出：

- `sdk_registry.py`
- `sdk_manager.py`
- dashboard SDK API
- 单元测试

### 阶段 2：本地安装包一键启动

目标：

- 检测 `installers\ryzenai\<version>`。
- dashboard 一键启动安装包。
- 安装后重新检测。

产出：

- installer discovery
- install job
- admin 权限提示
- 安装日志记录

### 阶段 3：1.8.0 catalog 和 VLM 模型

目标：

- 支持 1.8.0 catalog。
- 覆盖当前 1.8.0 catalog 中的 LLM/VLM 模型。
- dashboard 可筛选 VLM。

产出：

- `models\ryzenai\1.8.0\catalog.json`
- `catalog.md`
- catalog refresh 命令

### 阶段 4：VLM 功能验证

目标：

- 新增 `vlm_run` runner。
- 支持图片 + 文本输入。
- 保存输出和日志。

产出：

- runner command builder
- output parser
- failure classifier
- VLM assets
- batch config

### 阶段 5：VLM 性能测试

目标：

- 优先接入 `vlm_benchmark.py`。
- 如果不存在，采集 `vlm_run.py` 的 E2E latency 和内存。

产出：

- VLM performance parser
- metrics schema 扩展
- dashboard 展示

### 阶段 6：产品化 dashboard

目标：

- SDK 管理页。
- 模型库页。
- 测试任务页。
- 结果页。

产出：

- 前端 UI 改造
- API 扩展
- 持久化历史

### 阶段 7：Backend Manager 和 Lemonade 兼容层

目标：

- 将 direct SDK runner、C++ server runner、Lemonade API runner 统一到 backend manager。
- 支持 backend 安装检测、进程启动、健康检查、日志采集。
- 支持通过 OpenAI-compatible API 运行功能测试。
- 支持同一模型在不同 backend 下做结果对比。

产出：

- `backend_manager.py`
- `ryzenai_server_runner`
- `lemonade_api_runner`
- backend healthcheck API
- dashboard backend 状态展示

该阶段不阻塞首期 SDK 1.8 VLM 验证。

### 阶段 8：持续新增 SDK 版本

目标：

- 新增 SDK 版本时尽量不改核心代码。
- 通过配置文件声明 SDK、runner、collection、breaking changes 和测试能力。
- 每个版本有独立 catalog、测试结果和兼容性规则。

新增版本流程：

1. 添加 `configs/sdk/ryzenai-<version>.json`。
2. 添加或刷新 `models/ryzenai/<version>/catalog.json`。
3. 声明该版本 runner 能力。
4. 声明模型类型和输入模态。
5. 运行 preflight。
6. 运行 smoke suite。
7. dashboard 自动出现该版本。

长期目标是支持 `1.7.1`、`1.8.0`、后续 `1.8.x`、`1.9.x` 等版本并存。

## 测试策略

每个阶段都按 TDD 增量实现。

关键回归测试：

- SDK 1.8 未安装时 dashboard 不崩溃。
- 本地 installer 存在时能被发现。
- runner 缺失时任务被 blocked。
- 1.8 VLM catalog 可加载。
- VLM 功能 case 能构建正确命令。
- 图片输入缺失时报清晰错误。
- 模型下载不完整时触发重下载。
- 不同 SDK 版本结果不会互相覆盖。
- dashboard 重启后历史结果仍可见。
- 新增 SDK 版本只添加配置即可被 dashboard 发现。
- Lemonade API runner 不可用时，不影响 direct SDK runner。
- 同一模型在不同 backend 下的结果能被区分保存。

## 风险和处理

### RyzenAI 安装包下载不可自动化

处理：

- 支持本地安装包一键启动。
- 支持打开官方页面。
- 不承诺绕过人工下载流程。

### VLM benchmark 脚本名称或参数变化

处理：

- runner 参数从 SDK registry 配置。
- 缺失 benchmark 脚本时自动降级为 `vlm_run.py` E2E 采集。

### 1.8 模型仓库命名和 collection 变化

处理：

- 支持 catalog refresh。
- 支持手工 seed entry。
- 支持用户输入 repo id/URL。

### SDK 复制到项目目录可能不完整

处理：

- 当前推荐采用 partial copy/import manifest：从完整 SDK 中抽取 `LLM/`、`quicktest/`、`deployment/` 等测试必要子集到 `components/ryzenai/<version>/sdk/`。
- junction/full copy 作为调试或特殊离线场景使用。

## 首期成功标准

在未安装 RyzenAI 1.8.0 的机器上：

- dashboard 显示 1.8.0 missing。
- dashboard 能发现本地安装包或打开下载页面。
- 安装完成后可重新检测。

在安装 RyzenAI 1.8.0 的机器上：

- dashboard 显示 1.8.0 ready。
- 可看到当前 1.8.0 catalog 中的 LLM/VLM 模型。
- 可下载模型。
- 可运行图片 + 文本功能验证。
- 可采集基础性能数据。
- 结果写入 SQLite，并在 dashboard 中展示。

