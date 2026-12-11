# AMD LLM Gateway API 完整指南

> 最后更新: 2026-03-11  
> 测试 API Key: 已验证 75 个模型

---

## 📋 目录

1. [概述](#概述)
2. [认证方式](#认证方式)
3. [端点总览](#端点总览)
4. [可用模型列表](#可用模型列表)
5. [调用示例](#调用示例)
6. [在开源工具中使用](#在开源工具中使用)
7. [注意事项](#注意事项)

---

## 概述

AMD LLM Gateway 是 AMD 内部的 LLM API 服务网关，提供对多个 LLM 提供商的统一访问。支持：
- Azure OpenAI (GPT-4/5, O1/O3 系列)
- Anthropic Claude (Opus, Sonnet, Haiku)
- Google Gemini
- On-Prem 自托管模型 (Llama, DeepSeek, StarCoder 等)

---

## 认证方式

所有请求需要在 HTTP Header 中携带 API Key：

```
Ocp-Apim-Subscription-Key: your-api-key
```

---

## 端点总览

### 🔵 统一端点 (推荐)

| 端点 | URL | 格式 | 支持模型 |
|------|-----|------|----------|
| **OpenAI 兼容** | `https://llm-api.amd.com/api/v1/chat/completions` | OpenAI | GPT, O1/O3, Gemini |
| **模型列表** | `https://llm-api.amd.com/api/v1/models` | OpenAI | 列出所有模型 |

### 🟣 Anthropic 端点

| 端点 | URL | 格式 |
|------|-----|------|
| **Claude Chat** | `https://llm-api.amd.com/Anthropic/v1/messages` | Anthropic Native |

### 🟢 On-Prem 端点 (自托管模型)

| 端点 | URL | 格式 |
|------|-----|------|
| **Chat** | `https://llm-api.amd.com/OnPrem/chat/completions` | OpenAI |
| **Completions** | `https://llm-api.amd.com/OnPrem/completions` | OpenAI |
| **Embeddings** | `https://llm-api.amd.com/OnPrem/embeddings` | OpenAI |

---

## 可用模型列表

### ✅ Azure OpenAI 端点 (18 个可用)

**端点**: `/api/v1/chat/completions`

| 模型 | 状态 | 说明 |
|------|------|------|
| `gpt-4` | ✅ | GPT-4 基础版 |
| `gpt-4-32k` | ✅ | GPT-4 32K 上下文 |
| `gpt-4-turbo` | ✅ | GPT-4 Turbo |
| `gpt-4.1` | ✅ | GPT-4.1 |
| `gpt-4.1-mini` | ✅ | GPT-4.1 Mini |
| `gpt-4.1-nano` | ✅ | GPT-4.1 Nano |
| `gpt-4o` | ✅ | GPT-4 Omni |
| `gpt-4o-mini` | ✅ | GPT-4 Omni Mini |
| `gpt-5` | ✅ | GPT-5 |
| `gpt-5-chat` | ✅ | GPT-5 Chat |
| `gpt-5-mini` | ✅ | GPT-5 Mini |
| `gpt-5-nano` | ✅ | GPT-5 Nano |
| `gpt-5.1` | ✅ | GPT-5.1 |
| `gpt-5.2` | ✅ | GPT-5.2 |
| `o1` | ✅ | O1 推理模型 |
| `o3` | ✅ | O3 模型 |
| `o3-mini` | ✅ | O3 Mini |
| `o4-mini` | ✅ | O4 Mini |

**不可用模型**:
- `gpt-5-codex`, `gpt-5.1-codex`, `gpt-5.2-codex` (500 错误)
- `gpt-5.3-chat`, `gpt-5.4` (400 错误)
- `o1-mini`, `o1-preview`, `o3-pro` (错误)
- `codex-mini`, `computer-use-preview` (错误)

---

### 🟣 Anthropic Claude (9 个可用)

**端点**: `/Anthropic/v1/messages`

| 模型 | 状态 | 别名 |
|------|------|------|
| `Claude-Opus-4` | ✅ | - |
| `Claude-Opus-4.1` | ✅ | - |
| `Claude-Opus-4.5` | ✅ | `claude-opus-4-5` |
| `Claude-Opus-4.6` | ✅ | - |
| `Claude-Sonnet-3.7` | ✅ | - |
| `Claude-Sonnet-4` | ✅ | `claude-sonnet-4` |
| `Claude-Sonnet-4.5` | ✅ | - |
| `Claude-Sonnet-4.6` | ✅ | - |
| `Claude-Haiku-4.5` | ✅ | `claude-haiku-4-5` |

> 💡 支持大小写和连字符变体，如 `claude-opus-4-5` 等同于 `Claude-Opus-4.5`

---

### 🟢 On-Prem 自托管模型 (11 个可用)

**端点**: `/OnPrem/chat/completions`

| 模型 | 状态 | 类型 |
|------|------|------|
| `GPT-oss-20B` | ✅ | GPT 开源 20B |
| `GPT-oss-120B` | ✅ | GPT 开源 120B |
| `Llama-3.2-11B-Vision` | ✅ | Llama 3.2 视觉 11B |
| `Llama-3.2-90B-Vision` | ✅ | Llama 3.2 视觉 90B |
| `Llama-4-Maverick-17B` | ✅ | Llama 4 Maverick |
| `Llama-4-Scout-17B` | ✅ | Llama 4 Scout |
| `DeepSeek-R1` | ✅ | DeepSeek R1 推理模型 |
| `DeepSeek-R1-Distill-Llama-8B` | ✅ | DeepSeek R1 蒸馏版 |
| `DeepSeek-R1-Distill-Qwen-14B` | ✅ | DeepSeek R1 蒸馏版 |
| `DeepSeek-Coder-6.7B` | ✅ | DeepSeek 代码模型 |
| `StarCoder2-15b` | ✅ | StarCoder2 代码模型 |

**不可用模型**:
- `DeepSeek-Coder-6B` (400)
- `CodeLlama-13B` (500)

---

### 🔵 Google Gemini (通过统一端点)

**端点**: `/api/v1/chat/completions`

| 模型 | 状态 |
|------|------|
| `gemini-2.0-flash` | ✅ |
| `gemini-2.0-flash-lite` | ✅ |
| `gemini-2.5-flash` | ✅ |
| `gemini-2.5-flash-lite` | ✅ |
| `gemini-2.5-pro` | ✅ |
| `gemini-3-pro-preview` | ✅ |

> ⚠️ Gemini 通过 `/api/v1/chat/completions` 端点调用，不是原生 Gemini 格式

---

## 调用示例

### Python (requests)

```python
import requests

API_KEY = "your-api-key"

# GPT-5 示例
response = requests.post(
    "https://llm-api.amd.com/api/v1/chat/completions",
    headers={
        "Content-Type": "application/json",
        "Ocp-Apim-Subscription-Key": API_KEY
    },
    json={
        "model": "gpt-5",
        "messages": [
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": "Hello!"}
        ],
        "max_tokens": 100
    }
)

print(response.json()["choices"][0]["message"]["content"])
```

### Python (OpenAI SDK)

```python
import openai
import os

client = openai.OpenAI(
    base_url="https://llm-api.amd.com/api/v1",
    api_key="dummy",  # 实际认证通过 header
    default_headers={
        "Ocp-Apim-Subscription-Key": "your-api-key"
    }
)

response = client.chat.completions.create(
    model="gpt-5",
    messages=[{"role": "user", "content": "Hello!"}],
    max_tokens=100
)

print(response.choices[0].message.content)
```

### Claude (Anthropic 格式)

```python
import requests

response = requests.post(
    "https://llm-api.amd.com/Anthropic/v1/messages",
    headers={
        "Content-Type": "application/json",
        "Ocp-Apim-Subscription-Key": "your-api-key"
    },
    json={
        "model": "Claude-Opus-4.5",
        "messages": [{"role": "user", "content": "Hello!"}],
        "max_tokens": 100
    }
)

print(response.json()["content"][0]["text"])
```

### On-Prem 模型

```python
import requests

response = requests.post(
    "https://llm-api.amd.com/OnPrem/chat/completions",
    headers={
        "Content-Type": "application/json",
        "Ocp-Apim-Subscription-Key": "your-api-key"
    },
    json={
        "model": "DeepSeek-R1",
        "messages": [{"role": "user", "content": "Hello!"}],
        "max_tokens": 100
    }
)

print(response.json()["choices"][0]["message"]["content"])
```

### JavaScript (fetch)

```javascript
const response = await fetch('https://llm-api.amd.com/api/v1/chat/completions', {
    method: 'POST',
    headers: {
        'Content-Type': 'application/json',
        'Ocp-Apim-Subscription-Key': 'your-api-key'
    },
    body: JSON.stringify({
        model: 'gpt-5',
        messages: [{ role: 'user', content: 'Hello!' }],
        max_tokens: 100
    })
});

const data = await response.json();
console.log(data.choices[0].message.content);
```

---

## 在开源工具中使用

### LangChain

```python
from langchain_openai import ChatOpenAI

llm = ChatOpenAI(
    base_url="https://llm-api.amd.com/api/v1",
    api_key="dummy",
    model="gpt-5",
    default_headers={
        "Ocp-Apim-Subscription-Key": "your-api-key"
    }
)

response = llm.invoke("Hello!")
print(response.content)
```

### Open WebUI / ChatGPT-Next-Web

1. 设置 API Base URL: `https://llm-api.amd.com/api/v1`
2. 设置 API Key: 任意值 (如 `dummy`)
3. 添加自定义 Header: `Ocp-Apim-Subscription-Key: your-api-key`
4. 选择模型: `gpt-5`, `gpt-4o`, `o3`, 等

### AutoGPT / AgentGPT

```bash
# .env 文件
OPENAI_API_BASE=https://llm-api.amd.com/api/v1
OPENAI_API_KEY=dummy
# 注意：需要在代码中额外设置 Ocp-Apim-Subscription-Key header
```

---

## 注意事项

### 🔒 安全与审计

- ✅ 所有请求都会被记录 (用于安全审计)
- ❌ 数据不会用于模型训练
- ❌ 数据不会被其他应用访问

### ⚠️ 使用限制

1. **仅限内部使用**: 这是 AMD 内部服务
2. **速率限制**: 可能有调用频率限制
3. **API Key 安全**: 不要在公开代码中暴露 API Key

### 🔑 获取 API Key

1. 创建内部 ticket 申请
2. 提供组织名称和邮箱
3. 等待管理员审批

---

## 快速参考

| 用途 | 端点 | 推荐模型 |
|------|------|----------|
| 通用对话 | `/api/v1/chat/completions` | `gpt-5`, `gpt-4o` |
| 推理任务 | `/api/v1/chat/completions` | `o3`, `DeepSeek-R1` |
| 代码生成 | `/OnPrem/chat/completions` | `StarCoder2-15b`, `DeepSeek-Coder-6.7B` |
| 长文本 | `/api/v1/chat/completions` | `gpt-4-32k`, `Claude-Opus-4.5` |
| 快速响应 | `/api/v1/chat/completions` | `gpt-5-nano`, `o3-mini` |
| Claude 特性 | `/Anthropic/v1/messages` | `Claude-Opus-4.5`, `Claude-Sonnet-4` |

---

*文档由自动化测试脚本生成，基于实际 API 测试结果*
