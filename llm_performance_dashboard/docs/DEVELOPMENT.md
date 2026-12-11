# 开发指南

## 环境要求

### 浏览器支持
- Chrome 80+
- Firefox 75+
- Safari 13+
- Edge 80+

### 数据转换工具
- Python 3.8+
- pandas库
- openpyxl库（读取Excel）

## 开发环境设置

### 1. 克隆项目
```bash
git clone <repository-url>
cd llm_performance_dashboard
```

### 2. 安装Python依赖（仅数据转换需要）
```bash
pip install pandas openpyxl
```

### 3. 启动本地服务器（可选）
```bash
# Python 3
python -m http.server 8000

# 访问 http://localhost:8000
```

## 项目结构

```
llm_performance_dashboard/
├── index.html              # 主页面 - HTML结构
├── styles.css              # 样式 - CSS样式定义
├── app.js                  # 逻辑 - JavaScript应用代码
├── data.js                 # 数据 - 性能测试数据
├── convert_excel_to_js.py  # 工具 - Excel转JS脚本
├── README.md               # 文档 - 项目说明
├── CHANGELOG.md            # 文档 - 更新日志
└── docs/                   # 文档 - 详细文档目录
    ├── ARCHITECTURE.md     # 架构说明
    ├── DEVELOPMENT.md      # 开发指南（本文件）
    └── DATA_FORMAT.md      # 数据格式说明
```

## 开发工作流

### 修改UI
1. 编辑 `index.html` 修改页面结构
2. 编辑 `styles.css` 修改样式
3. 刷新浏览器查看效果

### 修改逻辑
1. 编辑 `app.js` 修改应用逻辑
2. 使用浏览器开发者工具调试
3. 检查控制台是否有错误

### 更新数据
1. 将新的Excel文件放在上级目录
2. 运行 `python convert_excel_to_js.py`
3. 刷新浏览器查看新数据

## 核心代码说明

### app.js 主要函数

```javascript
// 初始化
initializeApp()           // 应用初始化入口
loadNPUData()             // 加载数据
initializeFilters()       // 初始化筛选器
initChartConfigSelectors() // 初始化图表配置选择器

// 数据处理
getFilteredData(filters)   // 根据筛选条件过滤数据
getUniqueModels()          // 获取唯一模型列表
getUniquePlatforms()       // 获取唯一平台列表
getUniqueVersions()        // 获取唯一版本列表

// UI更新
updateDashboard()          // 更新整个仪表盘
updateOverviewCards(data)  // 更新概览卡片
updateCharts(data)         // 更新所有图表
updateTable(data)          // 更新数据表格

// 图表渲染
renderBarChart(containerId, data, metric, unit, higherBetter)
renderAccuracyChart(containerId, data)

// 用户交互
applyFilters()             // 应用筛选
resetFilters()             // 重置筛选
filterTable(searchTerm)    // 表格搜索
exportToCSV()              // 导出CSV
compareModels()            // 模型对比
```

### 图表配置对象

```javascript
let chartConfig = {
    prompt: 128,           // Prompt长度
    output: 128,           // Output长度
    platform: 'Strix Point' // 平台
};
```

当用户更改任意配置时，图表会自动重新渲染：
```javascript
// 平台选择器变化
platformSelect.addEventListener('change', function() {
    chartConfig.platform = this.value;
    updateDashboard();
});
```

### 数据筛选逻辑

```javascript
function updateCharts(data) {
    // 筛选特定配置的数据
    const configData = data.filter(d => 
        d.prompt === chartConfig.prompt && 
        d.output === chartConfig.output && 
        d.platform === chartConfig.platform
    );
    
    // 每条记录对应一个模型
    const chartData = configData.map(d => ({
        model: d.model,
        avgSpeed: d.tokenSpeed,
        avgTTFT: d.ttft,
        avgE2E: d.e2e,
        avgMemory: d.memory,
        accuracy: d.accuracy || 0
    }));
    
    // 渲染图表...
}
```

## 添加新功能

### 添加新图表
1. 在 `index.html` 中添加图表容器：
```html
<div class="chart-box">
    <h3>📊 新图表标题</h3>
    <div id="newChart" class="chart-container"></div>
</div>
```

2. 在 `app.js` 的 `updateCharts()` 中添加渲染调用：
```javascript
renderBarChart('newChart', chartData, 'newMetric', 'unit', true);
```

