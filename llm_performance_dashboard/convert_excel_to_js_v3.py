#!/usr/bin/env python3
"""
Excel to JavaScript数据转换脚本 v3.0
支持同时处理 NPU 和 Hybrid 两种模式的数据

改进点：
1. 同时读取 NPU 和 Hybrid 两个Excel文件
2. 每条记录添加 mode 字段
3. 合并输出为 allData 统一数组
4. 支持 baseModel 提取
"""
import pandas as pd
import re
import json
import os
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass
from collections import defaultdict


@dataclass
class VersionBlock:
    """Version data block"""
    version: str
    start_col: int
    model_name: str = ""


def normalize_base_model_name(name: str) -> str:
    """标准化 baseModel 命名格式
    
    将不同变体统一为相同格式：
    - Qwen-2.5-1.5B-Instruct → Qwen2.5-1.5B-Instruct
    - Qwen-2.5_1.5B_Instruct → Qwen2.5-1.5B-Instruct
    - Llama-3.2-1B → Llama-3.2-1B
    """
    result = name
    
    # 统一下划线为连字符
    result = result.replace('_', '-')
    
    # 标准化 Qwen 模型命名
    # Qwen-2.5 → Qwen2.5
    result = re.sub(r'Qwen-(\d)', r'Qwen\1', result, flags=re.IGNORECASE)
    
    # 标准化 Llama 模型命名 (保持 Llama-3.2 格式)
    # 不需要修改
    
    # 标准化 Phi 模型命名
    # Phi-3.5 保持原样
    
    # 移除重复的连字符
    while '--' in result:
        result = result.replace('--', '-')
    
    return result


def extract_base_model_name(full_model_name: str) -> str:
    """Extract base model name from full model name
    
    处理多种模型命名格式，提取通用的基础模型名
    例如: 
    - Qwen2.5-7B-Instruct-onnx-ryzenai-npu -> Qwen2.5-7B-Instruct
    - llama-2-7B-hf-awq-g128-int4-asym-bf16-onnx-ryzen-strix -> llama-2-7B-hf
    - Phi-3-mini-4k-instruct-onnx-ryzenai-1.7-hybrid -> Phi-3-mini-4k-instruct
    """
    result = full_model_name
    
    # 方法1: 使用正则表达式识别常见的后缀模式
    # 这些模式从最长匹配到最短匹配
    suffix_patterns = [
        # Hybrid 模式后缀
        r'-awq-uint4-asym-g128-lmhead-g32-fp16-onnx-hybrid$',
        r'-awq-g128-int4-asym-bf16-onnx-ryzen-strix$',
        r'-awq-g128-int4-asym-bf16-onnx-ryzen-stri$',
        r'-awq-g128-int4-asym-bf16-onnx-ryzenai-npu$',
        r'-onnx-ryzenai-1\.[0-9]-hybrid$',
        r'-onnx-ryzenai-hybrid$',
        r'-onnx-hybrid$',
        # NPU 模式后缀
        r'-awq-g128-int4-asym-bf16-onnx-ryzen-strix-npu$',
        r'-onnx-ryzenai-1\.[0-9]-npu$',
        r'-onnx-ryzenai-npu$',
        r'-onnx-ryzen-strix-npu$',
        r'-onnx-ryzen-strix$',
        r'-onnx-npu$',
        # 通用后缀
        r'-awq-g128-int4-asym-bf16$',
        r'-awq-g128-int4-.*$',
        r'-onnx-ryzenai-[0-9.]+$',
        r'-onnx-ryzenai$',
        r'-onnx$',
    ]
    
    for pattern in suffix_patterns:
        new_result = re.sub(pattern, '', result, flags=re.IGNORECASE)
        if new_result != result:
            result = new_result
            break
    
    # 方法2: 如果还包含 -onnx- 或 -awq-，使用分词方式
    if '-onnx-' in result.lower() or '-awq-' in result.lower():
        # 找到第一个 -onnx- 或 -awq- 的位置
        lower = result.lower()
        onnx_pos = lower.find('-onnx-')
        awq_pos = lower.find('-awq-')
        
        if onnx_pos > 0 and awq_pos > 0:
            cut_pos = min(onnx_pos, awq_pos)
        elif onnx_pos > 0:
            cut_pos = onnx_pos
        elif awq_pos > 0:
            cut_pos = awq_pos
        else:
            cut_pos = -1
        
        if cut_pos > 0:
            result = result[:cut_pos]
    
    # 清理末尾的分隔符
    result = result.rstrip('-_')
    
    # 标准化命名格式
    result = normalize_base_model_name(result)
    
    return result


