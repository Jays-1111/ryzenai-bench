# 数据格式说明

## 数据来源

性能测试数据来源于AMD Ryzen AI平台的OGA (ONNX GenAI) Test工具测试结果。

## Excel数据源格式

### 文件位置
```
../OGA_Test-NPU.xlsx
```

### 工作表结构

Excel文件按平台分为多个工作表：
- `Strix Point` - Strix Point平台数据
- `Strix Halo` - Strix Halo平台数据
- `Krackan` - Krackan平台数据

### 列定义

| 列名 | 说明 | 数据类型 | 示例 |
|------|------|----------|------|
| Model Name | 模型名称 | 字符串 | Qwen-2.5_1.5B_Instruct-onnx-ryzenai-npu |
| Prompt | 输入Prompt的token数量 | 整数 | 128, 256, 512, 1024, 2048 |
| Output | 输出Output的token数量 | 整数 | 128, 256, 512, 1024, 2048 |
| TTFT (s) | Time To First Token，首Token时间 | 浮点数 | 0.15 |
| Token/s | Token生成速度 | 浮点数 | 21.15 |
| E2E (s) | End-to-End，端到端总时间 | 浮点数 | 6.16 |
| Memory (GB) | 内存占用 | 浮点数 | 3.73 |
| RyzenAI Version | RyzenAI软件版本 | 字符串 | 1.6, 1.7 |

## JavaScript数据格式

### data.js 结构

```javascript
const LLM_DATA = {
    npuData: [
        {
            model: "Qwen-2.5_1.5B_Instruct-onnx-ryzenai-npu",
            mode: "NPU",
            platform: "Strix Point",
            version: "1.6",
            prompt: 128,
            output: 128,
            ttft: 0.15,
            tokenSpeed: 21.15,
            e2e: 6.16,
            memory: 3.73,
            accuracy: 0
        },
        // ... 更多数据记录
    ]
};
```

### 字段说明

| 字段 | 类型 | 说明 |
|------|------|------|
| model | string | 模型完整名称 |
| mode | string | 运行模式，固定为"NPU" |
| platform | string | 硬件平台名称 |
| version | string | RyzenAI版本号 |
| prompt | number | Prompt长度（整数） |
| output | number | Output长度（整数） |
| ttft | number | 首Token时间（秒） |
| tokenSpeed | number | Token生成速度（tokens/s） |
| e2e | number | 端到端时间（秒） |
| memory | number | 内存占用（GB） |
| accuracy | number | MMLU准确率（0-1，目前未使用） |

## 数据转换脚本

### convert_excel_to_js.py

```python
import pandas as pd
import os
import json

# 读取Excel文件
excel_file = '../OGA_Test-NPU.xlsx'
xl = pd.ExcelFile(excel_file)

all_data = []

# 遍历每个工作表（平台）
for sheet_name in xl.sheet_names:
    df = pd.read_excel(xl, sheet_name=sheet_name)
    platform = sheet_name
    
    for _, row in df.iterrows():
        record = {
            'model': row['Model Name'],
            'mode': 'NPU',
            'platform': platform,
            'version': str(row['RyzenAI Version']),
            'prompt': int(row['Prompt']),
            'output': int(row['Output']),
            'ttft': float(row['TTFT (s)']),
            'tokenSpeed': float(row['Token/s']),
            'e2e': float(row['E2E (s)']),
            'memory': float(row['Memory (GB)']),
            'accuracy': 0
        }
        all_data.append(record)

# 生成JavaScript文件
js_content = f"const LLM_DATA = {{\n    npuData: {json.dumps(all_data, indent=8)}\n}};"

with open('data.js', 'w', encoding='utf-8') as f:
    f.write(js_content)
```

## 数据校验

### 必填字段检查
- model: 不能为空
- platform: 必须是有效平台名称
- version: 必须是有效版本号
- prompt/output: 必须是正整数
- ttft/tokenSpeed/e2e/memory: 必须是正数

### 数据范围参考

| 字段 | 典型范围 |
|------|----------|
| prompt | 128-2048 |
| output | 128-2048 |
| ttft | 0.1-5.0 秒 |
| tokenSpeed | 5-30 tokens/s |
| e2e | 5-120 秒 |
| memory | 2-15 GB |

## 支持的平台

| 平台 | 说明 |
|------|------|
| Strix Point | AMD Ryzen AI 300系列 |
| Strix Halo | AMD Ryzen AI高性能版本 |
| Krackan | AMD Ryzen AI Krackan架构 |

## 支持的版本

| 版本 | 说明 |
|------|------|
| 1.6 | RyzenAI 1.6版本 |
| 1.7 | RyzenAI 1.7版本 |

## 模型命名规范

模型名称通常包含以下信息：
```
{模型系列}-{参数量}-{变体}-onnx-ryzenai-npu

示例：
- Qwen-2.5_1.5B_Instruct-onnx-ryzenai-npu
- Llama-2-7b-chat-hf-onnx-ryzenai-npu
- DeepSeek-R1-Distill-Llama-8B-onnx-ryzenai-npu
```

## 更新数据

1. 将新的Excel文件放在项目上级目录
2. 确保工作表名称与平台名称一致
3. 确保列名与预期格式匹配
4. 运行转换脚本：
   ```bash
   cd llm_performance_dashboard
   python convert_excel_to_js.py
   ```
5. 刷新浏览器查看新数据
