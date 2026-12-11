// AMD Ryzen AI LLM 性能测试数据可视化仪表盘 - NPU + Hybrid 版本

// API 配置
const API_CONFIG = {
    // 本地代理服务器地址（用于绕过 CORS 限制）
    // 动态计算：使用当前页面的 hostname，支持局域网访问
    LOCAL_PROXY_URL: (() => {
        const host = window.location.hostname;
        // 根据静态服务端口计算代理端口（静态端口 + 808）
        // 例如：静态 8080 -> 代理 8888，静态 8082 -> 代理 8890
        const staticPort = parseInt(window.location.port) || 8080;
        const proxyPort = staticPort + 808; // 8080 + 808 = 8888
        return `http://${host}:${proxyPort}`;
    })(),
    // 端点配置
    ENDPOINTS: {
        // ===== AMD API 端点 =====
        'amd-openai': {
            name: 'AMD - Azure OpenAI',
            url: 'https://llm-api.amd.com/api/v1/chat/completions',
            format: 'openai',
            needsApiKey: true,
            proxyEndpoint: 'amd-openai',  // 后端代理标识
            category: 'amd'
        },
        'amd-anthropic': {
            name: 'AMD - Anthropic Claude',
            url: 'https://llm-api.amd.com/Anthropic/v1/messages',
            format: 'anthropic',
            needsApiKey: true,
            proxyEndpoint: 'amd-anthropic',
            category: 'amd'
        },
        'amd-onprem': {
            name: 'AMD - On-Prem',
            url: 'https://llm-api.amd.com/OnPrem/chat/completions',
            format: 'openai',
            needsApiKey: true,
            proxyEndpoint: 'amd-onprem',
            category: 'amd'
        },
        
        // ===== 第三方 API 端点 =====
        'openai-official': {
            name: 'OpenAI 官方',
            url: 'https://api.openai.com/v1/chat/completions',
            format: 'openai',
            needsApiKey: true,
            proxyEndpoint: 'openai',
            category: 'thirdparty'
        },
        'minimax': {
            name: 'MiniMax',
            url: 'https://api.minimaxi.com/v1/chat/completions',
            format: 'openai',  // 新版 API 兼容 OpenAI 格式
            needsApiKey: true,
            proxyEndpoint: 'minimax',
            category: 'thirdparty'
        },
        'zhipu': {
            name: '智谱 GLM',
            url: 'https://open.bigmodel.cn/api/paas/v4/chat/completions',
            format: 'openai',
            needsApiKey: true,
            proxyEndpoint: 'zhipu',
            category: 'thirdparty'
        },
        'moonshot': {
            name: '月之暗面 Kimi',
            url: 'https://api.moonshot.cn/v1/chat/completions',
            format: 'openai',
            needsApiKey: true,
            proxyEndpoint: 'moonshot',
            category: 'thirdparty'
        },
        'deepseek': {
            name: 'DeepSeek',
            url: 'https://api.deepseek.com/v1/chat/completions',
            format: 'openai',
            needsApiKey: true,
            proxyEndpoint: 'deepseek',
            category: 'thirdparty'
        },
        'qwen': {
            name: '通义千问',
            url: 'https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions',
            format: 'openai',
            needsApiKey: true,
            proxyEndpoint: 'qwen',
            category: 'thirdparty'
        },
        'siliconflow': {
            name: '硅基流动',
            url: 'https://api.siliconflow.cn/v1/chat/completions',
            format: 'openai',
            needsApiKey: true,
            proxyEndpoint: 'siliconflow',
            category: 'thirdparty'
        },
        
        // ===== 本地服务端点 =====
        'lemonade': {
            name: 'Lemonade (本地 NPU)',
            url: 'http://localhost:8000/v1/chat/completions',
            format: 'openai',
            needsApiKey: false,
            customizable: true,
            category: 'local',
            description: 'AMD ONNX Runtime GenAI 推理服务'
        },
        'llamacpp': {
            name: 'llama.cpp Server',
            url: 'http://localhost:8080/v1/chat/completions',
            format: 'openai',
            needsApiKey: false,
            customizable: true,
            category: 'local',
            description: 'llama.cpp 推理服务'
        },
        'ollama': {
            name: 'Ollama',
            url: 'http://localhost:11434/v1/chat/completions',
            format: 'openai',
            needsApiKey: false,
            customizable: true,
            category: 'local',
            description: 'Ollama 本地推理服务'
        },
        'custom': {
            name: '自定义服务',
            url: 'http://localhost:8000/v1/chat/completions',
            format: 'openai',
            needsApiKey: false,
            customizable: true,
            category: 'local',
            description: '任意 OpenAI 兼容 API'
        }
    },
    NETLIFY_FUNCTION_URL: '/.netlify/functions/chat',
    localApiKey: null,  // 本地存储的 API Key
    isLocalMode: false, // 是否为本地模式
    forceLocalMode: false, // 强制使用本地模式（即使在 Netlify 上）
    selectedEndpoint: 'openai',  // 当前选择的端点
    selectedModel: 'gpt-5',  // 当前选择的模型
    customServiceUrl: null,  // 自定义服务地址
    customServiceModel: null  // 自定义服务模型名
};

// 可用的模型列表 - 按端点分类
const AVAILABLE_MODELS = {
    // ===== AMD API 模型 =====
    'amd-openai': [
        { id: 'gpt-5', name: 'GPT-5', description: '最新 GPT-5 模型' },
        { id: 'gpt-5-mini', name: 'GPT-5 Mini', description: 'GPT-5 轻量版' },
        { id: 'gpt-4o', name: 'GPT-4o', description: 'GPT-4 Omni 多模态' },
        { id: 'gpt-4o-mini', name: 'GPT-4o Mini', description: 'GPT-4o 轻量版' },
        { id: 'o3', name: 'O3', description: 'O3 推理模型' },
        { id: 'o3-mini', name: 'O3 Mini', description: 'O3 轻量版' },
        { id: 'gemini-2.5-pro', name: 'Gemini 2.5 Pro', description: 'Google Gemini' }
    ],
    'amd-anthropic': [
        { id: 'Claude-Sonnet-4', name: 'Claude Sonnet 4', description: 'Claude Sonnet 平衡版' },
        { id: 'Claude-Sonnet-3.7', name: 'Claude Sonnet 3.7', description: 'Claude Sonnet 稳定版' },
        { id: 'Claude-Haiku-4.5', name: 'Claude Haiku 4.5', description: 'Claude 快速版' }
    ],
    'amd-onprem': [
        { id: 'GPT-oss-20B', name: 'GPT-oss-20B', description: '20B 推理模型' },
        { id: 'DeepSeek-R1', name: 'DeepSeek-R1', description: 'DeepSeek 推理模型' },
        { id: 'Llama-4-Maverick-17B', name: 'Llama 4 Maverick 17B', description: 'Llama 4' }
    ],
    
    // ===== 第三方 API 模型 =====
    'openai-official': [
        { id: 'gpt-4o', name: 'GPT-4o', description: '最新多模态模型' },
        { id: 'gpt-4o-mini', name: 'GPT-4o Mini', description: 'GPT-4o 轻量版' },
        { id: 'gpt-4-turbo', name: 'GPT-4 Turbo', description: 'GPT-4 Turbo' },
        { id: 'gpt-3.5-turbo', name: 'GPT-3.5 Turbo', description: '高性价比选择' }
    ],
    'minimax': [
        { id: 'MiniMax-M2.5', name: 'MiniMax-M2.5', description: 'MiniMax 最新代码模型' },
        { id: 'MiniMax-M2.5-highspeed', name: 'MiniMax-M2.5-highspeed', description: '高速版本' },
        { id: 'abab6.5s-chat', name: 'abab6.5s', description: 'MiniMax 主力模型' }
    ],
    'zhipu': [
        { id: 'glm-4-plus', name: 'GLM-4 Plus', description: '智谱最强模型' },
        { id: 'glm-4', name: 'GLM-4', description: '智谱主力模型' },
        { id: 'glm-4-flash', name: 'GLM-4 Flash', description: '智谱快速版' },
        { id: 'glm-3-turbo', name: 'GLM-3 Turbo', description: '智谱经济版' }
    ],
    'moonshot': [
        { id: 'moonshot-v1-128k', name: 'Moonshot 128K', description: '超长上下文' },
        { id: 'moonshot-v1-32k', name: 'Moonshot 32K', description: '长上下文' },
        { id: 'moonshot-v1-8k', name: 'Moonshot 8K', description: '标准版' }
    ],
    'deepseek': [
        { id: 'deepseek-chat', name: 'DeepSeek Chat', description: 'DeepSeek 对话模型' },
        { id: 'deepseek-coder', name: 'DeepSeek Coder', description: 'DeepSeek 代码模型' }
    ],
    'qwen': [
        { id: 'qwen-max', name: 'Qwen Max', description: '通义千问最强版' },
        { id: 'qwen-plus', name: 'Qwen Plus', description: '通义千问增强版' },
        { id: 'qwen-turbo', name: 'Qwen Turbo', description: '通义千问快速版' }
    ],
    'siliconflow': [
        { id: 'deepseek-ai/DeepSeek-V3', name: 'DeepSeek V3', description: 'DeepSeek V3 模型' },
        { id: 'Qwen/Qwen2.5-72B-Instruct', name: 'Qwen2.5 72B', description: 'Qwen 大模型' },
        { id: 'meta-llama/Meta-Llama-3.1-70B-Instruct', name: 'Llama 3.1 70B', description: 'Meta Llama' }
    ],
    
    // ===== 本地服务模型 =====
    // 本地服务模型
    lemonade: [
        { id: 'Qwen2.5-0.5B-Instruct', name: 'Qwen2.5-0.5B', description: '轻量级 Qwen 模型' },
        { id: 'Qwen2.5-1.5B-Instruct', name: 'Qwen2.5-1.5B', description: '小型 Qwen 模型' },
        { id: 'Qwen2.5-3B-Instruct', name: 'Qwen2.5-3B', description: '中型 Qwen 模型' },
        { id: 'Llama-3.2-1B-Instruct', name: 'Llama-3.2-1B', description: 'Llama 3.2 1B' },
        { id: 'Llama-3.2-3B-Instruct', name: 'Llama-3.2-3B', description: 'Llama 3.2 3B' },
        { id: 'Phi-3.5-mini-instruct', name: 'Phi-3.5-mini', description: 'Microsoft Phi' },
        { id: 'custom', name: '自定义模型', description: '手动输入模型名称' }
    ],
    llamacpp: [
        { id: 'llama', name: 'Llama', description: 'Llama 系列模型' },
        { id: 'qwen', name: 'Qwen', description: 'Qwen 系列模型' },
        { id: 'phi', name: 'Phi', description: 'Phi 系列模型' },
        { id: 'mistral', name: 'Mistral', description: 'Mistral 系列模型' },
        { id: 'custom', name: '自定义模型', description: '手动输入模型名称' }
    ],
    ollama: [
        { id: 'qwen2.5:7b', name: 'Qwen2.5 7B', description: 'Qwen2.5 7B 模型' },
        { id: 'qwen2.5:3b', name: 'Qwen2.5 3B', description: 'Qwen2.5 3B 模型' },
        { id: 'llama3.2:3b', name: 'Llama 3.2 3B', description: 'Llama 3.2 3B' },
        { id: 'llama3.2:1b', name: 'Llama 3.2 1B', description: 'Llama 3.2 1B' },
        { id: 'phi3.5:latest', name: 'Phi 3.5', description: 'Microsoft Phi 3.5' },
        { id: 'mistral:latest', name: 'Mistral', description: 'Mistral 模型' },
        { id: 'custom', name: '自定义模型', description: '手动输入模型名称' }
    ],
    custom: [
        { id: 'custom', name: '自定义模型', description: '手动输入模型名称' }
    ]
};