def detect_version_blocks(df: pd.DataFrame, mode: str) -> List[VersionBlock]:
    """Detect version blocks in Excel"""
    version_blocks = []
    
    first_row = df.iloc[0] if len(df) > 0 else pd.Series()
    
    for col_idx, cell in enumerate(first_row):
        if pd.isna(cell):
            continue
        cell_str = str(cell)
        
        version = None
        if 'RyzenAI-1.7' in cell_str or 'Ryzen-AI-1.7' in cell_str:
            version = "1.7"
        elif 'RyzenAI-1.6' in cell_str or 'Ryzen-AI-1.6' in cell_str:
            version = "1.6"
        elif 'RyzenAI-1.5' in cell_str or 'Ryzen-AI-1.5' in cell_str:
            version = "1.5"
            
        if version:
            version_blocks.append(VersionBlock(version=version, start_col=col_idx))
    
    if not version_blocks:
        for col_idx in range(len(df.columns)):
            for row_idx in range(min(5, len(df))):
                cell = df.iloc[row_idx, col_idx]
                if pd.isna(cell):
                    continue
                cell_str = str(cell)
                
                version = None
                if 'RyzenAI-1.7' in cell_str or 'Ryzen-AI-1.7' in cell_str:
                    version = "1.7"
                elif 'RyzenAI-1.6' in cell_str or 'Ryzen-AI-1.6' in cell_str:
                    version = "1.6"
                elif 'RyzenAI-1.5' in cell_str or 'Ryzen-AI-1.5' in cell_str:
                    version = "1.5"
                    
                if version and not any(vb.version == version for vb in version_blocks):
                    version_blocks.append(VersionBlock(version=version, start_col=col_idx))
    
    for vb in version_blocks:
        for row_idx in range(min(5, len(df))):
            cell = df.iloc[row_idx, vb.start_col]
            if pd.isna(cell):
                continue
            cell_str = str(cell)
            if '-onnx-' in cell_str or '-onnx' in cell_str.lower():
                if 'ryzenai' in cell_str.lower() or 'ryzen' in cell_str.lower() or 'hybrid' in cell_str.lower():
                    vb.model_name = cell_str.strip()
                    break
    
    return sorted(version_blocks, key=lambda x: x.start_col)


def detect_platform_sections(df: pd.DataFrame, col: int) -> List[Tuple[str, int]]:
    """Detect platform sections in a column"""
    platforms = []
    
    for row_idx in range(len(df)):
        cell = df.iloc[row_idx, col]
        if pd.isna(cell):
            continue
        cell_str = str(cell)
        
        if 'Platform:' in cell_str:
            if 'Strix Point' in cell_str:
                platforms.append(('Strix Point', row_idx))
            elif 'Strix Halo' in cell_str:
                platforms.append(('Strix Halo', row_idx))
            elif 'Krackan' in cell_str:
                platforms.append(('Krackan', row_idx))
    
    return platforms


def parse_version_block(df: pd.DataFrame, version_block: VersionBlock, sheet_name: str, mode: str) -> List[Dict]:
    """Parse a single version block"""
    data_list = []
    col = version_block.start_col
    
    platforms = detect_platform_sections(df, col)
    
    if not platforms:
        return data_list
    
    model_name = version_block.model_name
    if not model_name:
        suffix = '-onnx-ryzenai-hybrid' if mode == 'Hybrid' else '-onnx-ryzenai-npu'
        model_name = f"{sheet_name.strip()}{suffix}"
    
    for i, (platform, start_row) in enumerate(platforms):
        if i + 1 < len(platforms):
            end_row = platforms[i + 1][1]
        else:
            end_row = len(df)
        
        for row_idx in range(start_row + 1, end_row):
            try:
                row = df.iloc[row_idx]
                first_val = row.iloc[col]
                
                if pd.isna(first_val):
                    continue
                    
                try:
                    prompt = int(float(first_val))
                except (ValueError, TypeError):
                    continue
                    
                if prompt not in [128, 256, 512, 1024, 2048, 3072, 4096]:
                    continue
                
                output_val = row.iloc[col + 1] if col + 1 < len(row) else None
                ttft_val = row.iloc[col + 2] if col + 2 < len(row) else None
                speed_val = row.iloc[col + 3] if col + 3 < len(row) else None
                e2e_val = row.iloc[col + 4] if col + 4 < len(row) else None
                mem_val = row.iloc[col + 5] if col + 5 < len(row) else None
                
                if any(pd.isna(v) for v in [output_val, ttft_val, speed_val, e2e_val, mem_val]):
                    continue
                
                output = int(float(output_val))
                ttft = float(ttft_val)
                token_speed = float(speed_val)
                e2e = float(e2e_val)
                memory = float(mem_val)
                
                if not (0 < ttft < 100 and 0 < token_speed < 200 and 0 < e2e < 2000 and 0 < memory < 50):
                    continue
                
                base_model = extract_base_model_name(model_name)
                
                record = {
                    'model': model_name,
                    'baseModel': base_model,
                    'mode': mode,
                    'platform': platform,
                    'version': version_block.version,
                    'prompt': prompt,
                    'output': output,
                    'ttft': round(ttft, 2),
                    'tokenSpeed': round(token_speed, 2),
                    'e2e': round(e2e, 2),
                    'memory': round(memory, 2)
                }
                data_list.append(record)
                
            except (ValueError, TypeError, IndexError):
                continue
    
    return data_list


