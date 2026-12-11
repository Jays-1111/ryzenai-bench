# AMD Ryzen AI LLM 性能测试数据可视化仪表盘

🚀 一个专为AMD Ryzen AI平台设计的LLM（大语言模型）NPU + Hybrid 双模式性能测试数据可视化工具。

## ✨ 功能特点

- **🔀 双模式支持** - NPU Only 和 Hybrid (NPU+GPU) 两种运行模式
- **📊 多维度性能对比** - Token生成速度、首Token时间(TTFT)、端到端时间(E2E)、内存占用
- **🎯 精准数据溯源** - 图表数据可直接在详细表格中找到对应记录
- **🔧 灵活配置选择** - 支持选择平台、Prompt长度、Output长度进行对比
- **📱 多平台支持** - Strix Point、Strix Halo、Krackan三大平台
- **📈 多版本对比** - 支持RyzenAI 1.6和1.7版本数据
- **🔍 强大筛选功能** - 按模型、平台、版本筛选数据
- **📋 数据导出** - 支持CSV格式导出
- **🤖 AI 智能助手** - 自然语言查询性能数据（集成 AMD LLM API）

## 🖥️ 快速开始

### 方式一：直接打开（本地模式）
双击 `index.html` 或在浏览器中打开：
```
file:///path/to/llm_performance_dashboard/index.html
```

### 方式二：本地服务器
```bash
# Python 3
python -m http.server 8000

# 然后访问 http://localhost:8000
```

### 方式三：部署到 Netlify（支持 AI 功能）
```bash
# 在 Netlify 部署后设置环境变量 AMD_API_KEY
```

## 📂 项目结构

```
llm_performance_dashboard/
├── index.html              # 主页面
├── login.html              # 登录页面
├── styles.css              # 样式文件
├── app.js                  # 应用逻辑（含 AI 聊天功能）
├── data.js                 # 性能测试数据
├── netlify.toml            # Netlify 部署配置
├── convert_excel_to_js.py  # Excel数据转换脚本
├── convert_standard_data_to_js.py # 标准CSV/JSON转换脚本
├── README.md               # 项目说明
├── CHANGELOG.md            # 更新日志
├── netlify/                # Netlify Functions
│   └── functions/
│       └── chat.js         # AI 聊天 API 代理
└── docs/                   # 详细文档
    ├── ARCHITECTURE.md     # 架构说明
    ├── DEVELOPMENT.md      # 开发指南
    ├── DATA_FORMAT.md      # 数据格式说明
    └── AMD_LLM_API_GUIDE.md # AMD LLM API 使用指南
```

## 🎯 使用指南

### 图表配置
1. **选择平台** - 在图表配置面板选择目标平台（Strix Point/Strix Halo/Krackan）
2. **选择Prompt长度** - 选择测试的Prompt token数量（128/256/512/1024/2048）
3. **选择Output长度** - 选择测试的Output token数量（128/256/512/1024/2048）
4. **查看图表** - 图表自动更新，显示该配置下各模型的性能数据

### 数据验证
图表中的每个数据点都可以在详细表格中找到对应记录：
- 在表格搜索框中输入模型名称
- 筛选相同的平台、Prompt、Output值
- 核对数值是否一致

### 数据筛选
- 在筛选面板选择特定的模型、平台或版本
- 点击"应用筛选"按钮更新数据
- 点击"重置"恢复显示全部数据

### 模型对比
- 在模型对比区域选择两个模型
- 点击"对比"按钮查看详细对比结果

### 🤖 AI 智能助手

使用自然语言查询性能数据：

**示例问题：**
- "Qwen2.5-7B 在三个平台的性能表现如何？"
- "比较 Llama-3.1-8B 和 Phi-4-mini 的 Token 生成速度"
- "哪个模型在 Strix Halo 上内存占用最小？"

**使用方式：**
1. 展开 "API 配置" 面板
2. 选择 API 端点（AMD API 或第三方 API）
3. 输入对应的 API Key
4. 选择模型
5. 开始对话

**支持的 API 端点：**

