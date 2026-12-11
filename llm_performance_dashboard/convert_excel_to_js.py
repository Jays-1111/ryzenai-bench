#!/usr/bin/env python3
"""
Excel to JavaScript数据转换脚本
自动从OGA_Test-NPU.xlsx读取数据并生成data.js
"""
import pandas as pd
import re
import json

def parse_sheet(df, sheet_name):
    """解析单个sheet的数据"""
    data_list = []
    current_platform = None
    current_version = None
    current_model = None
    
    for idx, row in df.iterrows():
        row_str = ' '.join([str(x) for x in row.values if pd.notna(x)])
        
        # 检测版本
        if 'Ryzen-AI-1.7' in row_str or 'RyzenAI-1.7' in row_str:
            current_version = "1.7"
        elif 'Ryzen-AI-1.6' in row_str or 'RyzenAI-1.6' in row_str:
            current_version = "1.6"
        elif 'RyzenAI-1.5' in row_str:
            current_version = "1.5"
            
        # 检测平台
        if 'Platform: Strix Point' in row_str:
            current_platform = "Strix Point"
        elif 'Platform: Strix Halo' in row_str:
            current_platform = "Strix Halo"
        elif 'Platform: Krackan' in row_str:
            current_platform = "Krackan"
            
        # 检测模型名称 (包含-onnx-ryzenai-npu的行)
        if '-onnx-ryzenai-npu' in row_str:
            match = re.search(r'([A-Za-z0-9\.\-_]+onnx-ryzenai-npu)', row_str)
            if match:
                current_model = match.group(1)
        
        # 尝试解析数据行 (第一列是数字)
        try:
            first_val = row.iloc[0]
            if pd.notna(first_val) and isinstance(first_val, (int, float)) and first_val in [128, 512, 1024, 2048, 3072]:
                prompt = int(first_val)
                output = int(row.iloc[1]) if pd.notna(row.iloc[1]) else None
                ttft = float(row.iloc[2]) if pd.notna(row.iloc[2]) else None
                token_speed = float(row.iloc[3]) if pd.notna(row.iloc[3]) else None
                e2e = float(row.iloc[4]) if pd.notna(row.iloc[4]) else None
                memory = float(row.iloc[5]) if pd.notna(row.iloc[5]) else None
                
                if all([current_model, current_platform, current_version, prompt, output, ttft, token_speed, e2e, memory]):
                    data_list.append({
                        'model': current_model,
                        'mode': 'NPU',
                        'platform': current_platform,
                        'version': current_version,
                        'prompt': prompt,
                        'output': output,
                        'ttft': round(ttft, 2),
                        'tokenSpeed': round(token_speed, 2),
                        'e2e': round(e2e, 2),
                        'memory': round(memory, 2)
                    })
        except (ValueError, TypeError, IndexError):
            continue
    
    return data_list

def main():
    import os
    script_dir = os.path.dirname(os.path.abspath(__file__))
    excel_path = os.path.join(script_dir, '..', 'OGA_Test-NPU.xlsx')
    output_path = os.path.join(script_dir, 'data.js')
    xl = pd.ExcelFile(excel_path)
    
    all_data = []
    
    for sheet_name in xl.sheet_names:
        if sheet_name == 'Info':
            continue
        print(f"Processing: {sheet_name}")
        df = pd.read_excel(xl, sheet_name=sheet_name, header=None)
        sheet_data = parse_sheet(df, sheet_name)
        all_data.extend(sheet_data)
        print(f"  Found {len(sheet_data)} records")
    
    # 生成JavaScript文件
    js_content = """// AMD Ryzen AI LLM 性能测试数据 - 自动从Excel生成
// 生成时间: auto-generated
const LLM_DATA = { npuData: """
    
    js_content += json.dumps(all_data, indent=2)
    js_content += """ };

// 导出数据
if (typeof module !== 'undefined' && module.exports) {
    module.exports = LLM_DATA;
}
"""
    
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(js_content)
    
    print(f"\n总计 {len(all_data)} 条数据已写入 data.js")
    
    # 统计
    models = set(d['model'] for d in all_data)
    versions = set(d['version'] for d in all_data)
    platforms = set(d['platform'] for d in all_data)
    print(f"模型数: {len(models)}")
    print(f"版本: {versions}")
    print(f"平台: {platforms}")

if __name__ == '__main__':
    main()
