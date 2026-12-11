# 更新日志

## [2.3.0] - 2026-03-11

### 新增
- ✨ **第三方 API 端点支持** - 支持 MiniMax、智谱、月之暗面、DeepSeek、通义千问、硅基流动等国内主流大模型
- ✨ **后端代理模式** - 通过 Netlify Function 代理 API 调用，API Key 不再暴露在浏览器 Network 中
- ✨ **OpenAI 官方 API 支持** - 支持直接调用 OpenAI 官方 API（GPT-4o, GPT-3.5-turbo 等）

### 支持的 API 端点

| 类别 | 端点 | 支持模型 |
|------|------|----------|
| AMD API | Azure OpenAI | GPT-5, GPT-4o, O3, Gemini 2.5 |
| AMD API | Anthropic Claude | Claude Sonnet 4, Haiku 4.5 |
| AMD API | On-Prem | Llama 4, DeepSeek-R1, GPT-oss |
| 第三方 | OpenAI 官方 | GPT-4o, GPT-4-turbo, GPT-3.5-turbo |
| 第三方 | MiniMax | abab6.5s, abab6.5g, abab5.5s |
| 第三方 | 智谱 GLM | GLM-4-plus, GLM-4, GLM-4-flash |
| 第三方 | 月之暗面 | Moonshot-v1-8k/32k/128k |
| 第三方 | DeepSeek | DeepSeek-chat, DeepSeek-coder |
| 第三方 | 通义千问 | Qwen-max, Qwen-plus, Qwen-turbo |
| 第三方 | 硅基流动 | DeepSeek-V3, Qwen2.5-72B, Llama-3.1-70B |
| 本地服务 | Lemonade | Qwen2.5, Llama-3.2, Phi-3.5 |
| 本地服务 | Ollama | 各种 Ollama 模型 |
| 本地服务 | llama.cpp | GGUF 格式模型 |

### 安全性改进
- 🔒 **后端代理架构** - API Key 通过 HTTPS 请求 body 传输到 Netlify Function，由后端代理调用真实 API
- 🔒 **Key 不暴露** - 即使查看浏览器 Network 标签，也只能看到到 Netlify Function 的请求
- 🔒 **适合多用户场景** - 每个用户使用自己的 API Key，安全性更高

### 改进
- 🔧 **端点选择器 UI** - 按类别分组显示端点（AMD 云服务、第三方 API、本地服务）
- 🔧 **智能模型列表** - 根据选择的端点自动切换对应的模型列表
- 🔧 **请求格式适配** - 自动处理不同 API 的请求格式（OpenAI、Anthropic、MiniMax）
- 🔧 **响应格式统一** - 自动转换不同 API 的响应格式为统一格式

### 技术细节
- 更新 `netlify/functions/chat.js` - 添加多端点代理和请求格式转换
- 更新 `app.js` - 添加第三方端点配置、模型列表、后端代理调用逻辑
- 更新 `index.html` - 添加第三方 API 端点选项

---

## [2.2.0] - 2026-03-11

### 新增
- ✨ **多 API 端点支持** - 支持 Azure OpenAI、Anthropic Claude、On-Prem 三种端点
- ✨ **模型选择器** - 按端点分类的模型列表，支持 GPT-5、Claude Opus、DeepSeek 等多种模型
- ✨ **自定义模型输入** - 支持手动输入模型名称

### 改进
- 🔧 **AI 查询精度优化** - 修复版本号和 Prompt 正则匹配 bug（避免从模型名中误提取）
- 🔧 **降低 LLM 随机性** - temperature 从 0.7 降至 0.3，减少数据编造风险
- 🔧 **增加输出长度** - max_tokens 从 500 增至 2000，避免回答被截断
- 🔧 **数据格式改进** - AI 查询时同时提供表格和 JSON 两种格式，便于 LLM 准确引用

### 修复
- 🐛 修复 "Qwen2.5-7B 版本1.7" 查询时版本被错误识别为 "2.5" 的问题
- 🐛 修复 Prompt 值被从模型名中误提取的问题（如 "7B" 被识别为 Prompt=7）

### 文档
- 📝 更新 README.md - 添加 AI 智能助手使用说明
- 📝 更新 ARCHITECTURE.md - 添加 AI 查询模块架构图
- 📝 添加 AMD LLM API 认证方式说明

---

## [2.1.0] - 2026-03-10