let currentFilters = {
    modes: ['NPU', 'Hybrid'],
    models: [],
    platforms: [],
    versions: [],
    prompts: [],
    outputs: []
};

// 图表配置 - 用于固定prompt/output/platform对比
let chartConfig = {
    prompt: 128,
    output: 128,
    platform: 'Strix Point'
};

let dataLoaded = false;

// 分页配置
const PAGE_SIZE = 100;
let currentPage = 1;
let totalPages = 1;

// 初始化
document.addEventListener('DOMContentLoaded', function() {
    initializeApp();
});

function initializeApp() {
    loadData();
    bindEvents();
    initApiConfig();
}

// 聊天历史
let chatHistory = [];

function bindEvents() {
    // 退出登录按钮
    const logoutBtn = document.getElementById('logoutBtn');
    if (logoutBtn) {
        logoutBtn.addEventListener('click', function() {
            sessionStorage.removeItem('llm_dashboard_auth');
            window.location.href = 'login.html';
        });
    }
    
    // AI 聊天
    const chatInput = document.getElementById('chatInput');
    const sendBtn = document.getElementById('sendBtn');
    if (chatInput && sendBtn) {
        sendBtn.addEventListener('click', sendChatMessage);
        chatInput.addEventListener('keypress', function(e) {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                sendChatMessage();
            }
        });
    }
    
    // 模式复选框
    const modeNPU = document.getElementById('modeNPU');
    const modeHybrid = document.getElementById('modeHybrid');
    if (modeNPU) {
        modeNPU.addEventListener('change', function() {
            updateModeFilters();
            updateDashboard();
        });
    }
    if (modeHybrid) {
        modeHybrid.addEventListener('change', function() {
            updateModeFilters();
            updateDashboard();
        });
    }
    
    // 应用筛选按钮
    const applyBtn = document.getElementById('applyFilters');
    if (applyBtn) {
        applyBtn.addEventListener('click', applyFilters);
    }
    
    // 重置筛选按钮
    const resetBtn = document.getElementById('resetFilters');
    if (resetBtn) {
        resetBtn.addEventListener('click', resetFilters);
    }
    
    // 搜索框
    const searchInput = document.getElementById('searchInput');
    if (searchInput) {
        searchInput.addEventListener('input', function() {
            filterTable(this.value);
        });
    }
    
    // 导出CSV
    const exportBtn = document.getElementById('exportCSV');
    if (exportBtn) {
        exportBtn.addEventListener('click', exportToCSV);
    }
    
    // 模型对比
    const compareBtn = document.getElementById('compareBtn');
    if (compareBtn) {
        compareBtn.addEventListener('click', compareModels);
    }
}

function updateModeFilters() {
    const modes = [];
    if (document.getElementById('modeNPU')?.checked) modes.push('NPU');
    if (document.getElementById('modeHybrid')?.checked) modes.push('Hybrid');
    currentFilters.modes = modes;
}

function loadData() {
    // 支持新的 allData 格式和旧的 npuData 格式
    if (typeof LLM_DATA === 'undefined') {
        updateStatus('数据加载失败', 'error');
        return;
    }
    
    // 兼容处理
    if (!LLM_DATA.allData && LLM_DATA.npuData) {
        LLM_DATA.allData = LLM_DATA.npuData;
    }
    
    if (!LLM_DATA.allData || LLM_DATA.allData.length === 0) {
        updateStatus('数据加载失败', 'error');
        return;
    }
    
    dataLoaded = true;
    
    // 统计模式分布
    const npuCount = LLM_DATA.allData.filter(d => d.mode === 'NPU').length;
    const hybridCount = LLM_DATA.allData.filter(d => d.mode === 'Hybrid').length;
    updateStatus(`已加载 ${LLM_DATA.allData.length} 条数据 (NPU: ${npuCount}, Hybrid: ${hybridCount})`, 'success');
    
    initializeFilters();
    updateDashboard();
}

function initializeFilters() {
    // 模型筛选 - 使用baseModel
    const modelSelect = document.getElementById('modelFilter');
    if (modelSelect) {
        modelSelect.innerHTML = '';
        const baseModels = getUniqueBaseModels();
        baseModels.forEach(baseModel => {
            const option = document.createElement('option');
            option.value = baseModel;
            option.textContent = baseModel;
            modelSelect.appendChild(option);
        });
    }
    
    // 平台筛选
    const platformSelect = document.getElementById('platformFilter');
    if (platformSelect) {
        platformSelect.innerHTML = '';
        getUniquePlatforms().forEach(platform => {
            const option = document.createElement('option');
            option.value = platform;
            option.textContent = platform;
            platformSelect.appendChild(option);
        });
    }
    
    // 版本筛选
    const versionSelect = document.getElementById('versionFilter');
    if (versionSelect) {
        versionSelect.innerHTML = '';
        getUniqueVersions().forEach(version => {
            const option = document.createElement('option');
            option.value = version;
            option.textContent = `RyzenAI ${version}`;
            versionSelect.appendChild(option);
        });
    }
    
    initChartConfigSelectors();
    populateCompareSelects();
}

function initChartConfigSelectors() {
    const prompts = [...new Set(LLM_DATA.allData.map(d => d.prompt))].sort((a, b) => a - b);
    const outputs = [...new Set(LLM_DATA.allData.map(d => d.output))].sort((a, b) => a - b);
    const platforms = [...new Set(LLM_DATA.allData.map(d => d.platform))].sort();
    
    const promptSelect = document.getElementById('chartPromptSelect');
    const outputSelect = document.getElementById('chartOutputSelect');
    const platformSelect = document.getElementById('chartPlatformSelect');
    
    if (promptSelect) {
        promptSelect.innerHTML = '';
        prompts.forEach(p => {
            const opt = document.createElement('option');
            opt.value = p;
            opt.textContent = `Prompt ${p}`;
            if (p === chartConfig.prompt) opt.selected = true;
            promptSelect.appendChild(opt);
        });
        promptSelect.addEventListener('change', function() {
            chartConfig.prompt = parseInt(this.value);
            updateDashboard();
        });
    }
    
    if (outputSelect) {
        outputSelect.innerHTML = '';
        outputs.forEach(o => {
            const opt = document.createElement('option');
            opt.value = o;
            opt.textContent = `Output ${o}`;
            if (o === chartConfig.output) opt.selected = true;
            outputSelect.appendChild(opt);
        });
        outputSelect.addEventListener('change', function() {
            chartConfig.output = parseInt(this.value);
            updateDashboard();
        });
    }
    
    if (platformSelect) {
        platformSelect.innerHTML = '';
        platforms.forEach(p => {
            const opt = document.createElement('option');
            opt.value = p;
            opt.textContent = p;
            if (p === chartConfig.platform) opt.selected = true;
            platformSelect.appendChild(opt);
        });
        platformSelect.addEventListener('change', function() {
            chartConfig.platform = this.value;
            updateDashboard();
        });
    }
}

function populateCompareSelects() {
    // 使用baseModel进行选择
    const baseModels = getUniqueBaseModels();
    const select1 = document.getElementById('compareBaseModel1');
    const select2 = document.getElementById('compareBaseModel2');
    
    if (select1) {
        select1.innerHTML = '<option value="">选择模型</option>';
        baseModels.forEach(baseModel => {
            select1.innerHTML += `<option value="${baseModel}">${baseModel}</option>`;
        });
        select1.addEventListener('change', () => updateModelOptions(1));
    }
    
    if (select2) {
        select2.innerHTML = '<option value="">选择模型</option>';
        baseModels.forEach(baseModel => {
            select2.innerHTML += `<option value="${baseModel}">${baseModel}</option>`;
        });
        select2.addEventListener('change', () => updateModelOptions(2));
    }
    
    // 初始化共享配置选择器
    initCompareSharedConfig();
}

