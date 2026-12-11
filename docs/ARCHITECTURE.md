# 架构说明

## 分层

项目按职责分为：

- SDK registry：描述不同 RyzenAI SDK 版本的配置和能力。
- SDK manager：检测 SDK 安装路径、runner 状态和本地安装包。
- Model catalog：按 SDK 版本维护可测试模型。
- Runner：构建实际命令并解析输出指标。
- Execution：执行 runner、采集日志、采集进程指标。
- Storage/reporting：保存 JSONL、SQLite、CSV 和 dashboard 数据。
- Dashboard：本地 HTTP API 和静态前端。
- CLI：提供环境检测、模型 catalog、兼容矩阵和 repo 解析入口。

## SDK 版本抽象

SDK 版本由 `configs/sdk/ryzenai-<version>.json` 描述。新增 SDK 版本时，应优先通过配置接入，而不是在代码中写死版本。

关键字段：

- `version`
- `oga_version`
- `install_candidates`
- `conda_env`
- `runners`
- `collections`
- `breaking_changes`

## SDK 检测

`rai_bench.sdk_manager.detect_sdk()` 负责生成 SDK snapshot。dashboard 根据 snapshot 判断 SDK 是否可用。

状态：

- `ready`
- `missing`
- `blocked`

## Runner 抽象

当前 runner：

- `model_chat`
- `model_benchmark`
- `vlm_run`
- `vlm_benchmark`

预留 runner：

- `ryzenai_server`
- `lemonade_api`

后续 Lemonade 或 C++ server 集成应作为新 runner/backend，不应替代 direct SDK runner。

## 可复现原则

可复现依赖四类 manifest：

- SDK config：`configs/sdk`
- SDK component manifest：`components/ryzenai/<version>/component_manifest.json`
- Model catalog：`models/ryzenai/<version>/catalog.json`
- Result record：SQLite/JSONL 中记录 SDK version、runner、model repo 和 metrics

SDK 组件默认从完整 SDK 中抽取测试必要子集到 `components/ryzenai/<version>/sdk/`，例如 `LLM/`、`quicktest/` 和 `deployment/`。这让 dashboard 和 CLI 优先使用项目内稳定路径，而不直接依赖系统安装目录。

运行时输出包括：

- SQLite 历史结果：`outputs/real/results/db/rai_bench.sqlite`
- 原始 JSONL：`outputs/real/results/raw/`
- stdout/stderr artifact：`outputs/real/artifacts/logs/`
- dashboard 事件日志：`outputs/real/events/dashboard.jsonl`
- 人类可读全流程日志：`outputs/real/logs/dashboard-flow.log`
- 单任务调用链日志：`outputs/real/logs/jobs/<job_id>.flow.log`

打包时默认不包含 SDK 安装包、大模型权重和运行输出。需要复现实测时，在目标机器上导入 SDK 子集、下载模型并运行测试。

