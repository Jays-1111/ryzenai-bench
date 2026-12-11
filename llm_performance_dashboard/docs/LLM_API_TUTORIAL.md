# 🎓 LLM API 学习教程

> 从零开始学习如何调用大语言模型 API

---

## 📋 目录

1. [基础概念](#1-基础概念)
2. [HTTP 请求基础](#2-http-请求基础)
3. [API 端点详解](#3-api-端点详解)
4. [请求参数详解](#4-请求参数详解)
5. [响应格式解析](#5-响应格式解析)
6. [代码实战讲解](#6-代码实战讲解)
7. [不同 API 格式对比](#7-不同-api-格式对比)
8. [常见错误与调试](#8-常见错误与调试)
9. [进阶知识](#9-进阶知识)
10. [学习资源](#10-学习资源)

---

## 1. 基础概念

### 1.1 什么是 LLM API？

**LLM (Large Language Model)** = 大语言模型，如 GPT-4、Claude、Llama 等

**API (Application Programming Interface)** = 应用程序编程接口

**LLM API** = 让你的程序能够与大语言模型对话的接口

```
┌─────────────┐     HTTP 请求      ┌─────────────┐
│  你的程序    │ ────────────────→ │   LLM API   │
│  (Client)   │ ←──────────────── │   (Server)  │
└─────────────┘     HTTP 响应      └─────────────┘
```

### 1.2 为什么需要 API？

大语言模型太大了，无法在普通电脑上运行：
- GPT-4: 需要多台 A100 GPU
- Claude: 只能通过 Anthropic 的服务访问
- 本地模型: 需要至少 16GB+ 显存

所以我们通过 **网络请求** 来调用运行在云端的模型。

### 1.3 API 调用流程

```
1. 准备请求 → 2. 发送到服务器 → 3. 服务器处理 → 4. 返回响应 → 5. 解析结果
```

详细流程：
```python
# 1. 准备请求数据
request_data = {
    "model": "gpt-5",
    "messages": [{"role": "user", "content": "你好"}]
}

# 2. 发送 HTTP POST 请求
response = requests.post(url, json=request_data, headers=headers)

# 3. 服务器内部: 模型生成回复 (我们看不到)

# 4. 服务器返回响应
# response.status_code = 200 (成功)
# response.json() = {"choices": [...]}

# 5. 解析结果
answer = response.json()["choices"][0]["message"]["content"]
```

---

## 2. HTTP 请求基础

### 2.1 HTTP 方法

| 方法 | 用途 | LLM API 中的应用 |
|------|------|------------------|
| **GET** | 获取数据 | 获取模型列表 |
| **POST** | 发送数据 | 发送对话请求 |
| PUT | 更新数据 | (较少使用) |
| DELETE | 删除数据 | (较少使用) |

### 2.2 URL 结构

```
https://llm-api.amd.com/api/v1/chat/completions
└─┬──┘ └──────┬───────┘└────────┬────────────┘
 协议      域名/主机           路径 (端点)
```

**完整 URL 示例**:
```
https://llm-api.amd.com/api/v1/chat/completions
│
├── 协议: https (加密的 HTTP)
├── 域名: llm-api.amd.com (AMD 的 LLM API 服务器)
└── 端点: /api/v1/chat/completions (聊天完成接口)
```

### 2.3 HTTP Headers (请求头)

请求头携带元信息，告诉服务器如何处理请求：

```python
headers = {
    "Content-Type": "application/json",        # 告诉服务器：我发送的是 JSON 格式数据
    "Ocp-Apim-Subscription-Key": "your-key"    # 认证：证明我有权限调用 API
}
```

常见的 Headers：

| Header | 说明 | 示例值 |
|--------|------|--------|
| `Content-Type` | 请求体的数据格式 | `application/json` |
| `Authorization` | 标准认证头 | `Bearer sk-xxx` |
| `Ocp-Apim-Subscription-Key` | AMD 特有的认证头 | `your-api-key` |
| `User-Agent` | 客户端标识 | `Python/3.10` |

### 2.4 HTTP 状态码

| 状态码 | 含义 | 原因 |
|--------|------|------|
| **200** | ✅ 成功 | 请求正常处理 |
| **400** | ❌ 错误请求 | 参数错误、模型不存在 |
| **401** | ❌ 未授权 | API Key 无效或缺失 |
| **403** | ❌ 禁止访问 | 没有权限访问该资源 |
| **404** | ❌ 未找到 | 端点 URL 错误 |
| **429** | ❌ 请求过多 | 超出速率限制 |
| **500** | ❌ 服务器错误 | 服务端内部问题 |

---

## 3. API 端点详解

### 3.1 什么是端点 (Endpoint)？

**端点** = API 服务器上的一个特定路径，处理特定类型的请求

就像一个公司有多个部门：
```
公司 (服务器): https://llm-api.amd.com
├── 销售部 (聊天端点): /api/v1/chat/completions
├── 人事部 (模型列表): /api/v1/models
├── 技术部 (Claude): /Anthropic/v1/messages
└── 工厂 (On-Prem): /OnPrem/chat/completions
```

### 3.2 AMD LLM Gateway 的端点

```python
BASE_URL = "https://llm-api.amd.com"

ENDPOINTS = {
    # ====== OpenAI 兼容端点 ======
    "聊天完成": f"{BASE_URL}/api/v1/chat/completions",  # POST: 发送对话
    "模型列表": f"{BASE_URL}/api/v1/models",            # GET: 查看可用模型
    
    # ====== Anthropic Claude 端点 ======
    "Claude 对话": f"{BASE_URL}/Anthropic/v1/messages", # POST: Claude 专用格式
    
    # ====== On-Prem (自托管) 端点 ======
    "自托管聊天": f"{BASE_URL}/OnPrem/chat/completions", # POST: Llama/DeepSeek 等
    "自托管补全": f"{BASE_URL}/OnPrem/completions",      # POST: 文本补全
    "自托管嵌入": f"{BASE_URL}/OnPrem/embeddings",       # POST: 文本向量化
}
```

### 3.3 端点对应的模型

| 端点 | 支持的模型 | 请求格式 |
|------|-----------|----------|
| `/api/v1/chat/completions` | GPT-4/5, O1/O3, Gemini | OpenAI |
| `/Anthropic/v1/messages` | Claude Opus/Sonnet/Haiku | Anthropic |
| `/OnPrem/chat/completions` | Llama, DeepSeek, GPT-oss | OpenAI |

---

## 4. 请求参数详解

### 4.1 必需参数

#### `model` - 模型名称
```python
"model": "gpt-5"  # 指定使用哪个模型
```

可选值示例：
- OpenAI: `gpt-4`, `gpt-4o`, `gpt-5`, `o3`
- Claude: `Claude-Opus-4.5`, `Claude-Sonnet-4`
- On-Prem: `DeepSeek-R1`, `Llama-4-Maverick-17B`

#### `messages` - 对话历史
```python
"messages": [
    {"role": "system", "content": "你是一个有帮助的助手"},  # 系统提示
    {"role": "user", "content": "你好"},                    # 用户消息
    {"role": "assistant", "content": "你好！有什么可以帮助你的？"},  # AI 回复
    {"role": "user", "content": "今天天气怎么样？"}          # 新的用户消息
]
```

**角色 (role) 说明**：

| role | 说明 | 用途 |
|------|------|------|
| `system` | 系统提示 | 设定 AI 的行为、性格、限制 |
| `user` | 用户消息 | 用户输入的问题或指令 |
| `assistant` | AI 回复 | AI 之前的回复 (用于多轮对话) |

**为什么需要消息历史？**

LLM 本身是"无状态"的，每次请求都是独立的。要实现多轮对话，需要把之前的对话都发送给模型：

```python
# 第一轮
messages = [{"role": "user", "content": "我叫小明"}]
# AI 回复: "你好小明！"

# 第二轮 - 需要包含历史
messages = [
    {"role": "user", "content": "我叫小明"},
    {"role": "assistant", "content": "你好小明！"},
    {"role": "user", "content": "我叫什么名字？"}  # 新问题
]
# AI 回复: "你叫小明。"  (因为记得之前的对话)
```

### 4.2 可选参数

#### `max_tokens` / `max_completion_tokens` - 最大生成长度

```python
"max_tokens": 100  # 最多生成 100 个 token
```

**什么是 Token？**
- Token ≈ 词或词的一部分
- 英文: 1 token ≈ 4 个字符 (如 "hello" = 1 token)
- 中文: 1 个汉字 ≈ 1-2 个 token
- 估算: 100 tokens ≈ 75 英文单词 ≈ 50 中文字

#### `temperature` - 随机性/创造性

```python
"temperature": 0.7  # 范围 0-2
```

| 值 | 效果 | 适用场景 |
|----|------|----------|
| 0 | 完全确定性，每次输出相同 | 代码生成、数据提取 |
| 0.3-0.5 | 较低随机性 | 问答、摘要 |
| 0.7 | 默认值，平衡创造性和准确性 | 通用对话 |
| 1.0+ | 高随机性，创造性输出 | 创意写作、头脑风暴 |

#### `top_p` - 核采样

```python
"top_p": 0.9  # 范围 0-1
```

只从累积概率达到 `top_p` 的 token 中采样。通常和 temperature 二选一使用。

#### `n` - 生成数量

```python
"n": 3  # 生成 3 个不同的回复
```

#### `stop` - 停止词

```python
"stop": ["\n", "END", "。"]  # 遇到这些词就停止生成
```

#### `stream` - 流式输出

```python
"stream": True  # 边生成边返回，而不是等全部完成
```

### 4.3 完整请求示例

```python
request_data = {
    # 必需参数
    "model": "gpt-5",
    "messages": [
        {"role": "system", "content": "你是一个友好的助手，回答要简洁明了。"},
        {"role": "user", "content": "解释一下什么是机器学习"}
    ],
    
    # 可选参数
    "max_tokens": 500,        # 最多 500 token
    "temperature": 0.7,       # 中等创造性
    "top_p": 1,              # 不限制采样
    "n": 1,                  # 只生成 1 个回复
    "stream": False,         # 不使用流式
    "stop": None             # 不设停止词
}
```

---

## 5. 响应格式解析

### 5.1 OpenAI 格式响应

```json
{
    "id": "chatcmpl-abc123",
    "object": "chat.completion",
    "created": 1677858242,
    "model": "gpt-5",
    "choices": [
        {
            "index": 0,
            "message": {
                "role": "assistant",
                "content": "机器学习是人工智能的一个分支，它使计算机能够从数据中学习..."
            },
            "finish_reason": "stop"
        }
    ],
    "usage": {
        "prompt_tokens": 50,
        "completion_tokens": 100,
        "total_tokens": 150
    }
}
```

**字段解释**：

| 字段 | 说明 |
|------|------|
| `id` | 请求的唯一标识符 |
| `object` | 响应类型 |
| `created` | 创建时间戳 (Unix 时间) |
| `model` | 实际使用的模型 |
| `choices` | 生成的回复列表 |
| `choices[0].message.content` | **AI 的回复内容** (最重要！) |
| `choices[0].finish_reason` | 停止原因 |
| `usage` | Token 使用统计 |

**`finish_reason` 可能的值**：

| 值 | 说明 |
|----|------|
| `stop` | 正常结束 |
| `length` | 达到 max_tokens 限制 |
| `content_filter` | 被内容过滤器拦截 |

### 5.2 提取回复内容

```python
response = requests.post(url, json=data, headers=headers)
result = response.json()

# 提取 AI 的回复
ai_reply = result["choices"][0]["message"]["content"]
print(ai_reply)

# 查看 token 使用量
tokens_used = result["usage"]["total_tokens"]
print(f"使用了 {tokens_used} 个 token")
```

### 5.3 Anthropic 格式响应

Claude 的响应格式略有不同：

```json
{
    "id": "msg_abc123",
    "type": "message",
    "role": "assistant",
    "content": [
        {
            "type": "text",
            "text": "机器学习是..."
        }
    ],
    "model": "claude-opus-4-5-20251101",
    "stop_reason": "end_turn",
    "usage": {
        "input_tokens": 50,
        "output_tokens": 100
    }
}
```

**提取 Claude 回复**：
```python
ai_reply = result["content"][0]["text"]
```

---

## 6. 代码实战讲解

### 6.1 测试脚本结构分析

让我们逐行解析 `test_all_endpoints.py`：

```python
"""
AMD LLM Gateway - Endpoint Model Testing Script
Tests all available endpoints and models
"""

# ========== 导入库 ==========
import requests  # HTTP 请求库，用于发送网络请求
import json      # JSON 处理库
from typing import Dict, List  # 类型提示，让代码更易读

# ========== 配置 ==========
API_KEY = "xxxxxxx"  # API 密钥
BASE_URL = "https://llm-api.amd.com"          # 基础 URL
```

### 6.2 端点配置结构

```python
ENDPOINTS = {
    "Azure OpenAI (api/v1)": {          # 端点名称（用于显示）
        "url": f"{BASE_URL}/api/v1/chat/completions",  # 完整 URL
        "format": "openai",              # 请求格式类型
        "models": [                      # 要测试的模型列表
            "gpt-4", "gpt-4-32k", ...
        ]
    },
    # ... 其他端点配置 ...
}
```

**f-string 语法**:
```python
BASE_URL = "https://llm-api.amd.com"
url = f"{BASE_URL}/api/v1/chat/completions"
# 结果: "https://llm-api.amd.com/api/v1/chat/completions"
```

### 6.3 测试函数详解

```python
def test_openai_format(url: str, model: str) -> tuple:
    """
    测试 OpenAI 兼容端点
    
    参数:
        url: API 端点 URL
        model: 要测试的模型名称
    
    返回:
        tuple: (状态码, 消息)
    """
    try:
        # 发送 POST 请求
        r = requests.post(
            url,                          # 目标 URL
            headers={                     # 请求头
                "Content-Type": "application/json",
                "Ocp-Apim-Subscription-Key": API_KEY
            },
            json={                        # 请求体 (自动转为 JSON)
                "model": model,
                "messages": [{"role": "user", "content": "hi"}],
                "max_tokens": 5           # 只需要 5 个 token 来测试
            },
            timeout=30                    # 30 秒超时
        )
        
        # 返回状态码和响应内容
        return r.status_code, r.text[:200] if r.status_code != 200 else "OK"
    
    except Exception as e:
        # 发生异常时返回 -1 和错误信息
        return -1, str(e)
```

**代码解释**：

| 代码 | 含义 |
|------|------|
| `requests.post(url, ...)` | 发送 POST 请求到指定 URL |
| `headers={...}` | 设置 HTTP 请求头 |
| `json={...}` | 请求体，自动序列化为 JSON 并设置 Content-Type |
| `timeout=30` | 30 秒内无响应则超时 |
| `r.status_code` | HTTP 状态码 (200, 400, 500 等) |
| `r.text` | 响应体的文本内容 |
| `r.json()` | 将响应体解析为 Python 字典 |

### 6.4 主函数逻辑

```python
def main():
    results = {}  # 存储结果
    
    # 遍历所有端点
    for endpoint_name, config in ENDPOINTS.items():
        print(f"Testing: {endpoint_name}")
        
        results[endpoint_name] = {"available": [], "unavailable": []}
        
        # 遍历该端点的所有模型
        for model in config["models"]:
            # 根据格式选择测试函数
            if config["format"] == "openai":
                status, msg = test_openai_format(config["url"], model)
            elif config["format"] == "anthropic":
                status, msg = test_anthropic_format(config["url"], model)
            # ...
            
            # 判断是否成功
            if status == 200:
                results[endpoint_name]["available"].append(model)
                print(f"  [OK]  {model}")
            else:
                results[endpoint_name]["unavailable"].append(model)
                print(f"  [X]   {model} ({status})")
```

---

## 7. 不同 API 格式对比

### 7.1 OpenAI 格式 (最常用)

```python
# 请求
{
    "model": "gpt-5",
    "messages": [
        {"role": "user", "content": "Hello"}
    ],
    "max_tokens": 100
}

# 响应
{
    "choices": [
        {"message": {"content": "Hi! How can I help?"}}
    ]
}
```

### 7.2 Anthropic 格式

```python
# 请求
{
    "model": "Claude-Opus-4.5",
    "messages": [
        {"role": "user", "content": "Hello"}
    ],
    "max_tokens": 100
}

# 响应
{
    "content": [
        {"type": "text", "text": "Hi! How can I help?"}
    ]
}
```

### 7.3 Google Gemini 原生格式

```python
# 请求 (原生格式)
{
    "contents": [
        {
            "parts": [{"text": "Hello"}]
        }
    ]
}

# 响应
{
    "candidates": [
        {
            "content": {
                "parts": [{"text": "Hi! How can I help?"}]
            }
        }
    ]
}
```

> 💡 AMD Gateway 的 Gemini 也支持 OpenAI 格式，通过 `/api/v1/chat/completions` 端点

### 7.4 格式对比表

| 特性 | OpenAI | Anthropic | Gemini |
|------|--------|-----------|--------|
| 消息字段 | `messages` | `messages` | `contents` |
| 内容提取 | `choices[0].message.content` | `content[0].text` | `candidates[0].content.parts[0].text` |
| Token 参数 | `max_tokens` | `max_tokens` | `maxOutputTokens` |
| 系统提示 | `role: "system"` | `system` 字段 | `systemInstruction` |

---

## 8. 常见错误与调试

### 8.1 常见错误

#### 400 Bad Request - 模型不存在

```json
{
    "error": {
        "code": "DeploymentNotFound",
        "message": "Deployment \"GPT53-Chat\" is not found"
    }
}
```

**解决**: 检查模型名称是否正确

#### 401 Unauthorized - 认证失败

```json
{
    "statusCode": 401,
    "message": "Access denied due to invalid subscription key"
}
```

**解决**: 检查 API Key 是否正确，Header 名称是否正确

#### 429 Too Many Requests - 速率限制

```json
{
    "error": {
        "code": "RateLimitExceeded",
        "message": "Rate limit exceeded"
    }
}
```

**解决**: 等待一段时间再请求，或联系管理员提高限额

### 8.2 调试技巧

#### 打印完整响应

```python
response = requests.post(url, json=data, headers=headers)
print("状态码:", response.status_code)
print("响应头:", response.headers)
print("响应体:", response.text)
```

#### 使用 try-except 捕获错误

```python
try:
    response = requests.post(url, json=data, headers=headers, timeout=30)
    response.raise_for_status()  # 如果状态码不是 2xx，抛出异常
    result = response.json()
except requests.exceptions.Timeout:
    print("请求超时")
except requests.exceptions.HTTPError as e:
    print(f"HTTP 错误: {e}")
except requests.exceptions.RequestException as e:
    print(f"请求错误: {e}")
except json.JSONDecodeError:
    print("响应不是有效的 JSON")
```

#### 验证请求数据

```python
import json

data = {
    "model": "gpt-5",
    "messages": [{"role": "user", "content": "hi"}]
}

# 打印将要发送的 JSON
print(json.dumps(data, indent=2, ensure_ascii=False))
```

---

## 9. 进阶知识

### 9.1 流式输出 (Streaming)

普通请求需要等待模型生成完所有内容才返回，流式请求可以边生成边返回：

```python
import requests

response = requests.post(
    url,
    headers=headers,
    json={
        "model": "gpt-5",
        "messages": [{"role": "user", "content": "写一首诗"}],
        "stream": True  # 开启流式
    },
    stream=True  # requests 库也要开启流式
)

# 逐块读取响应
for line in response.iter_lines():
    if line:
        line = line.decode('utf-8')
        if line.startswith('data: '):
            data = line[6:]  # 去掉 "data: " 前缀
            if data != '[DONE]':
                chunk = json.loads(data)
                content = chunk['choices'][0]['delta'].get('content', '')
                print(content, end='', flush=True)
```

### 9.2 函数调用 (Function Calling)

让 AI 调用你定义的函数：

```python
request_data = {
    "model": "gpt-5",
    "messages": [{"role": "user", "content": "北京天气怎么样？"}],
    "tools": [
        {
            "type": "function",
            "function": {
                "name": "get_weather",
                "description": "获取指定城市的天气",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "city": {"type": "string", "description": "城市名"}
                    },
                    "required": ["city"]
                }
            }
        }
    ]
}
```

### 9.3 嵌入向量 (Embeddings)

将文本转为向量，用于语义搜索：

```python
response = requests.post(
    "https://llm-api.amd.com/OnPrem/embeddings",
    headers=headers,
    json={
        "model": "text-embedding-3-small",
        "input": "这是一段要向量化的文本"
    }
)

embedding = response.json()["data"][0]["embedding"]
# embedding 是一个浮点数列表，如 [0.1, -0.2, 0.05, ...]
```

### 9.4 多模态 (Vision)

发送图片给模型：

```python
import base64

# 读取图片并编码为 base64
with open("image.png", "rb") as f:
    image_data = base64.b64encode(f.read()).decode()

request_data = {
    "model": "gpt-4o",
    "messages": [
        {
            "role": "user",
            "content": [
                {"type": "text", "text": "这张图片里有什么？"},
                {
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:image/png;base64,{image_data}"
                    }
                }
            ]
        }
    ]
}
```

---

## 10. 学习资源

### 10.1 官方文档

- [OpenAI API 文档](https://platform.openai.com/docs/api-reference)
- [Anthropic API 文档](https://docs.anthropic.com/claude/reference)
- [Google Gemini API](https://ai.google.dev/docs)

### 10.2 Python 库

```bash
pip install openai      # OpenAI 官方 SDK
pip install anthropic   # Anthropic 官方 SDK
pip install requests    # 通用 HTTP 请求库
pip install httpx       # 现代异步 HTTP 库
```

### 10.3 推荐学习路径

1. **基础**: 学习 HTTP 请求基础 (GET, POST, Headers, JSON)
2. **入门**: 使用 requests 库发送简单的 API 请求
3. **进阶**: 学习不同 API 格式 (OpenAI, Anthropic, Gemini)
4. **实战**: 构建简单的聊天应用
5. **深入**: 流式输出、函数调用、RAG 等高级功能

### 10.4 练习项目

1. **命令行聊天机器人**: 简单的对话程序
2. **多模型对比工具**: 同一问题发给不同模型，对比回答
3. **API 代理服务器**: 转发请求并记录日志
4. **文档问答系统**: 结合 Embeddings 实现 RAG
5. **代码助手**: 利用 Function Calling 执行代码

---

## 附录 A: 完整代码示例

### A.1 简单的聊天程序

```python
"""
simple_chat.py - 简单的命令行聊天程序
"""

import requests

API_KEY = "your-api-key"
BASE_URL = "https://llm-api.amd.com"

def chat(messages):
    """发送消息并获取回复"""
    response = requests.post(
        f"{BASE_URL}/api/v1/chat/completions",
        headers={
            "Content-Type": "application/json",
            "Ocp-Apim-Subscription-Key": API_KEY
        },
        json={
            "model": "gpt-5",
            "messages": messages,
            "max_tokens": 500
        }
    )
    
    if response.status_code == 200:
        return response.json()["choices"][0]["message"]["content"]
    else:
        return f"Error: {response.status_code} - {response.text}"

def main():
    print("=" * 50)
    print("简单聊天程序 (输入 'quit' 退出)")
    print("=" * 50)
    
    messages = [
        {"role": "system", "content": "你是一个友好的助手。"}
    ]
    
    while True:
        user_input = input("\n你: ").strip()
        
        if user_input.lower() == 'quit':
            print("再见！")
            break
        
        if not user_input:
            continue
        
        # 添加用户消息
        messages.append({"role": "user", "content": user_input})
        
        # 获取 AI 回复
        print("\nAI: ", end="")
        reply = chat(messages)
        print(reply)
        
        # 添加 AI 回复到历史
        messages.append({"role": "assistant", "content": reply})

if __name__ == "__main__":
    main()
```

### A.2 测试所有端点的模型

```python
"""
test_endpoints.py - 测试 API 端点可用性
"""

import requests

API_KEY = "your-api-key"

def test_model(url, model, format_type="openai"):
    """测试单个模型是否可用"""
    headers = {
        "Content-Type": "application/json",
        "Ocp-Apim-Subscription-Key": API_KEY
    }
    
    if format_type == "openai":
        data = {
            "model": model,
            "messages": [{"role": "user", "content": "hi"}],
            "max_tokens": 5
        }
    elif format_type == "anthropic":
        data = {
            "model": model,
            "messages": [{"role": "user", "content": "hi"}],
            "max_tokens": 5
        }
    
    try:
        r = requests.post(url, headers=headers, json=data, timeout=30)
        return r.status_code == 200
    except:
        return False

# 测试示例
models_to_test = [
    ("https://llm-api.amd.com/api/v1/chat/completions", "gpt-5", "openai"),
    ("https://llm-api.amd.com/Anthropic/v1/messages", "Claude-Opus-4.5", "anthropic"),
    ("https://llm-api.amd.com/OnPrem/chat/completions", "DeepSeek-R1", "openai"),
]

for url, model, fmt in models_to_test:
    result = test_model(url, model, fmt)
    status = "✅" if result else "❌"
    print(f"{status} {model}")
```

---

## 附录 B: 术语表

| 术语 | 英文 | 解释 |
|------|------|------|
| API | Application Programming Interface | 应用程序编程接口 |
| 端点 | Endpoint | API 服务器上处理请求的特定路径 |
| Token | Token | 模型处理的最小文本单位 |
| 上下文窗口 | Context Window | 模型一次能处理的最大 token 数 |
| 温度 | Temperature | 控制输出随机性的参数 |
| 流式输出 | Streaming | 边生成边返回，无需等待完成 |
| 系统提示 | System Prompt | 定义 AI 行为的初始指令 |
| 嵌入 | Embedding | 将文本转换为向量表示 |
| RAG | Retrieval-Augmented Generation | 检索增强生成 |
| 函数调用 | Function Calling | 让 AI 调用预定义的函数 |

---

## 附录 C: 快速参考卡

### HTTP 请求模板

```python
import requests

response = requests.post(
    "https://llm-api.amd.com/api/v1/chat/completions",  # URL
    headers={
        "Content-Type": "application/json",              # 内容类型
        "Ocp-Apim-Subscription-Key": "your-api-key"     # 认证
    },
    json={
        "model": "gpt-5",                                # 模型
        "messages": [{"role": "user", "content": "Hi"}], # 消息
        "max_tokens": 100                                # 最大长度
    }
)

result = response.json()
answer = result["choices"][0]["message"]["content"]
```

### 端点速查

| 用途 | 端点 |
|------|------|
| GPT/Gemini 对话 | `/api/v1/chat/completions` |
| 查看所有模型 | `/api/v1/models` |
| Claude 对话 | `/Anthropic/v1/messages` |
| Llama/DeepSeek | `/OnPrem/chat/completions` |
| 文本嵌入 | `/OnPrem/embeddings` |

### 常用模型

| 类型 | 推荐模型 |
|------|----------|
| 通用对话 | `gpt-5`, `gpt-4o`, `Claude-Opus-4.5` |
| 快速响应 | `gpt-5-nano`, `o3-mini`, `Claude-Haiku-4.5` |
| 代码生成 | `StarCoder2-15b`, `DeepSeek-Coder-6.7B` |
| 推理任务 | `o3`, `DeepSeek-R1` |
| 长文本 | `gpt-4-32k`, `Claude-Opus-4.5` |

---

*教程完*

> 📝 有问题或建议？请联系 AMD LLM Gateway 管理员