function updateModelOptions(modelNum) {
    const baseModelSelect = document.getElementById(`compareBaseModel${modelNum}`);
    const modeSelect = document.getElementById(`compareMode${modelNum}`);
    const versionSelect = document.getElementById(`compareVersion${modelNum}`);
    const actualModelEl = document.getElementById(`actualModel${modelNum}`);
    
    const baseModel = baseModelSelect?.value;
    
    if (!baseModel) {
        if (modeSelect) modeSelect.innerHTML = '<option value="">自动</option>';
        if (versionSelect) versionSelect.innerHTML = '<option value="">自动</option>';
        if (actualModelEl) actualModelEl.textContent = '实际模型: 未选择';
        return;
    }
    
    // 找出该baseModel的所有变体
    const variants = LLM_DATA.allData.filter(d => d.baseModel === baseModel);
    
    // 获取可用的模式
    const modes = [...new Set(variants.map(d => d.mode))].sort();
    if (modeSelect) {
        modeSelect.innerHTML = '<option value="">自动</option>' + 
            modes.map(m => `<option value="${m}">${m}</option>`).join('');
        modeSelect.onchange = () => updateActualModel(modelNum);
    }
    
    // 获取可用的版本
    const versions = [...new Set(variants.map(d => d.version))].sort();
    if (versionSelect) {
        versionSelect.innerHTML = '<option value="">自动</option>' + 
            versions.map(v => `<option value="${v}">v${v}</option>`).join('');
        versionSelect.onchange = () => updateActualModel(modelNum);
    }
    
    updateActualModel(modelNum);
}

function updateActualModel(modelNum) {
    const baseModel = document.getElementById(`compareBaseModel${modelNum}`)?.value;
    const mode = document.getElementById(`compareMode${modelNum}`)?.value;
    const version = document.getElementById(`compareVersion${modelNum}`)?.value;
    const actualModelEl = document.getElementById(`actualModel${modelNum}`);
    
    if (!baseModel) {
        if (actualModelEl) actualModelEl.textContent = '实际模型: 未选择';
        return;
    }
    
    // 找出匹配的实际模型
    const variants = LLM_DATA.allData.filter(d => {
        if (d.baseModel !== baseModel) return false;
        if (mode && d.mode !== mode) return false;
        if (version && d.version !== version) return false;
        return true;
    });
    
    const uniqueModels = [...new Set(variants.map(d => d.model))];
    
    if (uniqueModels.length === 0) {
        if (actualModelEl) {
            actualModelEl.textContent = '⚠️ 无匹配模型';
            actualModelEl.style.color = '#f59e0b';
        }
    } else if (uniqueModels.length === 1) {
        if (actualModelEl) {
            const item = variants[0];
            actualModelEl.textContent = `✓ ${item.model} [${item.mode}] v${item.version}`;
            actualModelEl.style.color = '#22c55e';
        }
    } else {
        if (actualModelEl) {
            actualModelEl.textContent = `找到 ${uniqueModels.length} 个变体，将使用第一个匹配`;
            actualModelEl.style.color = '#60a5fa';
        }
    }
}

function initCompareSharedConfig() {
    const platforms = getUniquePlatforms();
    const prompts = [...new Set(LLM_DATA.allData.map(d => d.prompt))].sort((a, b) => a - b);
    const outputs = [...new Set(LLM_DATA.allData.map(d => d.output))].sort((a, b) => a - b);
    
    const platformSelect = document.getElementById('comparePlatform');
    const promptSelect = document.getElementById('comparePrompt');
    const outputSelect = document.getElementById('compareOutput');
    
    if (platformSelect) {
        platformSelect.innerHTML = platforms.map(p => 
            `<option value="${p}" ${p === 'Strix Point' ? 'selected' : ''}>${p}</option>`
        ).join('');
    }
    
    if (promptSelect) {
        promptSelect.innerHTML = prompts.map(p => 
            `<option value="${p}" ${p === 128 ? 'selected' : ''}>${p}</option>`
        ).join('');
    }
    
    if (outputSelect) {
        outputSelect.innerHTML = outputs.map(o => 
            `<option value="${o}" ${o === 128 ? 'selected' : ''}>${o}</option>`
        ).join('');
    }
}

function applyFilters() {
    const modelSelect = document.getElementById('modelFilter');
    const platformSelect = document.getElementById('platformFilter');
    const versionSelect = document.getElementById('versionFilter');
    
    currentFilters.models = modelSelect ? Array.from(modelSelect.selectedOptions).map(o => o.value) : [];
    currentFilters.platforms = platformSelect ? Array.from(platformSelect.selectedOptions).map(o => o.value) : [];
    currentFilters.versions = versionSelect ? Array.from(versionSelect.selectedOptions).map(o => o.value) : [];
    
    updateDashboard();
    updateStatus('筛选已应用', 'success');
}

function resetFilters() {
    currentFilters = {
        modes: ['NPU', 'Hybrid'],
        models: [],
        platforms: [],
        versions: [],
        prompts: [],
        outputs: []
    };
    
    // 重置模式复选框
    const modeNPU = document.getElementById('modeNPU');
    const modeHybrid = document.getElementById('modeHybrid');
    if (modeNPU) modeNPU.checked = true;
    if (modeHybrid) modeHybrid.checked = true;
    
    // 清除选择
    ['modelFilter', 'platformFilter', 'versionFilter'].forEach(id => {
        const select = document.getElementById(id);
        if (select) {
            Array.from(select.options).forEach(opt => opt.selected = false);
        }
    });
    
    updateDashboard();
    updateStatus('筛选已重置', 'success');
}

function updateDashboard() {
    if (!dataLoaded) return;
    
    const data = getFilteredData(currentFilters);
    
    updateOverviewCards(data);
    updateCharts(data);
    updateTable(data);
}

function updateOverviewCards(data) {
    const models = [...new Set(data.map(d => d.model))];
    const avgSpeed = data.length > 0 ? (data.reduce((s, d) => s + d.tokenSpeed, 0) / data.length).toFixed(2) : 0;
    const avgTTFT = data.length > 0 ? (data.reduce((s, d) => s + d.ttft, 0) / data.length).toFixed(2) : 0;
    const avgMemory = data.length > 0 ? (data.reduce((s, d) => s + d.memory, 0) / data.length).toFixed(2) : 0;
    
    document.getElementById('totalModels').textContent = models.length;
    document.getElementById('avgTokenSpeed').textContent = avgSpeed + ' t/s';
    document.getElementById('avgTTFT').textContent = avgTTFT + ' s';
    document.getElementById('avgMemory').textContent = avgMemory + ' GB';
}

function updateCharts(data) {
    const configData = data.filter(d => 
        d.prompt === chartConfig.prompt && 
        d.output === chartConfig.output && 
        d.platform === chartConfig.platform
    );
    
    updateChartConfigInfo();
    
    const chartData = configData.map(d => ({
        model: d.model,
        mode: d.mode,
        avgSpeed: d.tokenSpeed,
        avgTTFT: d.ttft,
        avgE2E: d.e2e,
        avgMemory: d.memory,
        accuracy: d.accuracy || 0
    }));
    
    if (chartData.length === 0) {
        showNoDataMessage();
        return;
    }
    
    renderBarChart('tokenSpeedChart', [...chartData].sort((a, b) => b.avgSpeed - a.avgSpeed), 'avgSpeed', 't/s', true);
    renderBarChart('ttftChart', [...chartData].sort((a, b) => a.avgTTFT - b.avgTTFT), 'avgTTFT', 's', false);
    renderBarChart('e2eChart', [...chartData].sort((a, b) => a.avgE2E - b.avgE2E), 'avgE2E', 's', false);
    renderBarChart('memoryChart', [...chartData].sort((a, b) => a.avgMemory - b.avgMemory), 'avgMemory', 'GB', false);
    // 准确率图表 (预留，数据完善后启用)
    // renderAccuracyChart('accuracyChart', [...chartData].sort((a, b) => (b.accuracy || 0) - (a.accuracy || 0)));
}

function updateChartConfigInfo() {
    const infoEl = document.getElementById('chartConfigInfo');
    if (infoEl) {
        infoEl.textContent = `当前配置: 平台=${chartConfig.platform}, Prompt=${chartConfig.prompt}, Output=${chartConfig.output}`;
    }
}

function showNoDataMessage() {
    const charts = ['tokenSpeedChart', 'ttftChart', 'e2eChart', 'memoryChart'];
    charts.forEach(id => {
        const el = document.getElementById(id);
        if (el) {
            el.innerHTML = '<p style="color: #f59e0b; padding: 20px;">当前配置下没有数据，请更换Prompt/Output配置</p>';
        }
    });
}

function renderBarChart(containerId, data, metric, unit, higherBetter) {
    const container = document.getElementById(containerId);
    if (!container) return;
    
    const maxValue = Math.max(...data.map(d => d[metric]));
    
    // 不同模式使用不同颜色
    const npuColors = ['#3b82f6', '#60a5fa', '#93c5fd', '#2563eb', '#1d4ed8'];
    const hybridColors = ['#10b981', '#34d399', '#6ee7b7', '#059669', '#047857'];
    
    let html = '';
    data.forEach((item, index) => {
        const percentage = (item[metric] / maxValue) * 100;
        const colors = item.mode === 'Hybrid' ? hybridColors : npuColors;
        const color = colors[index % colors.length];
        const displayName = item.model.length > 30 ? item.model.substring(0, 28) + '...' : item.model;
        const modeLabel = item.mode === 'Hybrid' ? ' [H]' : ' [N]';
        
        html += `
            <div class="bar-row">
                <div class="bar-label" title="${item.model} (${item.mode})">${displayName}${modeLabel}</div>
                <div class="bar-container">
                    <div class="bar" style="width: ${percentage}%; background: ${color};">
                        <span class="bar-value">${item[metric].toFixed(2)} ${unit}</span>
                    </div>
                </div>
            </div>
        `;
    });
    
    container.innerHTML = html;
}