### 添加新筛选条件
1. 在 `index.html` 添加筛选器UI
2. 在 `currentFilters` 对象中添加新字段
3. 在 `getFilteredData()` 中添加过滤逻辑
4. 在 `applyFilters()` 中读取新筛选器的值

### 添加新性能指标
1. 在Excel数据源中添加新列
2. 修改 `convert_excel_to_js.py` 读取新列
3. 更新数据对象结构
4. 在UI中显示新指标

## 调试技巧

### 查看数据
```javascript
// 在浏览器控制台中
console.log(LLM_DATA.npuData);
console.log(getFilteredData(currentFilters));
```

### 检查图表配置
```javascript
console.log(chartConfig);
```

### 查看筛选状态
```javascript
console.log(currentFilters);
```

## 代码规范

### JavaScript
- 使用ES6+语法
- 函数采用camelCase命名
- 常量使用UPPER_SNAKE_CASE
- 适当添加注释

### CSS
- 使用CSS变量管理颜色
- 类名采用kebab-case
- 响应式设计使用媒体查询

### HTML
- 语义化标签
- 适当的id和class命名
- 注释分隔各个区域

## 本地测试 AI 聊天功能

### 概述

AI 数据助手支持两种运行模式：
- **本地模式**：直接调用 AMD LLM API，需要手动配置 API Key
- **部署模式**：通过 Netlify Functions 代理调用，使用环境变量中的 API Key

系统会自动检测运行环境来选择模式：
- `file://` 协议或 `localhost` → 本地模式
- Netlify 域名 → 部署模式

### 本地测试步骤

1. **打开页面**
   ```bash
   # 方法1: 直接双击打开
   start llm_performance_dashboard/index.html
   
   # 方法2: 使用本地服务器（推荐，可避免部分 CORS 问题）
   cd llm_performance_dashboard
   python -m http.server 8000
   # 访问 http://localhost:8000
   ```

2. **登录系统**
   - 使用正确的用户名和密码登录

3. **配置 API Key**
   - 滚动到 "🤖 AI 数据助手" 区域
   - 点击 "🔑 API 配置" 旁边的 "展开" 按钮
   - 在输入框中输入 AMD API Key
   - 点击 "保存" 按钮
   - 状态会显示 "🟢 本地模式 - API Key 已配置"

4. **测试聊天功能**
   - 在聊天输入框中输入问题
   - 例如："哪个模型的Token速度最快？"

### API 配置代码说明

```javascript
// API 配置对象
const API_CONFIG = {
    AMD_API_URL: 'https://llm-api.amd.com/OnPrem/chat/completions',
    NETLIFY_FUNCTION_URL: '/.netlify/functions/chat',
    localApiKey: null,    // localStorage 中保存的 API Key
    isLocalMode: false    // 是否为本地模式
};

// 运行模式检测
function detectRunMode() {
    const isLocalFile = window.location.protocol === 'file:';
    const isLocalhost = window.location.hostname === 'localhost' || 
                        window.location.hostname === '127.0.0.1';
    API_CONFIG.isLocalMode = isLocalFile || isLocalhost;
}
```

### API Key 存储

- API Key 存储在浏览器的 `localStorage` 中
- 键名：`amd_api_key`
- 刷新页面后会自动恢复
- 点击 "清除" 按钮可以删除保存的 Key

### 注意事项

1. **CORS 限制**
   - 本地直接打开 HTML 文件时，浏览器可能会阻止跨域请求
   - 解决方案：
     - 使用本地 HTTP 服务器启动
     - 或使用浏览器扩展禁用 CORS（仅开发时）
     - 或部署到 Netlify 后测试

2. **推理模型响应格式**
   - AMD API 使用推理模型，响应在 `reasoning` 字段而非 `content`
   - 代码已自动处理：`message?.content || message?.reasoning`

3. **安全提醒**
   - 不要将 API Key 提交到代码仓库
   - 生产环境应使用 Netlify 环境变量

## 测试检查清单

- [ ] 页面正常加载，无控制台错误
- [ ] 图表配置选择器正常工作
- [ ] 图表数据与表格数据一致
- [ ] 筛选功能正常
- [ ] 搜索功能正常
- [ ] CSV导出正常
- [ ] 模型对比功能正常
- [ ] 响应式布局在移动端正常显示
- [ ] AI 聊天功能（本地模式）正常工作
- [ ] API Key 保存和恢复正常