### 新增
- ✨ **本地 API 测试支持** - 添加 API 配置面板，支持本地直接调用 AMD LLM API
- ✨ **双模式 API 调用** - 自动检测运行环境，本地模式直接调用 API，部署模式使用 Netlify Functions
- ✨ **API Key 管理** - 支持在浏览器中保存/清除 API Key（使用 localStorage）
- ✨ **运行状态指示器** - 显示当前运行模式和 API 配置状态

### 改进
- 🔧 **推理模型响应兼容** - 支持 AMD API 返回的 `reasoning` 字段（推理模型特有）
- 🔧 **错误提示优化** - 根据不同错误类型显示针对性的解决建议

### 技术细节
- 新增 `API_CONFIG` 全局配置对象
- 新增 `initApiConfig()`, `detectRunMode()`, `callAmdApiDirect()` 等函数
- 新增 API 配置面板 UI 和相关 CSS 样式

### 文档
- 📝 更新 `DEVELOPMENT.md` - 添加本地测试 AI 聊天功能的详细说明

---

## [2.0.0] - 2026-03-10

### 重大更新
- 🔀 **双模式支持** - 新增 Hybrid (NPU+GPU) 模式，与 NPU Only 模式并行展示
- 📊 **数据量翻倍** - 从 1543 条增加到 4760 条数据记录

### 新增
- ✨ 模式筛选器 - 复选框切换 NPU / Hybrid 模式显示
- ✨ 模式标签 - 图表和表格中显示 [N] / [H] 模式标识
- ✨ 颜色区分 - NPU 使用蓝色系，Hybrid 使用绿色系
- ✨ v3 转换脚本 - 同时处理 NPU 和 Hybrid 两个 Excel 文件
- ✨ 69 个基础模型支持

### 改进
- 🔧 数据结构升级 - 使用统一的 `allData` 数组，添加 `mode` 字段
- 🔧 筛选逻辑优化 - 支持跨模式筛选和对比
- 🔧 文档更新 - 更新 README、PROJECT_OVERVIEW 等文档

### 数据统计
| 模式 | 记录数 |
|------|--------|
| NPU | 1543 |
| Hybrid | 3217 |
| **总计** | **4760** |

---

## [1.2.0] - 2026-03-05

### 新增
- ✨ 添加平台选择器 - 支持选择单一平台（Strix Point/Strix Halo/Krackan）进行数据对比
- ✨ 添加Prompt/Output配置选择器 - 支持选择特定的Prompt和Output长度进行对比
- ✨ 图表配置面板 - 统一的配置界面，清晰显示当前选择的配置
- ✨ 数据溯源提示 - 引导用户如何在详细表格中验证图表数据

### 改进
- 🔧 图表数据不再跨平台平均，显示单一平台的实际测试数据
- 🔧 图表数据与详细表格数据完全一致，支持精准溯源
- 🔧 优化图表配置UI样式，更清晰易用

### 修复
- 🐛 修复图表数据与详细表格数据不一致的问题

## [1.1.0] - 2026-03-05

### 新增
- ✨ 添加Excel自动转换脚本 `convert_excel_to_js.py`
- ✨ 支持从OGA_Test-NPU.xlsx自动导入数据
- ✨ 新增808条NPU性能测试数据

### 改进
- 🔧 数据格式优化，支持更多模型和配置
- 🔧 新增RyzenAI 1.7版本数据

## [1.0.0] - 2026-03-05

### 初始版本
- 🎉 NPU性能测试数据可视化仪表盘
- 📊 Token生成速度对比图表
- ⏱️ 首Token时间(TTFT)对比图表
- 🔄 端到端时间(E2E)对比图表
- 💾 内存占用对比图表
- 📈 MMLU准确率对比图表
- 📋 详细数据表格，支持搜索和CSV导出
- 🔍 模型筛选功能
- 🆚 模型详细对比功能

---

## 版本说明

- **Major (主版本)**: 重大功能变更或架构调整
- **Minor (次版本)**: 新功能添加
- **Patch (补丁)**: Bug修复和小改进

## 数据更新记录

| 日期 | 数据量 | 模型数 | 平台 | 版本 | 模式 |
|------|--------|--------|------|------|------|
| 2026-03-10 | 4760条 | 69个 | Strix Point, Strix Halo, Krackan | RyzenAI 1.5, 1.6, 1.7 | NPU + Hybrid |
| 2026-03-05 | 808条 | 25个 | Strix Point, Strix Halo, Krackan | RyzenAI 1.6, 1.7 | NPU |