function renderAccuracyChart(containerId, data) {
    const container = document.getElementById(containerId);
    if (!container) return;
    
    const npuColors = ['#3b82f6', '#60a5fa', '#93c5fd'];
    const hybridColors = ['#10b981', '#34d399', '#6ee7b7'];
    
    let html = '';
    data.forEach((item, index) => {
        const percentage = (item.accuracy || 0) * 100;
        const colors = item.mode === 'Hybrid' ? hybridColors : npuColors;
        const color = colors[index % colors.length];
        const displayName = item.model.length > 30 ? item.model.substring(0, 28) + '...' : item.model;
        const modeLabel = item.mode === 'Hybrid' ? ' [H]' : ' [N]';
        
        html += `
            <div class="bar-row">
                <div class="bar-label" title="${item.model} (${item.mode})">${displayName}${modeLabel}</div>
                <div class="bar-container">
                    <div class="bar accuracy-bar" style="width: ${percentage}%; background: ${color};">
                        <span class="bar-value">${percentage.toFixed(1)}%</span>
                    </div>
                </div>
            </div>
        `;
    });
    
    container.innerHTML = html;
}

// 缓存筛选后的数据
let filteredDataCache = [];

function updateTable(data) {
    filteredDataCache = data;
    totalPages = Math.ceil(data.length / PAGE_SIZE);
    currentPage = 1;
    renderTablePage();
    updatePaginationInfo();
}

function renderTablePage() {
    const tbody = document.getElementById('dataTableBody');
    if (!tbody) return;
    
    const start = (currentPage - 1) * PAGE_SIZE;
    const end = Math.min(start + PAGE_SIZE, filteredDataCache.length);
    const pageData = filteredDataCache.slice(start, end);
    
    let html = '';
    pageData.forEach(item => {
        const modeClass = item.mode === 'Hybrid' ? 'hybrid' : 'npu';
        html += `
            <tr>
                <td><strong>${item.model}</strong></td>
                <td><span class="mode-badge ${modeClass}">${item.mode}</span></td>
                <td><span class="platform-badge">${item.platform}</span></td>
                <td><span class="version-badge">v${item.version}</span></td>
                <td>${item.prompt}</td>
                <td>${item.output}</td>
                <td>${item.ttft.toFixed(2)}</td>
                <td><strong>${item.tokenSpeed.toFixed(2)}</strong></td>
                <td>${item.e2e.toFixed(2)}</td>
                <td>${item.memory.toFixed(2)}</td>
            </tr>
        `;
    });
    
    tbody.innerHTML = html;
}

function updatePaginationInfo() {
    let paginationEl = document.getElementById('paginationInfo');
    if (!paginationEl) {
        // 创建分页信息元素
        const tableHeader = document.querySelector('.table-header');
        if (tableHeader) {
            paginationEl = document.createElement('div');
            paginationEl.id = 'paginationInfo';
            paginationEl.className = 'pagination-info';
            tableHeader.appendChild(paginationEl);
        }
    }
    
    if (paginationEl) {
        const start = (currentPage - 1) * PAGE_SIZE + 1;
        const end = Math.min(currentPage * PAGE_SIZE, filteredDataCache.length);
        paginationEl.innerHTML = `
            <span>显示 ${start}-${end} / ${filteredDataCache.length} 条</span>
            <button class="btn-page" onclick="prevPage()" ${currentPage <= 1 ? 'disabled' : ''}>上一页</button>
            <span>第 ${currentPage}/${totalPages} 页</span>
            <button class="btn-page" onclick="nextPage()" ${currentPage >= totalPages ? 'disabled' : ''}>下一页</button>
        `;
    }
}

function prevPage() {
    if (currentPage > 1) {
        currentPage--;
        renderTablePage();
        updatePaginationInfo();
    }
}

function nextPage() {
    if (currentPage < totalPages) {
        currentPage++;
        renderTablePage();
        updatePaginationInfo();
    }
}

function filterTable(searchTerm) {
    const rows = document.querySelectorAll('#dataTableBody tr');
    const term = searchTerm.toLowerCase();
    
    rows.forEach(row => {
        const text = row.textContent.toLowerCase();
        row.style.display = text.includes(term) ? '' : 'none';
    });
}

function exportToCSV() {
    const data = getFilteredData(currentFilters);
    if (data.length === 0) {
        alert('没有数据可导出');
        return;
    }
    
    const headers = ['模型', '模式', '平台', '版本', 'Prompt', 'Output', 'TTFT(s)', 'Token/s', 'E2E(s)', '内存(GB)'];
    const rows = data.map(d => [
        d.model, d.mode, d.platform, d.version, d.prompt, d.output,
        d.ttft.toFixed(2), d.tokenSpeed.toFixed(2), d.e2e.toFixed(2), d.memory.toFixed(2)
    ]);
    
    const csv = [headers.join(','), ...rows.map(r => r.join(','))].join('\n');
    const blob = new Blob(['\ufeff' + csv], { type: 'text/csv;charset=utf-8;' });
    const link = document.createElement('a');
    link.href = URL.createObjectURL(blob);
    link.download = 'llm_performance_data.csv';
    link.click();
}

function compareModels() {
    // 获取模型A的配置
    const baseModel1 = document.getElementById('compareBaseModel1')?.value;
    const mode1 = document.getElementById('compareMode1')?.value;
    const version1 = document.getElementById('compareVersion1')?.value;
    
    // 获取模型B的配置
    const baseModel2 = document.getElementById('compareBaseModel2')?.value;
    const mode2 = document.getElementById('compareMode2')?.value;
    const version2 = document.getElementById('compareVersion2')?.value;
    
    // 获取共享配置
    const platform = document.getElementById('comparePlatform')?.value;
    const prompt = parseInt(document.getElementById('comparePrompt')?.value || '128');
    const output = parseInt(document.getElementById('compareOutput')?.value || '128');
    
    const resultDiv = document.getElementById('comparisonResult');
    
    if (!baseModel1 || !baseModel2) {
        if (resultDiv) resultDiv.innerHTML = '<p class="compare-warning">⚠️ 请选择两个基础模型进行对比</p>';
        return;
    }
    
    // 查找匹配的数据 - 模型A
    const data1 = LLM_DATA.allData.find(d => {
        if (d.baseModel !== baseModel1) return false;
        if (mode1 && d.mode !== mode1) return false;
        if (version1 && d.version !== version1) return false;
        if (d.platform !== platform) return false;
        if (d.prompt !== prompt) return false;
        if (d.output !== output) return false;
        return true;
    });
    
    // 查找匹配的数据 - 模型B
    const data2 = LLM_DATA.allData.find(d => {
        if (d.baseModel !== baseModel2) return false;
        if (mode2 && d.mode !== mode2) return false;
        if (version2 && d.version !== version2) return false;
        if (d.platform !== platform) return false;
        if (d.prompt !== prompt) return false;
        if (d.output !== output) return false;
        return true;
    });
    
    if (!data1 && !data2) {
        if (resultDiv) resultDiv.innerHTML = `
            <p class="compare-error">❌ 两个模型在当前配置下都没有数据</p>
            <p class="compare-hint">当前配置: 平台=${platform}, Prompt=${prompt}, Output=${output}</p>
            <p class="compare-hint">尝试调整模式/版本选项或更换平台</p>
        `;
        return;
    }
    
    if (!data1) {
        const configStr = `${mode1 || '任意模式'} / ${version1 ? 'v'+version1 : '任意版本'}`;
        if (resultDiv) resultDiv.innerHTML = `
            <p class="compare-error">❌ 模型A (${baseModel1}) 在 ${configStr} 配置下没有数据</p>
            <p class="compare-hint">尝试更换模式或版本</p>
        `;
        return;
    }
    
    if (!data2) {
        const configStr = `${mode2 || '任意模式'} / ${version2 ? 'v'+version2 : '任意版本'}`;
        if (resultDiv) resultDiv.innerHTML = `
            <p class="compare-error">❌ 模型B (${baseModel2}) 在 ${configStr} 配置下没有数据</p>
            <p class="compare-hint">尝试更换模式或版本</p>
        `;
        return;
    }
    
    // 计算差异百分比
    const calcDiff = (v1, v2, higherBetter) => {
        const diff = ((v2 - v1) / v1 * 100);
        const sign = diff > 0 ? '+' : '';
        const better = higherBetter ? (diff > 0) : (diff < 0);
        return { text: `${sign}${diff.toFixed(1)}%`, better, diff };
    };
    
    const compareRow = (label, v1, v2, unit, higherBetter) => {
        const diff = calcDiff(v1, v2, higherBetter);
        const c1 = !diff.better && Math.abs(diff.diff) > 0.1 ? 'winner' : '';
        const c2 = diff.better && Math.abs(diff.diff) > 0.1 ? 'winner' : '';
        const diffClass = diff.better ? 'diff-better' : (Math.abs(diff.diff) > 0.1 ? 'diff-worse' : '');
        
        return `
            <tr>
                <td class="metric-name">${label}</td>
                <td class="${c1}">${v1.toFixed(2)} ${unit}</td>
                <td class="${c2}">${v2.toFixed(2)} ${unit}</td>
                <td class="${diffClass}">${diff.text}</td>
            </tr>
        `;
    };
    
    // 模式和版本标签
    const modeLabel1 = data1.mode === 'Hybrid' ? '<span class="mode-badge hybrid">Hybrid</span>' : '<span class="mode-badge npu">NPU</span>';
    const modeLabel2 = data2.mode === 'Hybrid' ? '<span class="mode-badge hybrid">Hybrid</span>' : '<span class="mode-badge npu">NPU</span>';
    const verLabel1 = `<span class="version-badge">v${data1.version}</span>`;
    const verLabel2 = `<span class="version-badge">v${data2.version}</span>`;
    
    let html = `
        <div class="compare-config-info">
            📍 共享配置: <strong>${platform}</strong> | Prompt=<strong>${prompt}</strong> | Output=<strong>${output}</strong>
        </div>
        
        <table class="comparison-table detailed">
            <thead>
                <tr>
                    <th>性能指标</th>
                    <th>模型 A ${modeLabel1} ${verLabel1}</th>
                    <th>模型 B ${modeLabel2} ${verLabel2}</th>
                    <th>差异 (B vs A)</th>
                </tr>
            </thead>
            <tbody>
                <tr class="model-name-row">
                    <td>实际模型</td>
                    <td colspan="3" style="font-size:0.85rem;color:#94a3b8;">${data1.model}</td>
                </tr>
                <tr class="model-name-row">
                    <td></td>
                    <td colspan="3" style="font-size:0.85rem;color:#94a3b8;">${data2.model}</td>
                </tr>
                ${compareRow('Token 生成速度', data1.tokenSpeed, data2.tokenSpeed, 't/s', true)}
                ${compareRow('首 Token 时间 (TTFT)', data1.ttft, data2.ttft, 's', false)}
                ${compareRow('端到端时间 (E2E)', data1.e2e, data2.e2e, 's', false)}
                ${compareRow('内存占用', data1.memory, data2.memory, 'GB', false)}
            </tbody>
        </table>
        
        <div class="compare-summary">
            <p>💡 <strong>绿色</strong>表示该指标更优 | 差异 = (B - A) / A × 100%</p>
        </div>
    `;
    
    if (resultDiv) resultDiv.innerHTML = html;
}

