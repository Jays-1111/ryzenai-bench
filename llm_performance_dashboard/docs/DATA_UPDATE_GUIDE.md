# 数据更新指南

## 目录
1. [当前数据更新方案](#当前数据更新方案)
2. [推荐的改进方案](#推荐的改进方案)
3. [前端上传Excel功能实现](#前端上传excel功能实现)
4. [Excel格式规范](#excel格式规范)

---

## 当前数据更新方案

### 步骤

1. **更新Excel文件**
   - 修改 `OGA_Test-NPU.xlsx` 或添加新的Excel文件
   - 确保遵循现有的横向多版本布局格式

2. **运行转换脚本**
   ```bash
   python llm_performance_dashboard/convert_excel_to_js_v2.py
   ```

3. **刷新浏览器**
   - 打开/刷新 `index.html` 即可看到更新后的数据

### 优点
- 简单直接，无需额外配置
- 数据直接嵌入JavaScript，加载快速

### 缺点
- 需要手动运行脚本
- 需要Python环境
- 每次更新需要重新生成文件

---

## 推荐的改进方案

### 方案A：标准化Excel格式 + 脚本自动化

**改进点**：将Excel改为标准化的纵向格式，便于维护和解析。

#### 推荐的Excel新格式

| Model | Version | Platform | Mode | Prompt | Output | TTFT | TokenSpeed | E2E | Memory |
|-------|---------|----------|------|--------|--------|------|------------|-----|--------|
| Qwen2.5-7B-Instruct-onnx-ryzenai-npu | 1.6 | Strix Point | NPU | 128 | 128 | 0.25 | 24.54 | 5.42 | 3.43 |
| Qwen2.5-7B-Instruct-onnx-ryzenai-npu | 1.6 | Strix Point | NPU | 512 | 128 | 0.44 | 24.55 | 5.62 | 3.98 |

**优势**：
- 数据更易于添加和维护
- 解析逻辑更简单可靠
- 支持任意版本数量
- 便于数据验证和审计

### 方案B：JSON配置文件

直接使用JSON作为数据源，完全绕过Excel转换。

```json
{
  "npuData": [
    {
      "model": "Qwen2.5-7B-Instruct-onnx-ryzenai-npu",
      "version": "1.6",
      "platform": "Strix Point",
      ...
    }
  ]
}
```

---

## 前端上传Excel功能实现

### 架构概述

```
┌─────────────────────────────────────────────────────────────┐
│                    用户浏览器                                │
├─────────────────────────────────────────────────────────────┤
│  Excel文件 → [上传按钮] → SheetJS解析 → 数据展示             │
└─────────────────────────────────────────────────────────────┘
```

### 实现要求

#### 1. 添加依赖库

在 `index.html` 中添加 SheetJS (xlsx) 库：

```html
<script src="https://cdn.sheetjs.com/xlsx-0.20.0/package/dist/xlsx.full.min.js"></script>
```

#### 2. 添加上传UI组件

在 `index.html` 的 header 区域添加：

```html
<div class="upload-section">
    <input type="file" id="excel-upload" accept=".xlsx,.xls" style="display:none">
    <button onclick="document.getElementById('excel-upload').click()" class="upload-btn">
        📤 上传Excel
    </button>
    <span id="upload-status"></span>
</div>
```

#### 3. JavaScript解析逻辑

在 `app.js` 中添加：

```javascript
// Excel上传处理
document.getElementById('excel-upload').addEventListener('change', handleExcelUpload);

async function handleExcelUpload(event) {
    const file = event.target.files[0];
    if (!file) return;
    
    const statusEl = document.getElementById('upload-status');
    statusEl.textContent = '正在解析...';
    
    try {
        const data = await parseExcelFile(file);
        // 合并或替换现有数据
        LLM_DATA.npuData = data;
        // 重新渲染
        updateAllFilters();
        updateCharts();
        statusEl.textContent = `✓ 已加载 ${data.length} 条记录`;
    } catch (error) {
        statusEl.textContent = `✗ 解析失败: ${error.message}`;
    }
}

function parseExcelFile(file) {
    return new Promise((resolve, reject) => {
        const reader = new FileReader();
        reader.onload = (e) => {
            try {
                const workbook = XLSX.read(e.target.result, { type: 'binary' });
                const data = parseWorkbook(workbook);
                resolve(data);
            } catch (err) {
                reject(err);
            }
        };
        reader.onerror = () => reject(new Error('文件读取失败'));
        reader.readAsBinaryString(file);
    });
}

function parseWorkbook(workbook) {
    const allData = [];
    
    workbook.SheetNames.forEach(sheetName => {
        if (sheetName === 'Info') return;
        
        const sheet = workbook.Sheets[sheetName];
        const jsonData = XLSX.utils.sheet_to_json(sheet, { header: 1 });
        
        // 检测版本块并解析数据
        const sheetData = parseSheetData(jsonData, sheetName);
        allData.push(...sheetData);
    });
    
    return allData;
}

function parseSheetData(rows, sheetName) {
    const data = [];
    // ... 实现与Python脚本类似的解析逻辑
    return data;
}
```

### Excel格式要求（当前横向格式兼容）

如果保持当前Excel格式，前端解析器需要处理：

1. **版本块检测**：扫描第一行寻找 "Version:" 或 "RyzenAI-1.x" 标记
2. **平台块检测**：每列扫描 "Platform:" 标记
3. **数据列映射**：每个版本块占用连续6列

### Excel格式要求（推荐的标准化格式）

如果使用标准化格式，只需单个Sheet：

| 列名 | 必填 | 说明 |
|------|------|------|
| Model | ✓ | 模型完整名称 |
| Version | ✓ | 版本号 (1.5, 1.6, 1.7) |
| Platform | ✓ | 平台名称 |
| Mode | ✓ | NPU 或 Hybrid |
| Prompt | ✓ | 输入token数 |
| Output | ✓ | 输出token数 |
| TTFT | ✓ | 首token时间(秒) |
| TokenSpeed | ✓ | 生成速度(token/s) |
| E2E | ✓ | 端到端时间(秒) |
| Memory | ✓ | 峰值内存(GB) |

标准格式解析代码示例：

```javascript
function parseStandardFormat(rows) {
    const headers = rows[0];
    const data = [];
    
    for (let i = 1; i < rows.length; i++) {
        const row = rows[i];
        if (!row[0]) continue; // 跳过空行
        
        data.push({
            model: row[0],
            version: String(row[1]),
            platform: row[2],
            mode: row[3] || 'NPU',
            prompt: parseInt(row[4]),
            output: parseInt(row[5]),
            ttft: parseFloat(row[6]),
            tokenSpeed: parseFloat(row[7]),
            e2e: parseFloat(row[8]),
            memory: parseFloat(row[9])
        });
    }
    
    return data;
}
```

---

## 完整实现建议

### 短期方案（保持现有流程）

1. 使用 `convert_excel_to_js_v2.py` 转换数据
2. 每次Excel更新后手动运行脚本

### 中期方案（添加前端上传）

1. 添加SheetJS依赖
2. 实现前端解析逻辑
3. **重要**：需要将Excel格式标准化，否则前端解析复杂度高

### 长期方案（完整数据管理）

1. 标准化Excel格式（纵向表格）
2. 添加数据持久化（LocalStorage 或后端API）
3. 支持数据导入/导出
4. 数据版本控制和历史记录

---

## 快速开始：标准化Excel模板

创建新Excel文件 `performance_data_template.xlsx`，包含以下结构：

```
Sheet: NPU_Performance
┌────────────────────────────────┬─────────┬─────────────┬──────┬────────┬────────┬──────┬────────────┬───────┬────────┐
│ Model                          │ Version │ Platform    │ Mode │ Prompt │ Output │ TTFT │ TokenSpeed │ E2E   │ Memory │
├────────────────────────────────┼─────────┼─────────────┼──────┼────────┼────────┼──────┼────────────┼───────┼────────┤
│ Qwen2.5-7B-Instruct-onnx-npu   │ 1.6     │ Strix Point │ NPU  │ 128    │ 128    │ 0.25 │ 24.54      │ 5.42  │ 3.43   │
│ Qwen2.5-7B-Instruct-onnx-npu   │ 1.6     │ Strix Point │ NPU  │ 512    │ 128    │ 0.44 │ 24.55      │ 5.62  │ 3.98   │
└────────────────────────────────┴─────────┴─────────────┴──────┴────────┴────────┴──────┴────────────┴───────┴────────┘
```

使用此格式可大幅简化数据管理和解析逻辑。
