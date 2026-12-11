# 架构说明

## 系统概述

AMD Ryzen AI LLM 性能测试数据可视化仪表盘是一个支持 **本地静态运行** 和 **云端部署** 的混合架构应用：
- **本地模式**：纯前端静态网页，可直接在浏览器中运行
- **部署模式**：通过 Netlify Functions 支持 AI 智能查询

## 架构图

```
┌─────────────────────────────────────────────────────────────────────┐
│                        用户界面 (index.html)                          │
├─────────────────────────────────────────────────────────────────────┤
│  ┌─────────┐  ┌─────────┐  ┌─────────┐  ┌─────────┐  ┌─────────┐  │
│  │ 筛选面板 │  │ 概览卡片 │  │ 图表区域 │  │ 数据表格 │  │ AI 聊天  │  │
│  └─────────┘  └─────────┘  └─────────┘  └─────────┘  └─────────┘  │
│        │            │            │            │            │        │
│        └────────────┴────────────┴────────────┴────────────┘        │
│                                   │                                  │
│                             事件驱动更新                              │
├─────────────────────────────────────────────────────────────────────┤
│                          应用逻辑 (app.js)                           │
│  ┌────────────┐  ┌────────────┐  ┌────────────┐  ┌──────────────┐  │
│  │ 图表配置    │  │ 数据筛选    │  │ 图表渲染    │  │ AI 查询引擎  │  │
│  │ chartConfig │  │currentFilter│  │ renderChart │  │sendChatMsg  │  │
│  └────────────┘  └────────────┘  └────────────┘  └──────┬───────┘  │
│                                                          │          │
├──────────────────────────────────────────────────────────┼──────────┤
│                       数据层 (data.js)                    │          │
│  ┌─────────────────────────────────────────────────────┐ │          │
│  │         LLM_DATA.allData (NPU + Hybrid 数据)         │ │          │
│  │  model | platform | version | mode | prompt | output │ │          │
│  │  ttft  | tokenSpeed | e2e | memory | baseModel       │ │          │
│  └─────────────────────────────────────────────────────┘ │          │
└──────────────────────────────────────────────────────────┼──────────┘
                                                           │
                    ┌──────────────────────────────────────┘
                    │
          ┌─────────┴─────────┐
          ▼                   ▼
┌───────────────────┐  ┌───────────────────────────────────────┐
│    本地模式        │  │            部署模式 (Netlify)          │
│                   │  │                                       │
│  直接调用         │  │  ┌─────────────────────────────────┐  │
│  AMD LLM API      │  │  │  Netlify Function (chat.js)    │  │
│  (需手动输入Key)  │  │  │  - API Key 从环境变量读取        │  │
│                   │  │  │  - 代理请求到 AMD API           │  │
└─────────┬─────────┘  │  └─────────────┬───────────────────┘  │
          │            │                │                       │
          └────────────┴────────────────┘
                       │
                       ▼
        ┌──────────────────────────────────────┐
        │         AMD LLM API 端点              │
        │  ┌────────────────────────────────┐  │
        │  │ Azure OpenAI (GPT-5)           │  │
        │  │ Anthropic Claude               │  │
        │  │ On-Prem (GPT-oss, DeepSeek)    │  │
        │  └────────────────────────────────┘  │
        │                                      │
        │  认证方式: Ocp-Apim-Subscription-Key │
        └──────────────────────────────────────┘

数据来源:
┌─────────────────────────────────────────────────────────────────────┐
│  OGA_Test-NPU.xlsx  ──┐                                             │
│                       ├──► convert_excel_to_js_v3.py ──► data.js    │
│  OGA_Test-Hybrid.xlsx ┘                                             │
└─────────────────────────────────────────────────────────────────────┘
```

## 核心模块

### 1. 图表配置管理 (chartConfig)

```javascript
let chartConfig = {
    prompt: 128,      // 当前选择的Prompt长度
    output: 128,      // 当前选择的Output长度
    platform: 'Strix Point'  // 当前选择的平台
};
```

**职责**：
- 管理图表显示的配置状态
- 响应用户配置选择变化
- 触发图表重新渲染

### 2. 数据筛选器 (currentFilters)

```javascript
let currentFilters = {
    modes: ['NPU', 'Hybrid'],  // 支持多模式
    models: [],      // 选中的模型列表
    platforms: [],   // 选中的平台列表
    versions: []     // 选中的版本列表
};
```