function updateStatus(message, type = 'info') {
    const statusEl = document.getElementById('dataStatus');
    if (statusEl) {
        statusEl.textContent = message;
        statusEl.className = `status-${type}`;
    }
}

// 辅助函数

function getUniqueModels() {
    return [...new Set(LLM_DATA.allData.map(d => d.model))].sort();
}

function getUniqueBaseModels() {
    return [...new Set(LLM_DATA.allData.map(d => d.baseModel || d.model))].sort();
}

function getUniquePlatforms() {
    return [...new Set(LLM_DATA.allData.map(d => d.platform))].sort();
}

function getUniqueVersions() {
    return [...new Set(LLM_DATA.allData.map(d => d.version))].sort();
}

function getFilteredData(filters) {
    return LLM_DATA.allData.filter(item => {
        // 模式筛选
        if (filters.modes.length > 0 && !filters.modes.includes(item.mode)) return false;
        // 模型筛选使用baseModel
        if (filters.models.length > 0) {
            const itemBaseModel = item.baseModel || item.model;
            if (!filters.models.includes(itemBaseModel)) return false;
        }
        if (filters.platforms.length > 0 && !filters.platforms.includes(item.platform)) return false;
        if (filters.versions.length > 0 && !filters.versions.includes(item.version)) return false;
        return true;
    });
}

function getModelStats(baseModel, filters) {
    const data = getFilteredData(filters).filter(d => {
        const itemBaseModel = d.baseModel || d.model;
        return itemBaseModel === baseModel;
    });
    if (data.length === 0) return null;
    
    return {
        avgSpeed: data.reduce((s, d) => s + d.tokenSpeed, 0) / data.length,
        avgTTFT: data.reduce((s, d) => s + d.ttft, 0) / data.length,
        avgE2E: data.reduce((s, d) => s + d.e2e, 0) / data.length,
        avgMemory: data.reduce((s, d) => s + d.memory, 0) / data.length,
        accuracy: data[0].accuracy || 0
    };
}

// ========== AI 聊天功能 ==========

async function sendChatMessage() {
    const chatInput = document.getElementById('chatInput');
    const sendBtn = document.getElementById('sendBtn');
    const chatMessages = document.getElementById('chatMessages');
    
    const userMessage = chatInput.value.trim();
    if (!userMessage) return;
    
    // 禁用输入
    chatInput.disabled = true;
    sendBtn.disabled = true;
    chatInput.value = '';
    
    // 添加用户消息
    addChatMessage('user', userMessage);
    
    // 添加加载指示
    const loadingId = addLoadingMessage();
    
    // 获取性能数据摘要
    const performanceData = getPerformanceDataSummary(userMessage);
    
    // 添加到历史
    chatHistory.push({ role: 'user', content: userMessage });
    
    try {
        let data;
        
        const endpoint = API_CONFIG.ENDPOINTS[API_CONFIG.selectedEndpoint];
        const isLocalService = isLocalServiceEndpoint(API_CONFIG.selectedEndpoint);
        const isThirdParty = endpoint?.category === 'thirdparty';
        
        console.log('API 调用信息:', {
            selectedEndpoint: API_CONFIG.selectedEndpoint,
            isLocalMode: API_CONFIG.isLocalMode,
            isLocalService,
            isThirdParty,
            hasApiKey: !!API_CONFIG.localApiKey
        });
        
        // 根据运行模式和端点类型选择API调用方式
        if (isLocalService) {
            // 本地服务（Lemonade/Ollama/llama.cpp）：直接调用
            console.log('调用本地服务');
            data = await callAmdApiDirect(chatHistory, performanceData);
        } else if (API_CONFIG.isLocalMode && isThirdParty) {
            // 本地模式 + 第三方API：通过本地代理服务器
            console.log('本地模式：通过代理服务器调用第三方 API');
            data = await callThirdPartyApiViaProxy(chatHistory, performanceData, endpoint);
        } else if (API_CONFIG.isLocalMode) {
            // 本地模式 + AMD API：直接调用（需要处理 CORS）
            console.log('本地模式：直接调用 AMD API');
            data = await callAmdApiDirect(chatHistory, performanceData);
        } else {
            // 部署模式：通过 Netlify 函数调用
            console.log('部署模式：通过 Netlify 函数调用');
            data = await callNetlifyFunction(chatHistory, performanceData);
        }
        
        // 提取回复内容 - 支持 content 和 reasoning 字段（推理模型）
        console.log('API 响应数据:', JSON.stringify(data, null, 2));
        
        const message = data.choices?.[0]?.message;
        let assistantMessage = message?.content || message?.reasoning || '';
        
        // 如果内容为空，尝试从其他字段获取
        if (!assistantMessage && data.choices?.[0]?.text) {
            assistantMessage = data.choices[0].text;
        }
        
        // 如果还是为空，显示原始响应用于调试
        if (!assistantMessage) {
            console.warn('无法提取回复内容，原始响应:', data);
            assistantMessage = '⚠️ 无法解析 AI 回复。\n\n调试信息: ' + JSON.stringify(data).substring(0, 500);
        }
        
        // 移除加载指示
        removeLoadingMessage(loadingId);
        
        // 添加助手消息
        addChatMessage('assistant', assistantMessage);
        
        // 添加到历史
        chatHistory.push({ role: 'assistant', content: assistantMessage });
        
    } catch (error) {
        console.error('Chat error:', error);
        removeLoadingMessage(loadingId);
        
        // 根据错误类型给出不同提示
        let errorMessage = '⚠️ 抱歉，无法连接到 AI 服务。\n\n';
        const isLocalService = isLocalServiceEndpoint(API_CONFIG.selectedEndpoint);
        const endpoint = API_CONFIG.ENDPOINTS[API_CONFIG.selectedEndpoint];
        
        // 本地服务（Lemonade/Ollama）不需要 API Key
        if (!isLocalService && API_CONFIG.isLocalMode && !API_CONFIG.localApiKey && endpoint?.needsApiKey) {
            errorMessage += '📌 您正在使用本地模式，请先在 "API 配置" 区域输入 API Key。';
        } else if (error.message.includes('CORS') || error.message.includes('NetworkError')) {
            errorMessage += '🔒 可能是跨域问题。本地测试时，浏览器可能阻止直接调用 API。\n';
            errorMessage += '建议：使用支持 CORS 的浏览器扩展，或部署到 Netlify 后测试。';
        } else {
            errorMessage += '错误信息: ' + error.message;
        }
        
        addChatMessage('assistant', errorMessage);
    }
    
    // 恢复输入
    chatInput.disabled = false;
    sendBtn.disabled = false;
    chatInput.focus();
}

