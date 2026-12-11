# 故障排查

## SDK 显示 missing

含义：没有找到 SDK 安装目录。

处理：

1. 确认完整 RyzenAI SDK 是否已下载或安装。
2. 使用导入脚本抽取测试需要的 SDK 子集：

```powershell
.\scripts\import_sdk.ps1 -Version <version> -SdkDir "C:\Program Files\RyzenAI\<version>"
```

3. 确认 `components/ryzenai/<version>/component_manifest.json` 存在。
4. 确认 `components/ryzenai/<version>/sdk/LLM/example` 存在。
5. 重启 dashboard 并点击“刷新环境检测”。

## SDK 显示 blocked

含义：找到 SDK 目录，但必要 runner 缺失。

常见原因：

- SDK 根目录识别错了。
- 项目内组件没有完整导入。
- `model_chat.py` 或其他 runner 不存在。

处理：

1. 查看 dashboard 中缺失的 runner。
2. 检查 `components/ryzenai/<version>/sdk/LLM/example` 是否存在。
3. 检查 `component_manifest.json` 的 `sdk_dir`。
4. 如果 `deployment/` 缺失，重新运行 `import_sdk.ps1` 默认导入；不要使用轻量不含 deployment 的导入方式跑性能测试。

## 模型下载后仍不可用

常见原因：

- Hugging Face 下载不完整。
- 外部 `.bin` 或 `.data` 文件缺失。
- 使用了不兼容 SDK 版本的模型 repo。

处理：

1. 删除对应模型目录。
2. 重新从 dashboard 或 batch 触发下载。
3. 确认模型 repo 名称包含对应 SDK 版本。

## 1.8.0 VLM 不能运行

当前机器必须安装 RyzenAI SDK 1.8.0，并且存在：

```text
LLM/example/vlm/vlm_run.py
```

如果 `vlm_benchmark.py` 缺失，功能验证仍可运行，但性能 benchmark 会被阻断或降级。

## LLM 性能测试用了 prompt file

性能测试应显示类似：

```text
model_benchmark_wrapper.py --sdk-path ... -i ... -l 1024 -g 128 -r 1 -w 1
```

如果日志出现 `--prompt_file amd_genai_prompt.txt`，说明服务没有加载最新代码，或某个 suite 显式传入了 `prompt_file`。处理：

1. 停止 dashboard 服务。
2. 重启 `scripts/run_dashboard.ps1`。
3. 浏览器强刷。
4. 再次确认命令只包含 `-l/-g/-r/-w`。

## Memory(GB) 看起来不对

性能测试的 `Memory(GB)` 优先来自 C++ benchmark 输出：

```text
Peak working set size (bytes): ...
```

如果 runner 没输出 peak memory，才使用进程采样兜底。对于 wrapper 模式，应以 runner 输出为准。

## 批量测试结果波动大

批量性能测试应串行执行。如果多个任务同时 `running`，说明服务没有加载最新代码。重启 dashboard 后再试。

## PHX/HPT 设备被阻断

OGA NPU 流当前要求 STX/KRK 类设备。PHX/HPT 可能不支持 OGA NPU LLM/VLM 测试。