**职责**：
- 管理详细数据表格的筛选状态
- 过滤数据集
- 应用多条件筛选

### 3. 图表渲染器

**核心函数**：
- `updateCharts(data)` - 根据配置渲染所有图表
- `renderBarChart(containerId, data, metric, unit)` - 渲染柱状图
- `renderAccuracyChart(containerId, data)` - 渲染准确率图表

**数据流**：
```
原始数据 → chartConfig过滤 → 单一平台+配置的数据 → 渲染图表
```

### 4. 数据表格管理

**核心函数**：
- `updateTable(data)` - 更新数据表格显示
- `filterTable(searchTerm)` - 表格搜索过滤
- `exportToCSV()` - 导出CSV文件

## 数据流

```
用户操作                    状态变化                    UI更新
────────                    ────────                    ──────
选择平台           →   chartConfig.platform    →   图表重新渲染
选择Prompt        →   chartConfig.prompt      →   图表重新渲染
选择Output        →   chartConfig.output      →   图表重新渲染
筛选模型          →   currentFilters.models   →   表格重新渲染
搜索模型          →   filterTable()           →   表格行显示/隐藏
```

## 关键设计决策

### 1. 单一平台显示
**原因**：不同平台硬件不同，性能差异大，跨平台平均值没有参考意义。
**实现**：图表数据只显示选定平台的数据，不做平均处理。

### 2. 数据溯源
**原因**：用户需要验证图表数据的准确性。
**实现**：图表使用的数据与详细表格中的记录完全对应，可直接查找验证。

### 3. 混合架构
**原因**：既要支持本地快速预览，又要支持云端 AI 功能。
**实现**：
- 核心功能（图表、筛选、导出）纯前端实现
- AI 功能支持两种模式：本地直接调用 / Netlify Functions 代理

### 4. AI 数据查询策略
**原因**：LLM 可能编造数据，需要确保准确性。
**实现**：
- 前端先在 `data.js` 中筛选相关数据
- 以 JSON + 表格格式传递给 LLM
- 系统提示词强调"禁止编造"
- 降低 temperature (0.3) 减少随机性

## 文件说明

| 文件 | 大小 | 说明 |
|------|------|------|
| index.html | ~8KB | 页面结构和组件 |
| login.html | ~3KB | 登录页面 |
| styles.css | ~12KB | 样式定义 |
| app.js | ~25KB | 应用逻辑（含 AI 功能） |
| data.js | ~300KB | 性能测试数据 (NPU + Hybrid) |
| netlify/functions/chat.js | ~3KB | AI API 代理函数 |
| convert_excel_to_js_v3.py | ~5KB | 数据转换脚本 |

## AI 查询模块

### 核心组件

```javascript
// API 配置
const API_CONFIG = {
    ENDPOINTS: {
        // AMD API 端点
        'amd-openai': { url: '...', format: 'openai', proxyEndpoint: 'amd-openai' },
        'amd-anthropic': { url: '...', format: 'anthropic', proxyEndpoint: 'amd-anthropic' },
        'amd-onprem': { url: '...', format: 'openai', proxyEndpoint: 'amd-onprem' },
        // 第三方 API 端点
        'openai-official': { url: '...', format: 'openai', proxyEndpoint: 'openai' },
        'minimax': { url: '...', format: 'minimax', proxyEndpoint: 'minimax' },
        'zhipu': { url: '...', format: 'openai', proxyEndpoint: 'zhipu' },
        'moonshot': { url: '...', format: 'openai', proxyEndpoint: 'moonshot' },
        'deepseek': { url: '...', format: 'openai', proxyEndpoint: 'deepseek' },
        'qwen': { url: '...', format: 'openai', proxyEndpoint: 'qwen' },
        'siliconflow': { url: '...', format: 'openai', proxyEndpoint: 'siliconflow' },
        // 本地服务端点
        'lemonade': { url: 'http://localhost:8000/...', customizable: true },
        'ollama': { url: 'http://localhost:11434/...', customizable: true },
        'llamacpp': { url: 'http://localhost:8080/...', customizable: true }
    },
    localApiKey: null,    // 本地存储的 API Key
    isLocalMode: false,   // 运行模式检测
    selectedEndpoint: 'amd-openai',
    selectedModel: 'gpt-5'
};
```