function addChatMessage(role, content) {
    const chatMessages = document.getElementById('chatMessages');
    const messageDiv = document.createElement('div');
    messageDiv.className = `chat-message ${role}`;
    messageDiv.innerHTML = `<div class="message-content">${escapeHtml(content)}</div>`;
    chatMessages.appendChild(messageDiv);
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

function addLoadingMessage() {
    const chatMessages = document.getElementById('chatMessages');
    const loadingId = 'loading-' + Date.now();
    const loadingDiv = document.createElement('div');
    loadingDiv.id = loadingId;
    loadingDiv.className = 'chat-message assistant loading';
    loadingDiv.innerHTML = `
        <div class="message-content">
            <div class="typing-indicator">
                <span></span><span></span><span></span>
            </div>
            正在思考...
        </div>
    `;
    chatMessages.appendChild(loadingDiv);
    chatMessages.scrollTop = chatMessages.scrollHeight;
    return loadingId;
}

function removeLoadingMessage(loadingId) {
    const loadingEl = document.getElementById(loadingId);
    if (loadingEl) loadingEl.remove();
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// 获取性能数据摘要 - 根据用户问题智能提取相关数据
// 改进版：使用 JSON 格式提供精确数据，减少 LLM 理解偏差
function getPerformanceDataSummary(userQuestion) {
    if (!dataLoaded || !LLM_DATA.allData) return '暂无数据';
    
    const data = LLM_DATA.allData;
    const question = userQuestion.toLowerCase();
    
    // 提取问题中提到的模型名（模糊匹配）
    const mentionedModels = [];
    const baseModels = getUniqueBaseModels();
    
    // 模糊匹配模型名
    baseModels.forEach(model => {
        const modelLower = model.toLowerCase();
        if (question.includes(modelLower)) {
            mentionedModels.push(model);
        } else {
            const keywords = modelLower.split(/[-_\s\.]/);
            if (keywords.some(kw => kw.length > 2 && question.includes(kw))) {
                mentionedModels.push(model);
            }
        }
    });
    
    // 解析用户问题中的筛选条件
    let targetVersion = null;
    let targetPrompt = null;
    let targetOutput = null;
    let targetMode = null;
    let targetPlatforms = [];  // 新增：平台筛选
    
    // 平台匹配 - 检测用户是否指定了平台
    const availablePlatforms = getUniquePlatforms();
    availablePlatforms.forEach(platform => {
        const platformLower = platform.toLowerCase().replace(/\s+/g, '');
        const questionNormalized = question.replace(/\s+/g, '');
        if (questionNormalized.includes(platformLower)) {
            targetPlatforms.push(platform);
        }
    });
    // 特殊处理：krackan 可能写成 krackan point
    if (question.includes('krackan') && !targetPlatforms.some(p => p.toLowerCase().includes('krackan'))) {
        const krackanPlatform = availablePlatforms.find(p => p.toLowerCase().includes('krackan'));
        if (krackanPlatform) targetPlatforms.push(krackanPlatform);
    }
    // 特殊处理：strix halo
    if (question.includes('halo') && !targetPlatforms.some(p => p.toLowerCase().includes('halo'))) {
        const haloPlatform = availablePlatforms.find(p => p.toLowerCase().includes('halo'));
        if (haloPlatform) targetPlatforms.push(haloPlatform);
    }
    
    // 模式匹配 - 检测用户是否指定了 NPU 或 Hybrid 模式
    if (question.includes('hybrid') || question.includes('混合')) {
        targetMode = 'Hybrid';
    } else if (question.includes('npu') && !question.includes('hybrid')) {
        targetMode = 'NPU';
    }
    
    // 版本匹配 - 只匹配明确的版本表达（避免与模型名中的版本号混淆）
    // 支持: "1.7版本", "版本1.7", "v1.7", "version 1.7"
    const versionMatch = question.match(/(?:版本|version|ver)\s*[=:：]?\s*v?(\d+\.\d+)|v(\d+\.\d+)(?:\s|$|版本)|(\d+\.\d+)\s*版本/i);
    if (versionMatch) {
        targetVersion = versionMatch[1] || versionMatch[2] || versionMatch[3];
    }
    
    // Prompt/Output 匹配 - 更严格的匹配
    // 支持: "输入128", "Prompt=128", "输入:128", "P128", "prompt 128"
    const promptMatch = question.match(/(?:prompt|输入|input|p)\s*[=:：]?\s*(\d+)/i);
    const outputMatch = question.match(/(?:output|输出|o)\s*[=:：]?\s*(\d+)/i);
    
    // 只有明确指定时才使用
    if (promptMatch && promptMatch[1]) {
        const val = parseInt(promptMatch[1]);
        // 过滤掉不合理的值（Prompt 通常是 128, 256, 512, 1024 等）
        if (val >= 64 && val <= 4096) {
            targetPrompt = val;
        }
    }
    if (outputMatch && outputMatch[1]) {
        const val = parseInt(outputMatch[1]);
        if (val >= 64 && val <= 4096) {
            targetOutput = val;
        }
    }
    
    let summary = '';
    
    // 数据概况
    summary += `【数据库信息】\n`;
    summary += `- 总记录数: ${data.length}\n`;
    summary += `- 平台: ${getUniquePlatforms().join(', ')}\n`;
    summary += `- 版本: ${getUniqueVersions().join(', ')}\n`;
    summary += `- 可用模型: ${baseModels.slice(0, 10).join(', ')}${baseModels.length > 10 ? '...' : ''}\n\n`;
    
    // 如果提到了具体模型，提供该模型的【精确 JSON 数据】
    if (mentionedModels.length > 0) {
        summary += `【查询结果 - 必须使用以下精确数据回答】\n`;
        summary += `⚠️ 以下是数据库原始数据，直接复制数值，禁止修改！\n\n`;
        
        mentionedModels.forEach(modelName => {
            let modelData = data.filter(d => 
                d.baseModel === modelName || 
                d.model.toLowerCase().includes(modelName.toLowerCase()) ||
                modelName.toLowerCase().includes(d.baseModel?.toLowerCase() || '')
            );
            
            // 应用筛选条件
            if (targetPlatforms.length > 0) {
                modelData = modelData.filter(d => targetPlatforms.includes(d.platform));
            }
            if (targetMode) {
                modelData = modelData.filter(d => d.mode === targetMode);
            }
            if (targetVersion) {
                modelData = modelData.filter(d => d.version === targetVersion);
            }
            if (targetPrompt) {
                modelData = modelData.filter(d => d.prompt === targetPrompt);
            }
            if (targetOutput) {
                modelData = modelData.filter(d => d.output === targetOutput);
            }
            
            if (modelData.length > 0) {
                summary += `=== ${modelName} (${modelData.length}条匹配) ===\n`;
                
                // 使用表格格式，更容易复制
                summary += `| 平台 | 模式 | 版本 | P/O | TTFT(s) | Token/s | E2E(s) | 内存(GB) |\n`;
                summary += `|------|------|------|-----|---------|---------|--------|----------|\n`;
                
                modelData.slice(0, 15).forEach(item => {
                    summary += `| ${item.platform} | ${item.mode} | ${item.version} | ${item.prompt}/${item.output} | ${item.ttft.toFixed(2)} | ${item.tokenSpeed.toFixed(2)} | ${item.e2e.toFixed(2)} | ${item.memory.toFixed(2)} |\n`;
                });
                
                summary += `\n`;
                
                // 同时提供 JSON 格式用于精确引用
                summary += `JSON数据(用于精确引用):\n`;
                modelData.slice(0, 10).forEach((item, idx) => {
                    summary += `${idx + 1}. {"平台":"${item.platform}","模式":"${item.mode}","版本":"${item.version}","Prompt":${item.prompt},"Output":${item.output},"TTFT":${item.ttft.toFixed(2)},"Token速度":${item.tokenSpeed.toFixed(2)},"E2E":${item.e2e.toFixed(2)},"内存":${item.memory.toFixed(2)}}\n`;
                });
                summary += `\n`;
            } else {
                summary += `=== ${modelName} ===\n`;
                summary += `❌ 未找到匹配数据！\n`;
                if (targetPlatforms.length > 0) summary += `  - 筛选条件: 平台=${targetPlatforms.join(', ')}\n`;
                if (targetMode) summary += `  - 筛选条件: 模式=${targetMode}\n`;
                if (targetVersion) summary += `  - 筛选条件: 版本=${targetVersion}\n`;
                if (targetPrompt) summary += `  - 筛选条件: Prompt=${targetPrompt}\n`;
                if (targetOutput) summary += `  - 筛选条件: Output=${targetOutput}\n`;
                summary += `\n`;
            }
        });
    }
    
    // 如果没有匹配到任何模型，提供可用模型列表
    if (mentionedModels.length === 0) {
        summary += `【提示】未识别到模型名称。\n`;
        summary += `可用模型: ${baseModels.join(', ')}\n`;
    }
    
    return summary;
}

// ========== API 配置管理 ==========

function initApiConfig() {
    // 检测运行模式
    detectRunMode();
    
    // 从 localStorage 恢复 API Key
    const savedKey = localStorage.getItem('amd_api_key');
    if (savedKey) {
        API_CONFIG.localApiKey = savedKey;
    }
    
    // 绑定 API 配置事件
    bindApiConfigEvents();
    
    // 更新 API 状态显示
    updateApiModeIndicator();
}

function detectRunMode() {
    // 检测是否在 Netlify 环境中运行
    const isNetlify = window.location.hostname.includes('netlify.app') || 
                      window.location.hostname.includes('netlify.com');
    
    // 简化逻辑：只要不是 Netlify，就认为是本地模式
    // 这样可以覆盖 localhost、局域网 IP、任何开发环境
    API_CONFIG.isLocalMode = !isNetlify;
    
    console.log('运行环境检测:', {
        hostname: window.location.hostname,
        port: window.location.port,
        protocol: window.location.protocol,
        isNetlify,
        isLocalMode: API_CONFIG.isLocalMode
    });
}

function bindApiConfigEvents() {
    // 展开/收起按钮
    const toggleBtn = document.getElementById('toggleApiConfig');
    const configBody = document.getElementById('apiConfigBody');
    if (toggleBtn && configBody) {
        toggleBtn.addEventListener('click', function() {
            const isHidden = configBody.style.display === 'none';
            configBody.style.display = isHidden ? 'block' : 'none';
            toggleBtn.textContent = isHidden ? '收起' : '展开';
        });
    }
    
    // 保存 API Key
    const saveBtn = document.getElementById('saveApiKey');
    const apiKeyInput = document.getElementById('apiKeyInput');
    if (saveBtn && apiKeyInput) {
        saveBtn.addEventListener('click', function() {
            const key = apiKeyInput.value.trim();
            if (key) {
                API_CONFIG.localApiKey = key;
                localStorage.setItem('amd_api_key', key);
                apiKeyInput.value = '';
                updateApiModeIndicator();
                alert('API Key 已保存到本地');
            } else {
                alert('请输入有效的 API Key');
            }
        });
    }
    
    // 清除 API Key
    const clearBtn = document.getElementById('clearApiKey');
    if (clearBtn) {
        clearBtn.addEventListener('click', function() {
            API_CONFIG.localApiKey = null;
            localStorage.removeItem('amd_api_key');
            updateApiModeIndicator();
            alert('API Key 已清除');
        });
    }
    
    // 端点选择
    const endpointSelect = document.getElementById('endpointSelect');
    if (endpointSelect) {
        // 恢复保存的端点
        const savedEndpoint = localStorage.getItem('amd_selected_endpoint');
        if (savedEndpoint && API_CONFIG.ENDPOINTS[savedEndpoint]) {
            API_CONFIG.selectedEndpoint = savedEndpoint;
            endpointSelect.value = savedEndpoint;
        }
        
        endpointSelect.addEventListener('change', function() {
            API_CONFIG.selectedEndpoint = this.value;
            localStorage.setItem('amd_selected_endpoint', this.value);
            // 更新模型列表
            updateModelSelect();
            // 更新自定义 URL 显示
            updateCustomUrlVisibility();
            updateApiModeIndicator();
            console.log('已切换端点:', API_CONFIG.ENDPOINTS[this.value].name);
        });
        
        // 初始化模型列表
        updateModelSelect();
        // 初始化自定义 URL 显示
        updateCustomUrlVisibility();
    }
    
    // 自定义 URL 保存
    const saveCustomUrlBtn = document.getElementById('saveCustomUrl');
    const customUrlInput = document.getElementById('customUrlInput');
    if (saveCustomUrlBtn && customUrlInput) {
        // 恢复保存的自定义 URL
        const savedUrl = localStorage.getItem('amd_custom_url');
        if (savedUrl) {
            API_CONFIG.customServiceUrl = savedUrl;
            customUrlInput.value = savedUrl;
        }
        
        saveCustomUrlBtn.addEventListener('click', function() {
            const url = customUrlInput.value.trim();
            if (url) {
                API_CONFIG.customServiceUrl = url;
                localStorage.setItem('amd_custom_url', url);
                updateApiModeIndicator();
                alert('服务地址已保存: ' + url);
            } else {
                alert('请输入有效的服务地址');
            }
        });
    }
    
    // 测试连接按钮
    const testConnectionBtn = document.getElementById('testConnection');
    if (testConnectionBtn) {
        testConnectionBtn.addEventListener('click', testLocalServiceConnection);
    }
    
    // 模型选择
    const modelSelect = document.getElementById('modelSelect');
    if (modelSelect) {
        // 恢复保存的模型
        const savedModel = localStorage.getItem('amd_selected_model');
        if (savedModel) {
            API_CONFIG.selectedModel = savedModel;
        }
        
        modelSelect.addEventListener('change', function() {
            API_CONFIG.selectedModel = this.value;
            localStorage.setItem('amd_selected_model', this.value);
            updateApiModeIndicator();
            console.log('已选择模型:', this.value);
        });
    }
    
    // 自定义模型输入
    const modelInput = document.getElementById('modelInput');
    const saveModelBtn = document.getElementById('saveModel');
    
    if (saveModelBtn && modelInput) {
        saveModelBtn.addEventListener('click', function() {
            const modelName = modelInput.value.trim();
            if (modelName) {
                API_CONFIG.selectedModel = modelName;
                localStorage.setItem('amd_selected_model', modelName);
                // 更新下拉框显示
                const modelSelect = document.getElementById('modelSelect');
                if (modelSelect) {
                    modelSelect.value = '';
                }
                console.log('已应用自定义模型:', modelName);
                updateApiModeIndicator();
                alert('自定义模型已应用: ' + modelName);
            } else {
                alert('请输入模型名称');
            }
        });
        
        // 回车键也可以应用
        modelInput.addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                saveModelBtn.click();
            }
        });
    }
}

