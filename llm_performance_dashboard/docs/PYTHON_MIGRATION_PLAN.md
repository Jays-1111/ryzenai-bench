# Python 重构方案 - 端侧应用演进路线

## 📋 目录

1. [当前方案 vs Python 方案对比](#当前方案-vs-python-方案对比)
2. [结论与建议](#结论与建议)
3. [Python 技术方案对比](#python-技术方案对比)
4. [推荐方案：Streamlit](#推荐方案streamlit)
5. [进阶方案：桌面应用](#进阶方案桌面应用)
6. [端侧应用方案](#端侧应用方案)
7. [迁移路线图](#迁移路线图)

---

## 当前方案 vs Python 方案对比

### 当前方案说明

**当前方案是纯前端静态网页，核心优势是：**
- ✅ 双击 `index.html` 即可使用，无需任何服务器
- ✅ 所有数据可视化功能完全离线可用
- ✅ 只有 AI 聊天功能需要网络（调用 API）
- ✅ 如果配置本地 LLM 服务（如 Lemonade/Ollama），AI 也可离线

```
当前方案的两种使用模式：

模式1：纯本地（最简单）
┌─────────────────────────────────────────────────────┐
│  双击 index.html → 浏览器打开                        │
│  ├── 📊 数据展示 → ✅ 完全可用（data.js 内嵌数据）   │
│  ├── 🔍 筛选功能 → ✅ 完全可用                       │
│  ├── 📋 数据表格 → ✅ 完全可用                       │
│  ├── 📥 CSV 导出 → ✅ 完全可用                       │
│  └── 🤖 AI 聊天  → ⚠️ 需要手动输入 API Key           │
│                    或配置本地 LLM 服务              │
└─────────────────────────────────────────────────────┘

模式2：本地 + 本地 LLM（完全离线）
┌─────────────────────────────────────────────────────┐
│  1. 启动本地 LLM 服务（Lemonade/Ollama）            │
│  2. 双击 index.html                                  │
│  3. 选择端点为 "Lemonade" 或 "Ollama"               │
│  4. 所有功能完全离线可用！                           │
└─────────────────────────────────────────────────────┘
```

### 架构对比

| 对比项 | 当前方案 (HTML/JS 纯前端) | Python 方案 (Streamlit/NiceGUI) |
|--------|---------------------------|--------------------------------|
| **运行方式** | 双击 index.html 直接运行 | 需要命令行启动 `streamlit run app.py` |
| **依赖** | 无（浏览器内置 JS 引擎） | 需要 Python 环境 + 依赖包 |
| **数据存储** | data.js 文件（JS 对象） | CSV/Excel/Parquet 文件（pandas） |
| **后端** | 无（可选 Netlify Functions） | 内置 Python 服务器 |
| **部署** | 直接复制文件夹 | 需要打包或部署环境 |

### 功能对比

| 功能 | 当前方案 | Python 方案 | 说明 |
|------|---------|------------|------|
| 📊 **数据可视化** | ✅ 原生 CSS 柱状图 | ✅ plotly/echarts（更丰富） | Python 图表库更强大 |
| 🔍 **数据筛选** | ✅ JS 过滤 | ✅ pandas（更高效） | 大数据量 pandas 更快 |
| 📋 **数据表格** | ✅ 原生 HTML 表格 | ✅ 交互式表格 | 功能相当 |
| 🤖 **AI 对话** | ✅ API 调用 | ✅ API + 本地推理 | Python 可集成本地 LLM |
| 📥 **数据导出** | ✅ CSV | ✅ CSV/Excel/Parquet | Python 格式更多 |
| 🔐 **登录认证** | ✅ 简单密码 | ✅ 可集成完整认证 | 功能相当 |

### 开发效率对比

| 方面 | 当前方案 | Python 方案 |
|------|---------|------------|
| **学习曲线** | 需要 HTML/CSS/JS 知识 | 仅需 Python |
| **代码量** | 多（HTML+CSS+JS分离） | 少（Python 一体化） |
| **调试** | 浏览器开发者工具 | Python IDE（PyCharm/VSCode） |
| **热重载** | 需刷新页面 | Streamlit 自动热重载 |
| **新功能开发** | 需改 3 个文件 | 通常只改 1 个 Python 文件 |

### 部署对比

| 部署方式 | 当前方案 | Python 方案 |
|---------|---------|------------|
| **Web 部署** | ✅ Netlify（免费） | ✅ Streamlit Cloud（免费） |
| **桌面应用** | ❌ 不支持 | ✅ 打包成 exe |
| **离线使用** | ❌ 需要网络（AI） | ✅ 支持（本地模型） |
| **内网部署** | ⚠️ 需配置反向代理 | ✅ 直接运行 |

### 端侧能力对比

| 能力 | 当前方案 | Python 方案 |
|------|---------|------------|
| **本地 AI 推理** | ❌ 无法实现 | ✅ ONNX Runtime |
| **NPU 加速** | ❌ 无法实现 | ✅ DirectML / RyzenAI |
| **GPU 加速** | ❌ 无法实现 | ✅ CUDA / ROCm |
| **打包成应用** | ❌ 仅浏览器 | ✅ PyInstaller / Nuitka |
| **系统集成** | ❌ 浏览器沙箱 | ✅ 完全访问系统资源 |

### 性能对比

| 场景 | 当前方案 | Python 方案 |
|------|---------|------------|
| **小数据量 (<1000 条)** | ✅ 流畅 | ✅ 流畅 |
| **大数据量 (>10000 条)** | ⚠️ 可能卡顿 | ✅ pandas 高效处理 |
| **复杂计算** | ⚠️ JS 性能有限 | ✅ numpy/pandas 快 |
| **AI 推理** | ⚠️ 依赖网络延迟 | ✅ 本地推理无延迟 |

---

## 结论与建议

### 🤔 是否应该重构为 Python？

**短期（当前功能）：不需要**
- 当前 HTML/JS 方案已经能满足需求
- 功能完整、运行稳定
- 重构需要时间成本

**长期（如果要做端侧应用）：建议**
- Python 是端侧 AI 应用的最佳选择
- 可以集成本地 NPU 推理
- 可以打包成独立应用分发

### 📋 建议的决策流程

```
你是否需要...

├── 仅 Web 展示数据？
│   └── ✅ 保持当前方案，无需重构
│
├── 添加更多复杂图表？
│   └── 🔄 可考虑 Python（plotly/echarts 更强大）
│
├── 打包成桌面应用？
│   └── ✅ 必须重构为 Python
│
├── 支持离线 AI 推理？
│   └── ✅ 必须重构为 Python（ONNX Runtime）
│
└── 集成 NPU/GPU 加速？
    └── ✅ 必须重构为 Python（DirectML/CUDA）
```

### 📌 我的建议

1. **如果只是用于数据展示** → 保持当前方案
2. **如果要做端侧应用** → 分阶段重构：
   - 第一阶段：Streamlit 快速原型（1-2 周）
   - 第二阶段：NiceGUI 桌面应用（2-4 周）
   - 第三阶段：NPU 推理集成（4-8 周）

---

## Python 技术方案对比

---

## 技术方案对比

### 方案一：Streamlit（推荐入门）

**优点：**
- 🚀 最快上手，几行代码实现 Web 应用
- 📊 内置丰富的图表组件（基于 plotly）
- 🔄 自动响应式更新
- ☁️ 可部署到 Streamlit Cloud（免费）

**缺点：**
- ⚠️ 定制化能力有限
- ⚠️ 不适合复杂交互逻辑
- ⚠️ 打包成桌面应用较麻烦

**适用场景：** 快速原型、数据展示、内部工具

---

### 方案二：Gradio

**优点：**
- 🤖 专为 AI/ML 应用设计
- 🎨 内置漂亮的 UI 组件
- 📡 支持 API 端点自动生成
- 🔗 与 Hugging Face 深度集成

**缺点：**
- ⚠️ 定制化能力有限
- ⚠️ 主要面向模型演示场景

**适用场景：** AI 模型演示、LLM 交互界面

---

### 方案三：NiceGUI

**优点：**
- 🎨 现代化 UI（基于 Vue.js + Quasar）
- 🖥️ 支持原生桌面应用打包
- 📊 丰富的图表和组件
- 🔌 完整的事件系统

**缺点：**
- ⚠️ 社区相对较小
- ⚠️ 学习曲线稍陡

**适用场景：** 需要同时支持 Web 和桌面的应用

---

### 方案四：PyQt / PySide6

**优点：**
- 🖥️ 原生桌面应用体验
- 🎨 高度可定制
- 📦 成熟的打包方案
- 🔧 支持系统级功能

**缺点：**
- ⚠️ 学习曲线陡峭
- ⚠️ 代码量大
- ⚠️ 不支持 Web 部署

**适用场景：** 专业桌面应用

---

### 方案五：Flet

**优点：**
- 🔥 Flutter 风格的 UI（现代化）
- 📱 支持 Web + 桌面 + 移动端
- 🐍 纯 Python 开发
- 🚀 热重载

**缺点：**
- ⚠️ 相对较新，生态不够成熟
- ⚠️ 复杂图表需要额外集成

**适用场景：** 跨平台应用（含移动端）

---

## 推荐方案：Streamlit

### 为什么选择 Streamlit？

1. **快速验证** - 几天内完成迁移，验证 Python 方案可行性
2. **零前端代码** - 纯 Python，团队学习成本低
3. **部署简单** - Streamlit Cloud 一键部署
4. **可演进** - 验证后可逐步迁移到桌面应用

### 示例代码结构

```python
# app.py
import streamlit as st
import pandas as pd
import plotly.express as px

# 页面配置
st.set_page_config(
    page_title="AMD Ryzen AI LLM 性能仪表盘",
    page_icon="🚀",
    layout="wide"
)

# 数据加载
@st.cache_data
def load_data():
    # 从 Excel 加载数据（或 data.js 转换）
    npu_df = pd.read_excel("OGA_Test-NPU.xlsx")
    hybrid_df = pd.read_excel("OGA_Test-Hybrid.xlsx")
    return pd.concat([npu_df, hybrid_df])

data = load_data()

# 侧边栏筛选
st.sidebar.header("📊 数据筛选")
mode = st.sidebar.multiselect("运行模式", ["NPU", "Hybrid"], default=["NPU", "Hybrid"])
platform = st.sidebar.selectbox("平台", data["Platform"].unique())
models = st.sidebar.multiselect("模型", data["Model"].unique())

# 筛选数据
filtered = data[data["Mode"].isin(mode)]
if platform:
    filtered = filtered[filtered["Platform"] == platform]
if models:
    filtered = filtered[filtered["Model"].isin(models)]

# 概览卡片
col1, col2, col3, col4 = st.columns(4)
col1.metric("测试模型数", len(filtered["Model"].unique()))
col2.metric("平均 Token 速度", f"{filtered['TokenSpeed'].mean():.2f} t/s")
col3.metric("平均 TTFT", f"{filtered['TTFT'].mean():.2f} s")
col4.metric("平均内存", f"{filtered['Memory'].mean():.2f} GB")

# 图表
st.subheader("⚡ Token 生成速度对比")
fig = px.bar(filtered, x="Model", y="TokenSpeed", color="Mode")
st.plotly_chart(fig, use_container_width=True)

# AI 聊天
st.subheader("🤖 AI 数据助手")
user_input = st.text_input("问我关于性能数据的问题...")
if user_input:
    # 调用 LLM API
    response = call_llm_api(user_input, filtered.to_json())
    st.write(response)

# 数据表格
st.subheader("📋 详细数据")
st.dataframe(filtered, use_container_width=True)
```

### 运行方式

```bash
# 安装依赖
pip install streamlit pandas plotly openpyxl

# 运行
streamlit run app.py

# 部署到 Streamlit Cloud
# 1. 推送到 GitHub
# 2. 在 share.streamlit.io 连接仓库
# 3. 一键部署
```

---

## 进阶方案：桌面应用

### NiceGUI 方案（推荐）

```python
# desktop_app.py
from nicegui import ui, app
import pandas as pd
import plotly.express as px

# 数据加载
data = pd.read_csv("performance_data.csv")

# 主页面
@ui.page('/')
def main():
    with ui.header():
        ui.label('AMD Ryzen AI LLM 性能仪表盘').classes('text-h4')
    
    with ui.row():
        # 筛选面板
        with ui.card().classes('w-64'):
            ui.label('数据筛选').classes('text-h6')
            mode = ui.select(['NPU', 'Hybrid'], multiple=True, label='模式')
            platform = ui.select(data['Platform'].unique().tolist(), label='平台')
        
        # 图表区域
        with ui.card().classes('flex-grow'):
            fig = px.bar(data, x='Model', y='TokenSpeed', color='Mode')
            ui.plotly(fig)
    
    # 数据表格
    with ui.card():
        ui.table(data.to_dict('records'))

# 启动
if __name__ == '__main__':
    ui.run(native=True, title='AMD LLM 性能仪表盘')  # native=True 启用桌面模式
```

### 打包成 exe

```bash
# 使用 PyInstaller
pip install pyinstaller
pyinstaller --onefile --windowed desktop_app.py

# 或使用 Nuitka（更好的性能）
pip install nuitka
python -m nuitka --standalone --onefile desktop_app.py
```

---

## 端侧应用方案

### 什么是"端侧应用"？

端侧应用指在本地设备（PC/笔记本/边缘设备）运行的应用，特点是：
- 无需联网（离线可用）
- 数据本地处理
- 可集成本地 AI 推理（NPU/GPU）

### 端侧应用架构

```
┌─────────────────────────────────────────────────────────────────────┐
│                        端侧应用 (Python)                             │
├─────────────────────────────────────────────────────────────────────┤
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────────┐  │
│  │   UI 层         │  │   业务逻辑层     │  │   本地 AI 推理层     │  │
│  │  (NiceGUI/Flet) │  │  (pandas/numpy) │  │  (ONNX Runtime)    │  │
│  └────────┬────────┘  └────────┬────────┘  └──────────┬──────────┘  │
│           │                    │                      │             │
│           └────────────────────┼──────────────────────┘             │
│                                │                                     │
│  ┌─────────────────────────────┴─────────────────────────────────┐  │
│  │                        数据层                                  │  │
│  │   SQLite / DuckDB / Parquet 文件                              │  │
│  └───────────────────────────────────────────────────────────────┘  │
├─────────────────────────────────────────────────────────────────────┤
│                        硬件抽象层                                    │
│  ┌───────────────┐  ┌───────────────┐  ┌───────────────┐           │
│  │   NPU         │  │   GPU         │  │   CPU         │           │
│  │ (DirectML/    │  │ (CUDA/ROCm)   │  │ (AVX2/AVX512) │           │
│  │  RyzenAI)     │  │               │  │               │           │
│  └───────────────┘  └───────────────┘  └───────────────┘           │
└─────────────────────────────────────────────────────────────────────┘
```

### 本地 AI 推理集成

```python
# local_ai.py
import onnxruntime as ort
from transformers import AutoTokenizer

class LocalLLM:
    def __init__(self, model_path: str):
        # 使用 DirectML 执行提供程序（支持 NPU）
        providers = ['DmlExecutionProvider', 'CPUExecutionProvider']
        self.session = ort.InferenceSession(model_path, providers=providers)
        self.tokenizer = AutoTokenizer.from_pretrained(model_path)
    
    def generate(self, prompt: str, max_tokens: int = 100) -> str:
        inputs = self.tokenizer(prompt, return_tensors="np")
        outputs = self.session.run(None, dict(inputs))
        return self.tokenizer.decode(outputs[0])

# 使用示例
llm = LocalLLM("models/Qwen2.5-0.5B-Instruct/model.onnx")
response = llm.generate("分析 Qwen2.5-7B 的性能数据...")
```

### 端侧应用打包方案

| 方案 | 优点 | 缺点 | 适用场景 |
|------|------|------|----------|
| **PyInstaller** | 简单易用 | 包体积大 | 快速分发 |
| **Nuitka** | 编译为原生代码，更快 | 编译时间长 | 生产环境 |
| **cx_Freeze** | 跨平台支持好 | 配置复杂 | 多平台分发 |
| **Briefcase (BeeWare)** | 支持移动端 | 生态较小 | 移动应用 |

### 推荐的端侧打包流程

```bash
# 1. 创建虚拟环境
python -m venv .venv
.venv\Scripts\activate

# 2. 安装依赖
pip install nicegui pandas plotly onnxruntime-directml

# 3. 使用 Nuitka 打包
pip install nuitka
python -m nuitka --standalone --enable-plugin=nicegui \
    --include-data-dir=models=models \
    --include-data-dir=data=data \
    --output-dir=dist \
    app.py

# 4. 输出
# dist/app.exe (Windows)
# dist/app (Linux/macOS)
```

---

## 代码重构策略

### 第一阶段：Web 应用迁移（1-2 周）

```
当前: HTML/JS/Netlify
      ↓
目标: Streamlit + FastAPI

文件映射:
├── app.js          → streamlit_app.py (UI + 逻辑)
├── data.js         → data/performance.parquet (数据)
├── netlify/chat.js → api/llm_service.py (API 服务)
```

### 第二阶段：桌面应用（1-2 周）

```
目标: NiceGUI + 本地数据

新增:
├── desktop/
│   ├── main.py       # 桌面应用入口
│   ├── ui/           # UI 组件
│   │   ├── dashboard.py
│   │   ├── charts.py
│   │   └── chat.py
│   ├── core/         # 业务逻辑
│   │   ├── data_service.py
│   │   └── llm_service.py
│   └── models/       # 本地 LLM 模型
```

### 第三阶段：NPU 推理集成（2-4 周）

```
目标: 本地 NPU 推理 + ONNX Runtime

新增:
├── inference/
│   ├── onnx_runtime.py   # ONNX 推理封装
│   ├── model_loader.py   # 模型加载器
│   └── quantization.py   # 量化工具
```

---

## 迁移路线图

```
                    2026 Q1                          2026 Q2
        ┌───────────────────────────────┐  ┌───────────────────────────────┐
Week 1  │ Streamlit 原型                │  │ 本地 AI 推理集成              │
Week 2  │ 数据层迁移 (pandas)           │  │ NPU 优化                      │
Week 3  │ AI 服务迁移                   │  │ 打包分发                      │
Week 4  │ 部署测试                      │  │ 用户测试                      │
        └───────────────────────────────┘  └───────────────────────────────┘
               ↓                                     ↓
        ┌─────────────────┐              ┌─────────────────────────┐
        │ Streamlit Web   │              │ 端侧应用 (exe/app)      │
        │ 应用上线        │              │ 支持离线 + 本地 AI     │
        └─────────────────┘              └─────────────────────────┘
```

---

## 总结

### 推荐的演进路径

1. **短期（1个月）**：Streamlit 快速重构，验证 Python 方案
2. **中期（2-3个月）**：NiceGUI 桌面应用，支持打包分发
3. **长期（3-6个月）**：集成本地 NPU 推理，实现端侧智能

### 关键决策点

| 需求 | 推荐方案 |
|------|----------|
| 快速原型/验证 | Streamlit |
| 生产级 Web 应用 | FastAPI + React 或 Streamlit |
| 桌面应用 | NiceGUI 或 PyQt6 |
| 跨平台（含移动端） | Flet |
| 端侧 AI 推理 | ONNX Runtime + DirectML |

### 资源链接

- [Streamlit 文档](https://docs.streamlit.io/)
- [NiceGUI 文档](https://nicegui.io/documentation)
- [Flet 文档](https://flet.dev/docs/)
- [PyQt6 教程](https://www.pythonguis.com/pyqt6/)
- [ONNX Runtime DirectML](https://onnxruntime.ai/docs/execution-providers/DirectML-ExecutionProvider.html)
- [AMD Ryzen AI 开发者文档](https://ryzenai.docs.amd.com/)