### 后端代理架构 (v2.3.0+)

```
┌─────────────────────────────────────────────────────────────────────┐
│                         用户浏览器                                    │
│  ┌───────────────────────────────────────────────────────────────┐  │
│  │ API 配置面板                                                   │  │
│  │  - 选择端点 (AMD / 第三方 / 本地)                              │  │
│  │  - 输入 API Key                                               │  │
│  │  - 选择模型                                                   │  │
│  └───────────────────────────────────────────────────────────────┘  │
│                                │                                     │
│                                ▼                                     │
│  ┌───────────────────────────────────────────────────────────────┐  │
│  │ callNetlifyFunction() / callAmdApiDirect()                    │  │
│  │  - 构建请求体 (messages, performanceData)                     │  │
│  │  - 传入 apiKey, endpoint, model                               │  │
│  └───────────────────────────────────────────────────────────────┘  │
└────────────────────────────────┬────────────────────────────────────┘
                                 │
                                 │ HTTPS POST (API Key 在 body 中)
                                 ▼
┌─────────────────────────────────────────────────────────────────────┐
│                   Netlify Function (chat.js)                         │
│  ┌───────────────────────────────────────────────────────────────┐  │
│  │ 1. 解析请求 (apiKey, endpoint, model, messages)               │  │
│  │ 2. 根据 endpoint 选择预置配置                                  │  │
│  │ 3. 构建请求头 (Ocp-Apim-Subscription-Key 或 Bearer)           │  │
│  │ 4. 转换请求格式 (OpenAI / Anthropic / MiniMax)                │  │
│  │ 5. 代理请求到真实 API                                         │  │
│  │ 6. 统一响应格式返回                                           │  │
│  └───────────────────────────────────────────────────────────────┘  │
└────────────────────────────────┬────────────────────────────────────┘
                                 │
                                 │ API Key 在这里使用，不暴露给浏览器
                                 ▼
┌─────────────────────────────────────────────────────────────────────┐
│                         真实 API 端点                                │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐     │
│  │ AMD LLM API     │  │ OpenAI 官方      │  │ 国内大模型       │     │
│  │ - Azure OpenAI  │  │ - GPT-4o        │  │ - MiniMax       │     │
│  │ - Anthropic     │  │ - GPT-3.5       │  │ - 智谱 GLM      │     │
│  │ - On-Prem       │  │                 │  │ - 月之暗面       │     │
│  └─────────────────┘  └─────────────────┘  │ - DeepSeek      │     │
│                                            │ - 通义千问       │     │
│                                            │ - 硅基流动       │     │
│                                            └─────────────────┘     │
└─────────────────────────────────────────────────────────────────────┘
```

### 安全性设计

| 模式 | API Key 存储 | API Key 传输 | 安全等级 |
|------|-------------|-------------|---------|
| 本地模式 (直接调用) | localStorage | 请求 Headers | ⚠️ 中 (可在 F12 看到) |
| 部署模式 (后端代理) | localStorage | 请求 Body (HTTPS) | ✅ 高 (不暴露到浏览器 Network) |
| 本地服务 | 无需 Key | 无 | ✅ 安全 |

### 数据流

```
用户问题 → 解析筛选条件 → 本地数据筛选 → 构建上下文 → 调用 LLM → 返回答案
     │           │              │              │           │
     │    版本/Prompt/Output    │              │           │
     │    正则匹配              │              │           │
     │                          │              │           │
     │                   data.js.filter()      │           │
     │                                         │           │
     │                     JSON + 表格格式     │           │
     │                                         │           │
     │                              ┌──────────┴──────────┐
     │                              │                     │
     │                        本地服务               云端 API
     │                   (Lemonade/Ollama)     (通过后端代理)
     │                         │                     │
     │                    直接调用            Netlify Function
     └────────────────────────────────────────────────────────
```

## 扩展点

1. **添加新平台**：在Excel中添加数据，运行转换脚本即可
2. **添加新指标**：修改data.js数据结构，更新图表渲染函数
3. **添加新图表类型**：在app.js中添加新的渲染函数
4. **添加数据比较**：可扩展支持跨版本或跨平台对比视图
5. **添加新 LLM 端点**：在 `API_CONFIG.ENDPOINTS` 中添加
6. **自定义 AI 提示词**：修改 `buildSystemPrompt()` 函数
