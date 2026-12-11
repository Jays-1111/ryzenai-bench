// LLM API 代理函数 - 支持多种 API 端点
// 支持后端代理模式：前端传入 API Key，由后端代理调用，Key 不暴露在浏览器 Network 中

// 预置的 API 端点配置
const PRESET_ENDPOINTS = {
    // AMD API 端点
    'amd-openai': {
        url: 'https://llm-api.amd.com/api/v1/chat/completions',
        format: 'openai',
        authType: 'amd'  // 使用 Ocp-Apim-Subscription-Key 头
    },
    'amd-anthropic': {
        url: 'https://llm-api.amd.com/Anthropic/v1/messages',
        format: 'anthropic',
        authType: 'amd'
    },
    'amd-onprem': {
        url: 'https://llm-api.amd.com/OnPrem/chat/completions',
        format: 'openai',
        authType: 'amd'
    },
    
    // 第三方 API 端点
    'openai': {
        url: 'https://api.openai.com/v1/chat/completions',
        format: 'openai',
        authType: 'bearer'  // 使用 Authorization: Bearer 头
    },
    'minimax': {
        url: 'https://api.minimax.chat/v1/text/chatcompletion_v2',
        format: 'minimax',
        authType: 'bearer'
    },
    'zhipu': {
        url: 'https://open.bigmodel.cn/api/paas/v4/chat/completions',
        format: 'openai',
        authType: 'bearer'
    },
    'moonshot': {
        url: 'https://api.moonshot.cn/v1/chat/completions',
        format: 'openai',
        authType: 'bearer'
    },
    'deepseek': {
        url: 'https://api.deepseek.com/v1/chat/completions',
        format: 'openai',
        authType: 'bearer'
    },
    'qwen': {
        url: 'https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions',
        format: 'openai',
        authType: 'bearer'
    },
    'siliconflow': {
        url: 'https://api.siliconflow.cn/v1/chat/completions',
        format: 'openai',
        authType: 'bearer'
    }
};

// 构建系统提示词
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

// 构建请求体（根据不同 API 格式）
function buildRequestBody(format, model, systemPrompt, messages) {
    if (format === 'minimax') {
        // MiniMax 特殊格式
        return {
            model: model || 'abab6.5s-chat',
            messages: [
                { sender_type: 'USER', sender_name: 'user', text: systemPrompt + '\n\n' + messages.map(m => `${m.role}: ${m.content}`).join('\n') }
            ],
            tokens_to_generate: 2048,
            temperature: 0.3
        };
    } else if (format === 'anthropic') {
        // Anthropic Claude 格式
        return {
            model: model || 'claude-3-sonnet-20240229',
            max_tokens: 2000,
            messages: [
                { role: 'user', content: systemPrompt + '\n\n' + messages.map(m => `${m.role}: ${m.content}`).join('\n') }
            ]
        };
    } else {
        // OpenAI 兼容格式（默认）
        return {
            model: model || 'gpt-4',
            max_tokens: 2000,
            temperature: 0.3,
            messages: [
                { role: 'system', content: systemPrompt },
                ...messages
            ]
        };
    }
}

// 构建请求头
function buildHeaders(authType, apiKey) {
    const headers = {
        'Content-Type': 'application/json'
    };
    
    if (authType === 'amd') {
        headers['Ocp-Apim-Subscription-Key'] = apiKey;
        headers['user'] = 'netlify-proxy';
    } else if (authType === 'bearer') {
        headers['Authorization'] = `Bearer ${apiKey}`;
    }
    
    return headers;
}

// 统一响应格式
function normalizeResponse(format, data) {
    if (format === 'minimax') {
        // MiniMax 响应格式转换
        return {
            choices: [{
                message: {
                    role: 'assistant',
                    content: data.reply || data.choices?.[0]?.messages?.[0]?.text || ''
                }
            }]
        };
    } else if (format === 'anthropic') {
        // Anthropic 响应格式转换
        return {
            choices: [{
                message: {
                    role: 'assistant',
                    content: data.content?.[0]?.text || ''
                }
            }]
        };
    }
    // OpenAI 格式直接返回
    return data;
}

exports.handler = async function(event, context) {
    // CORS 预检请求
    if (event.httpMethod === 'OPTIONS') {
        return {
            statusCode: 200,
            headers: {
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Headers': 'Content-Type',
                'Access-Control-Allow-Methods': 'POST, OPTIONS'
            },
            body: ''
        };
    }
    
    if (event.httpMethod !== 'POST') {
        return {
            statusCode: 405,
            body: JSON.stringify({ error: 'Method not allowed' })
        };
    }

    try {
        const body = JSON.parse(event.body);
        const { 
            messages, 
            performanceData,
            // 后端代理模式参数
            apiKey: clientApiKey,  // 前端传来的 API Key（可选）
            endpoint,              // 端点标识（如 'minimax', 'openai'）或自定义 URL
            model,                 // 模型名
            customUrl              // 自定义 API URL（可选）
        } = body;
        
        // 确定使用的 API Key（优先级：前端传入 > 环境变量）
        const apiKey = clientApiKey || process.env.AMD_API_KEY;
        
        if (!apiKey) {
            return {
                statusCode: 400,
                headers: {
                    'Access-Control-Allow-Origin': '*',
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ 
                    error: 'API Key 未提供',
                    message: '请在请求中提供 apiKey，或在 Netlify 环境变量中配置 AMD_API_KEY'
                })
            };
        }
        
        // 确定端点配置
        let endpointConfig;
        if (customUrl) {
            // 使用自定义 URL
            endpointConfig = {
                url: customUrl,
                format: 'openai',
                authType: 'bearer'
            };
        } else if (endpoint && PRESET_ENDPOINTS[endpoint]) {
            // 使用预置端点
            endpointConfig = PRESET_ENDPOINTS[endpoint];
        } else {
            // 默认使用 AMD On-Prem
            endpointConfig = PRESET_ENDPOINTS['amd-onprem'];
        }
        
        console.log('代理请求:', {
            endpoint: endpoint || 'amd-onprem',
            url: endpointConfig.url,
            model: model,
            format: endpointConfig.format,
            hasApiKey: !!apiKey
        });
        
        // 构建请求
        const systemPrompt = buildSystemPrompt(performanceData);
        const requestBody = buildRequestBody(endpointConfig.format, model, systemPrompt, messages);
        const headers = buildHeaders(endpointConfig.authType, apiKey);
        
        // 调用 API
        const response = await fetch(endpointConfig.url, {
            method: 'POST',
            headers: headers,
            body: JSON.stringify(requestBody)
        });

        if (!response.ok) {
            const errorText = await response.text();
            console.error('API Error:', response.status, errorText);
            return {
                statusCode: response.status,
                headers: {
                    'Access-Control-Allow-Origin': '*',
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ 
                    error: 'API 调用失败', 
                    status: response.status,
                    details: errorText.substring(0, 500)
                })
            };
        }

        const data = await response.json();
        const normalizedData = normalizeResponse(endpointConfig.format, data);
        
        return {
            statusCode: 200,
            headers: {
                'Access-Control-Allow-Origin': '*',
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(normalizedData)
        };

    } catch (error) {
        console.error('Function error:', error);
        return {
            statusCode: 500,
            headers: {
                'Access-Control-Allow-Origin': '*',
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ error: '服务器错误', message: error.message })
        };
    }
};