| 类别 | 端点 | 支持模型 |
|------|------|----------|
| **AMD API** | Azure OpenAI | GPT-5, GPT-4o, O3, Gemini 2.5 |
| **AMD API** | Anthropic Claude | Claude Sonnet 4, Haiku 4.5 |
| **AMD API** | On-Prem | Llama 4, DeepSeek-R1, GPT-oss |
| **第三方** | OpenAI 官方 | GPT-4o, GPT-4-turbo, GPT-3.5-turbo |
| **第三方** | MiniMax | abab6.5s, abab6.5g |
| **第三方** | 智谱 GLM | GLM-4-plus, GLM-4, GLM-4-flash |
| **第三方** | 月之暗面 | Moonshot-v1-8k/32k/128k |
| **第三方** | DeepSeek | DeepSeek-chat, DeepSeek-coder |
| **第三方** | 通义千问 | Qwen-max, Qwen-plus, Qwen-turbo |
| **第三方** | 硅基流动 | DeepSeek-V3, Qwen2.5-72B, Llama-3.1-70B |
| **本地服务** | Lemonade | Qwen2.5, Llama-3.2, Phi-3.5 |
| **本地服务** | Ollama | 各种 Ollama 模型 |
| **本地服务** | llama.cpp | GGUF 格式模型 |

> 💡 **提示**：使用第三方 API 时，需要输入对应平台的 API Key。API Key 通过后端代理传输，不会暴露在浏览器中。

> ⚠️ **注意**：AI 回答基于 LLM 对数据的理解，可能存在误差。需要精确数据时，请使用表格筛选或模型对比功能。

## 📊 支持的模型

当前支持25个LLM模型，包括：
- Qwen系列（Qwen2-1.5B, Qwen2.5-3B, Qwen2.5-7B等）
- Llama系列（Llama-2-7b, Llama-3.1-8B, Meta-Llama-3-8B等）
- DeepSeek系列（DeepSeek-R1-Distill-Llama-8B, DeepSeek-R1-Distill-Qwen等）
- Phi系列（Phi-3-mini, Phi-3.5-mini, Phi-4-mini等）
- Mistral系列（Mistral-7B-Instruct, Mistral-7B-v0.3等）
- 其他（Gemma-3-4b, chatglm3-6b等）

## 🔄 更新数据

从Excel文件导入新数据（支持NPU + Hybrid）：
```bash
python convert_excel_to_js_v3.py
```

脚本会读取 `OGA_Test-NPU.xlsx` 和 `OGA_Test-Hybrid.xlsx` 并生成合并的 `data.js`。

从 RyzenAI 自动化测试平台导出的标准 CSV/JSON 导入：

```bash
python convert_standard_data_to_js.py --input ..\outputs\real\exports\performance_standard_v1_summary.csv --output data.js
```

也可以合并多个标准文件：

```bash
python convert_standard_data_to_js.py --input manual.csv ..\outputs\real\exports\performance_standard_v1_summary.csv --output data.js
```

标准字段定义见 `docs/PERFORMANCE_DATA_SCHEMA.md`。默认只保留 `status=pass` 的记录；调试失败结果时可加 `--include-failed`。

## 📈 性能指标说明

| 指标 | 说明 | 单位 |
|------|------|------|
| Token/s | Token生成速度 | tokens/second |
| TTFT | Time To First Token，首Token时间 | 秒 |
| E2E | End-to-End，端到端总时间 | 秒 |
| Memory | 内存占用 | GB |
| Accuracy | MMLU准确率（如有） | % |

## 🛠️ 技术栈

- **前端**: 原生 HTML/CSS/JavaScript
- **后端**: Netlify Serverless Functions
- **AI 接口**: AMD LLM API (多端点支持)
- **数据处理**: Python + pandas
- **部署**: Netlify (支持静态托管 + Serverless)

## 🔐 API 认证

AMD LLM API 使用 `Ocp-Apim-Subscription-Key` 头进行认证：

```javascript
headers: {
    'Content-Type': 'application/json',
    'Ocp-Apim-Subscription-Key': 'YOUR_API_KEY'
}
```

> **注意**: 这与标准 OpenAI 的 `Authorization: Bearer` 认证方式不同，因此无法直接用于支持 OpenAI 格式的第三方应用。

## 📝 许可证

MIT License

## 🤝 贡献

欢迎提交Issue和Pull Request！