def parse_sheet(df: pd.DataFrame, sheet_name: str, mode: str) -> List[Dict]:
    """Parse entire sheet"""
    all_data = []
    
    version_blocks = detect_version_blocks(df, mode)
    
    if not version_blocks:
        return all_data
    
    print(f"  Detected {len(version_blocks)} version blocks")
    
    for vb in version_blocks:
        block_data = parse_version_block(df, vb, sheet_name, mode)
        all_data.extend(block_data)
        print(f"    Version {vb.version}: {len(block_data)} records")
    
    return all_data


def parse_excel_file(excel_path: str, mode: str) -> List[Dict]:
    """Parse an entire Excel file"""
    if not os.path.exists(excel_path):
        print(f"  Warning: File not found {excel_path}")
        return []
    
    xl = pd.ExcelFile(excel_path)
    all_data = []
    
    for sheet_name in xl.sheet_names:
        if sheet_name.strip().lower() == 'info':
            continue
            
        print(f"  Processing: {sheet_name}")
        df = pd.read_excel(xl, sheet_name=sheet_name, header=None)
        sheet_data = parse_sheet(df, sheet_name, mode)
        all_data.extend(sheet_data)
    
    return all_data


def generate_statistics(data: List[Dict]) -> Dict:
    """Generate statistics"""
    stats = {
        'total_records': len(data),
        'modes': defaultdict(int),
        'versions': defaultdict(int),
        'platforms': defaultdict(int),
        'base_models': set()
    }
    
    for record in data:
        stats['modes'][record['mode']] += 1
        stats['versions'][record['version']] += 1
        stats['platforms'][record['platform']] += 1
        stats['base_models'].add(record['baseModel'])
    
    return stats


def print_statistics(stats: Dict):
    """Print statistics"""
    print("\n" + "=" * 60)
    print("Data Statistics Report")
    print("=" * 60)
    
    print(f"\nTotal records: {stats['total_records']}")
    
    print(f"\nMode distribution:")
    for mode, count in sorted(stats['modes'].items()):
        print(f"  - {mode}: {count} records")
    
    print(f"\nVersion distribution:")
    for version, count in sorted(stats['versions'].items()):
        print(f"  - {version}: {count} records")
    
    print(f"\nPlatform distribution:")
    for platform, count in sorted(stats['platforms'].items()):
        print(f"  - {platform}: {count} records")
    
    print(f"\nUnique base models: {len(stats['base_models'])}")


def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    npu_excel = os.path.join(script_dir, '..', 'OGA_Test-NPU.xlsx')
    hybrid_excel = os.path.join(script_dir, '..', 'OGA_Test-Hybrid.xlsx')
    output_path = os.path.join(script_dir, 'data.js')
    
    print("=" * 60)
    print("Excel to JavaScript Converter v3.0")
    print("Supports NPU + Hybrid data")
    print("=" * 60)
    
    all_data = []
    
    # Parse NPU data
    print(f"\n[NPU] Processing: {npu_excel}")
    if os.path.exists(npu_excel):
        npu_data = parse_excel_file(npu_excel, 'NPU')
        all_data.extend(npu_data)
        print(f"[NPU] Total: {len(npu_data)} records")
    else:
        print(f"[NPU] File not found, skipping")
    
    # Parse Hybrid data
    print(f"\n[Hybrid] Processing: {hybrid_excel}")
    if os.path.exists(hybrid_excel):
        hybrid_data = parse_excel_file(hybrid_excel, 'Hybrid')
        all_data.extend(hybrid_data)
        print(f"[Hybrid] Total: {len(hybrid_data)} records")
    else:
        print(f"[Hybrid] File not found, skipping")
    
    # Generate statistics
    stats = generate_statistics(all_data)
    print_statistics(stats)
    
    # Generate JavaScript file
    js_content = """// AMD Ryzen AI LLM Performance Data - Auto-generated from Excel
// Generated: auto-generated
// Script: convert_excel_to_js_v3.py
// Supports: NPU + Hybrid modes
const LLM_DATA = { allData: """
    
    js_content += json.dumps(all_data, indent=2)
    js_content += """ };

// Export data
if (typeof module !== 'undefined' && module.exports) {
    module.exports = LLM_DATA;
}
"""
    
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(js_content)
    
    print(f"\n[OK] Generated {output_path}")
    print(f"[OK] Total {len(all_data)} records (NPU + Hybrid)")


if __name__ == '__main__':
    main()