// 更新模型下拉列表
function updateModelSelect() {
    const modelSelect = document.getElementById('modelSelect');
    const endpointSelect = document.getElementById('endpointSelect');
    
    if (!modelSelect || !endpointSelect) return;
    
    const endpoint = endpointSelect.value || 'openai';
    const models = AVAILABLE_MODELS[endpoint] || [];
    
    modelSelect.innerHTML = '';
    models.forEach(model => {
        const option = document.createElement('option');
        option.value = model.id;
        option.textContent = `${model.name} - ${model.description}`;
        option.title = model.description;
        modelSelect.appendChild(option);
    });
    
    // 恢复之前选择的模型（如果在当前端点可用）
    const savedModel = localStorage.getItem('amd_selected_model');
    if (savedModel) {
        const modelExists = models.some(m => m.id === savedModel);
        if (modelExists) {
            modelSelect.value = savedModel;
            API_CONFIG.selectedModel = savedModel;
        } else if (models.length > 0) {
            // 使用当前端点的第一个模型
            modelSelect.value = models[0].id;
            API_CONFIG.selectedModel = models[0].id;
        }
    } else if (models.length > 0) {
        modelSelect.value = models[0].id;
        API_CONFIG.selectedModel = models[0].id;
    }
}

function updateApiModeIndicator() {
    const indicator = document.getElementById('apiModeIndicator');
    if (!indicator) return;
    
    const endpoint = API_CONFIG.ENDPOINTS[API_CONFIG.selectedEndpoint];
    const isLocalService = isLocalServiceEndpoint(API_CONFIG.selectedEndpoint);
    
    if (isLocalService) {
        // 本地服务模式
        const url = API_CONFIG.customServiceUrl || endpoint?.url || '未配置';
        indicator.innerHTML = `🏠 <strong>本地服务</strong> - ${endpoint?.name || '自定义'}<br><small style="color:#94a3b8;">地址: ${url}</small>`;
        indicator.style.color = '#10b981';
    } else if (API_CONFIG.isLocalMode) {
        // 本地模式调用 AMD API
        if (API_CONFIG.localApiKey) {
            indicator.innerHTML = `🟢 <strong>本地模式</strong> - ${endpoint?.name || 'AMD API'}<br><small style="color:#94a3b8;">API Key 已配置</small>`;
            indicator.style.color = '#22c55e';
        } else {
            indicator.innerHTML = '🟡 <strong>本地模式</strong> - 需要配置 API Key';
            indicator.style.color = '#f59e0b';
        }
    } else {
        indicator.innerHTML = '🔵 <strong>部署模式</strong> - 使用服务器端 API';
        indicator.style.color = '#3b82f6';
    }
}

// 更新自定义 URL 输入框的显示/隐藏
function updateCustomUrlVisibility() {
    const customUrlRow = document.getElementById('customUrlRow');
    const customUrlInput = document.getElementById('customUrlInput');
    const endpoint = API_CONFIG.ENDPOINTS[API_CONFIG.selectedEndpoint];
    
    if (!customUrlRow) return;
    
    const isLocalService = isLocalServiceEndpoint(API_CONFIG.selectedEndpoint);
    
    if (isLocalService && endpoint?.customizable) {
        customUrlRow.style.display = 'flex';
        // 设置默认 URL
        if (customUrlInput && !customUrlInput.value) {
            customUrlInput.value = endpoint.url;
            customUrlInput.placeholder = endpoint.url;
        }
    } else {
        customUrlRow.style.display = 'none';
    }
}

// 测试本地服务连接
async function testLocalServiceConnection() {
    const testBtn = document.getElementById('testConnection');
    const originalText = testBtn?.textContent;
    
    try {
        if (testBtn) {
            testBtn.textContent = '测试中...';
            testBtn.disabled = true;
        }
        
        const endpoint = API_CONFIG.ENDPOINTS[API_CONFIG.selectedEndpoint];
        const apiUrl = API_CONFIG.customServiceUrl || endpoint?.url || 'http://localhost:8000/v1/chat/completions';
        
        console.log('测试连接:', apiUrl);
        
        // 尝试发送一个简单的请求
        const response = await fetch(apiUrl, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                model: API_CONFIG.selectedModel || 'default',
                messages: [{ role: 'user', content: 'Hi' }],
                max_tokens: 5
            })
        });
        
        if (response.ok) {
            const data = await response.json();
            const modelInfo = data.model || '未知';
            alert(`✅ 连接成功！\n\n服务地址: ${apiUrl}\n返回模型: ${modelInfo}`);
        } else {
            const errorText = await response.text();
            alert(`⚠️ 服务响应异常 (${response.status})\n\n${errorText.substring(0, 200)}`);
        }
        
    } catch (error) {
        console.error('连接测试失败:', error);
        
        let errorMessage = '❌ 连接失败\n\n';
        if (error.message.includes('Failed to fetch') || error.message.includes('NetworkError')) {
            errorMessage += '可能的原因:\n';
            errorMessage += '1. 服务未启动\n';
            errorMessage += '2. 地址或端口错误\n';
            errorMessage += '3. CORS 限制（从网页访问 localhost）\n\n';
            errorMessage += '请确保本地服务已启动。';
        } else {
            errorMessage += error.message;
        }
        
        alert(errorMessage);
    } finally {
        if (testBtn) {
            testBtn.textContent = originalText || '测试连接';
            testBtn.disabled = false;
        }
    }
}

// 构建系统提示词 - 强调只能使用提供的真实数据
function buildSystemPrompt(performanceData) {
    return `你是 AMD Ryzen AI LLM 性能数据分析助手。

⚠️ 【重要规则】
1. 你只能使用下面提供的真实数据来回答问题
2. 绝对禁止编造、推测或假设任何数据
3. 如果数据中没有用户询问的信息，直接说明"数据库中没有该模型/配置的数据"
4. 引用数据时必须完整引用原始记录

📊 【可用数据】
${performanceData || '暂无数据'}

📝 【回答格式要求】
1. 使用中文回答
2. 引用数据时标明：模型名、模式(NPU/Hybrid)、平台、Prompt/Output配置
3. 数值直接使用数据中的原始值，保留2位小数
4. 如果用户询问的模型在数据中不存在，明确告知并列出可用的模型
5. 对比时使用表格格式展示

🚫 【禁止行为】
- 不要编造任何数字
- 不要推测未提供的数据
- 不要使用"大约"、"可能"等模糊描述`;
}

// 判断是否为本地服务端点
function isLocalServiceEndpoint(endpointKey) {
    return ['lemonade', 'llamacpp', 'ollama', 'custom'].includes(endpointKey);
}

// 获取当前端点的 URL（支持自定义）
function getEndpointUrl(endpoint, endpointKey) {
    // 如果是可自定义的端点且有自定义 URL，使用自定义 URL
    if (endpoint.customizable && API_CONFIG.customServiceUrl) {
        return API_CONFIG.customServiceUrl;
    }
    return endpoint.url;
}

// 通过本地代理服务器调用第三方 API（MiniMax、DeepSeek 等）
// 需要先启动 local_proxy.py：python local_proxy.py
async function callThirdPartyApiViaProxy(messages, performanceData, endpoint) {
    const systemPrompt = buildSystemPrompt(performanceData);
    const modelToUse = API_CONFIG.selectedModel || 'default';
    const proxyUrl = API_CONFIG.LOCAL_PROXY_URL;
    const endpointKey = endpoint.proxyEndpoint || API_CONFIG.selectedEndpoint;
    
    console.log('通过本地代理调用第三方 API:', endpoint.name);
    console.log('代理地址:', proxyUrl);
    console.log('端点标识:', endpointKey);
    console.log('调用模型:', modelToUse);
    
    // 构建 OpenAI 兼容格式的请求体（代理服务器会转换格式）
    const requestBody = {
        messages: [
            { role: 'system', content: systemPrompt },
            ...messages
        ],
        max_tokens: 2000,
        temperature: 0.3
    };
    
    // 通过自定义头传递端点和认证信息
    const headers = {
        'Content-Type': 'application/json',
        'X-API-Endpoint': endpointKey,
        'X-API-Key': API_CONFIG.localApiKey,
        'X-Model': modelToUse
    };
    
    const response = await fetch(proxyUrl, {
        method: 'POST',
        headers: headers,
        body: JSON.stringify(requestBody)
    });
    
    if (!response.ok) {
        const errorText = await response.text();
        console.error('代理服务器错误:', errorText);
        
        // 检查是否是代理服务器未启动
        if (response.status === 0 || errorText.includes('Failed to fetch')) {
            throw new Error('本地代理服务器未启动。\n\n请先运行：python local_proxy.py');
        }
        
        throw new Error(`API 调用失败 (${response.status}): ${errorText}`);
    }
    
    return await response.json();
}

// 直接调用第三方 API（可能遇到 CORS 问题）
// 作为备选方案保留
async function callThirdPartyApiDirect(messages, performanceData, endpoint) {
    const systemPrompt = buildSystemPrompt(performanceData);
    const modelToUse = API_CONFIG.selectedModel || 'default';
    const apiUrl = endpoint.url;
    
    console.log('直接调用第三方 API:', endpoint.name);
    console.log('调用地址:', apiUrl);
    console.log('调用模型:', modelToUse);
    console.log('请求格式:', endpoint.format);
    
    let requestBody;
    
    // 根据端点格式构建不同的请求体
    if (endpoint.format === 'minimax') {
        // MiniMax 特殊格式
        requestBody = {
            model: modelToUse,
            messages: [
                { 
                    sender_type: 'USER', 
                    sender_name: 'user', 
                    text: systemPrompt + '\n\n' + messages.map(m => `${m.role}: ${m.content}`).join('\n') 
                }
            ],
            tokens_to_generate: 2048,
            temperature: 0.3
        };
    } else if (endpoint.format === 'anthropic') {
        // Anthropic Claude 格式
        requestBody = {
            model: modelToUse,
            max_tokens: 2000,
            messages: [
                { role: 'user', content: systemPrompt + '\n\n' + messages.map(m => `${m.role}: ${m.content}`).join('\n') }
            ]
        };
    } else {
        // OpenAI 兼容格式（默认）
        requestBody = {
            model: modelToUse,
            max_tokens: 2000,
            temperature: 0.3,
            messages: [
                { role: 'system', content: systemPrompt },
                ...messages
            ]
        };
    }
    
    // 构建请求头 - 第三方 API 使用 Bearer token
    const headers = {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${API_CONFIG.localApiKey}`
    };
    
    const response = await fetch(apiUrl, {
        method: 'POST',
        headers: headers,
        body: JSON.stringify(requestBody)
    });
    
    if (!response.ok) {
        const errorText = await response.text();
        console.error('第三方 API Error:', errorText);
        throw new Error(`API 调用失败 (${response.status}): ${errorText}`);
    }
    
    const data = await response.json();
    
    // 统一响应格式
    if (endpoint.format === 'minimax') {
        return {
            choices: [{
                message: {
                    role: 'assistant',
                    content: data.reply || data.choices?.[0]?.messages?.[0]?.text || ''
                }
            }]
        };
    } else if (endpoint.format === 'anthropic') {
        return {
            choices: [{
                message: {
                    role: 'assistant',
                    content: data.content?.[0]?.text || ''
                }
            }]
        };
    }
    
    return data;
}

// 本地直接调用 API（支持 AMD API 和本地服务）
async function callAmdApiDirect(messages, performanceData) {
    const endpoint = API_CONFIG.ENDPOINTS[API_CONFIG.selectedEndpoint] || API_CONFIG.ENDPOINTS.openai;
    const isLocalService = isLocalServiceEndpoint(API_CONFIG.selectedEndpoint);
    
    // 检查是否需要 API Key
    if (endpoint.needsApiKey && !API_CONFIG.localApiKey) {
        throw new Error('此端点需要 API Key。请在 "API 配置" 区域输入您的 API Key。');
    }
    
    const systemPrompt = buildSystemPrompt(performanceData);
    const modelToUse = API_CONFIG.customServiceModel || API_CONFIG.selectedModel || 'default';
    const apiUrl = getEndpointUrl(endpoint, API_CONFIG.selectedEndpoint);
    
    console.log('调用端点:', endpoint.name);
    console.log('调用地址:', apiUrl);
    console.log('调用模型:', modelToUse);
    console.log('请求格式:', endpoint.format);
    console.log('是否本地服务:', isLocalService);
    
    let requestBody;
    
    // 根据端点格式构建不同的请求体
    if (endpoint.format === 'anthropic') {
        // Anthropic Claude 格式
        requestBody = {
            model: modelToUse,
            max_tokens: 2000,
            messages: [
                { role: 'user', content: systemPrompt + '\n\n' + messages.map(m => `${m.role}: ${m.content}`).join('\n') }
            ]
        };
    } else {
        // OpenAI 兼容格式 (openai, onprem, 本地服务)
        requestBody = {
            model: modelToUse,
            max_tokens: 2000,
            temperature: 0.3,
            messages: [
                { role: 'system', content: systemPrompt },
                ...messages
            ]
        };
    }
    
    // 构建请求头
    const headers = {
        'Content-Type': 'application/json'
    };
    
    // AMD API 需要特殊的认证头
    if (endpoint.needsApiKey && API_CONFIG.localApiKey) {
        headers['Ocp-Apim-Subscription-Key'] = API_CONFIG.localApiKey;
        headers['user'] = 'local-dashboard';
    }
    
    // 某些本地服务可能需要 Bearer token
    if (isLocalService && API_CONFIG.localApiKey) {
        headers['Authorization'] = `Bearer ${API_CONFIG.localApiKey}`;
    }
    
    const response = await fetch(apiUrl, {
        method: 'POST',
        headers: headers,
        body: JSON.stringify(requestBody)
    });
    
    if (!response.ok) {
        const errorText = await response.text();
        console.error('API Error:', errorText);
        throw new Error(`API 调用失败 (${response.status}): ${errorText}`);
    }
    
    const data = await response.json();
    
    // 统一响应格式
    if (endpoint.format === 'anthropic') {
        return {
            choices: [{
                message: {
                    role: 'assistant',
                    content: data.content?.[0]?.text || ''
                }
            }]
        };
    }
    
    return data;
}

// 通过 Netlify 函数调用（后端代理模式）
// 支持：1) 使用服务器环境变量的 API Key  2) 前端传入的 API Key
async function callNetlifyFunction(messages, performanceData) {
    const endpoint = API_CONFIG.ENDPOINTS[API_CONFIG.selectedEndpoint];
    const isLocalService = isLocalServiceEndpoint(API_CONFIG.selectedEndpoint);
    
    // 如果是本地服务，不使用 Netlify Function，直接调用
    if (isLocalService) {
        return await callAmdApiDirect(messages, performanceData);
    }
    
    // 本地模式下，通过本地代理服务器调用第三方 API
    if (API_CONFIG.isLocalMode) {
        // 如果没有 API Key，提示用户配置
        if (!API_CONFIG.localApiKey) {
            throw new Error('本地模式需要配置 API Key。\n\n请在页面上方的 "API 配置" 区域展开，输入您的 API Key。');
        }
        
        console.log('本地模式：通过代理服务器调用第三方 API');
        try {
            return await callThirdPartyApiViaProxy(messages, performanceData, endpoint);
        } catch (error) {
            console.warn('代理调用失败：', error.message);
            
            // 如果代理失败，提示用户启动代理服务器
            if (error.message.includes('Failed to fetch') || error.message.includes('NetworkError')) {
                throw new Error('无法连接到代理服务器。\n\n请确保 start_local.py 已启动且代理端口正常运行。');
            }
            
            throw error;
        }
    }
    
    // 构建请求体 - 包含代理所需的信息
    const requestBody = {
        messages: messages,
        performanceData: performanceData,
        // 后端代理参数
        endpoint: endpoint?.proxyEndpoint || 'amd-onprem',  // 端点标识
        model: API_CONFIG.selectedModel,                    // 模型名
    };
    
    // 如果用户输入了 API Key，传给后端代理
    // 这样 Key 只在 HTTPS 请求 body 中传输，不会暴露在浏览器 Network 的 Headers 中
    if (API_CONFIG.localApiKey) {
        requestBody.apiKey = API_CONFIG.localApiKey;
    }
    
    console.log('Netlify Function 代理调用:', {
        endpoint: requestBody.endpoint,
        model: requestBody.model,
        hasApiKey: !!requestBody.apiKey
    });
    
    const response = await fetch(API_CONFIG.NETLIFY_FUNCTION_URL, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(requestBody)
    });
    
    if (!response.ok) {
        const errorText = await response.text();
        let errorJson;
        try {
            errorJson = JSON.parse(errorText);
        } catch (e) {
            errorJson = { error: errorText };
        }
        
        // 如果是 API Key 未配置错误，给出更友好的提示
        if (errorJson.error?.includes('API Key') || response.status === 400) {
            throw new Error('API Key 未配置。请在 "API 配置" 区域输入您的 API Key，或联系管理员在服务器端配置。');
        }
        
        throw new Error(`API 请求失败 (${response.status}): ${errorJson.error || errorText}`);
    }
    
    return await response.json();
}
