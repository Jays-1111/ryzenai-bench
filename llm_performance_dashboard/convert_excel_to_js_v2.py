#!/usr/bin/env python3
"""
Excel to JavaScript数据转换脚本 v2.0
正确处理横向多版本、纵向多平台的复杂Excel布局

改进点：
1. 自动检测不同版本的列位置
2. 分别解析每个版本块的数据
3. 添加数据验证和统计报告
4. 支持更灵活的Excel格式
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
    """表示一个版本数据块"""
    version: str
    start_col: int
    model_name: str = ""


def extract_base_model_name(full_model_name: str) -> str:
    """
    从完整模型名称中提取基础模型名称
    例如:
      Llama-3.1-8B-awq-g128-int4-asym-bf16-onnx-ryzen-strix -> Llama-3.1-8B
      Llama-3.1-8B-onnx-ryzenai-npu -> Llama-3.1-8B
      Qwen2.5-7B-Instruct-awq-g128-int4-asym-bf16-onnx-ryzen-strix -> Qwen2.5-7B-Instruct
      Qwen2.5-7B-Instruct-onnx-ryzenai-npu -> Qwen2.5-7B-Instruct
    """
    # Remove common suffixes
    suffixes_to_remove = [
        '-awq-g128-int4-asym-bf16-onnx-ryzen-strix',
        '-awq-g128-int4-asym-bf16-onnx-ryzen-stri',
        '-onnx-ryzenai-npu',
        '-onnx-ryzen-strix',
        '-awq-g128-int4-asym-bf16',
    ]
    
    result = full_model_name
    for suffix in suffixes_to_remove:
        if result.lower().endswith(suffix.lower()):
            result = result[:-len(suffix)]
            break
    
    # Additional cleanup patterns
    import re
    # Remove trailing -onnx and variations
    result = re.sub(r'-onnx$', '', result, flags=re.IGNORECASE)
    
    return result
    
    
@dataclass
class PlatformBlock:
    """表示一个平台数据块"""
    platform: str
    start_row: int
    end_row: int


def detect_version_blocks(df: pd.DataFrame) -> List[VersionBlock]:
    """检测Excel中所有版本块的位置"""
    version_blocks = []
    
    # 扫描第一行，查找版本标记
    first_row = df.iloc[0] if len(df) > 0 else pd.Series()
    
    for col_idx, cell in enumerate(first_row):
        if pd.isna(cell):
            continue
        cell_str = str(cell)
        
        # 检测版本标记
        version = None
        if 'RyzenAI-1.7' in cell_str or 'Ryzen-AI-1.7' in cell_str:
            version = "1.7"
        elif 'RyzenAI-1.6' in cell_str or 'Ryzen-AI-1.6' in cell_str:
            version = "1.6"
        elif 'RyzenAI-1.5' in cell_str or 'Ryzen-AI-1.5' in cell_str:
            version = "1.5"
            
        if version:
            version_blocks.append(VersionBlock(version=version, start_col=col_idx))
    
    # 如果没有在第一行找到，扫描所有单元格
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
    
    # 获取每个版本块的模型名称
    for vb in version_blocks:
        for row_idx in range(min(5, len(df))):
            cell = df.iloc[row_idx, vb.start_col]
            if pd.isna(cell):
                continue
            cell_str = str(cell)
            if '-onnx-' in cell_str and ('ryzenai' in cell_str.lower() or 'ryzen' in cell_str.lower()):
                vb.model_name = cell_str.strip()
                break
    
    return sorted(version_blocks, key=lambda x: x.start_col)


def detect_platform_sections(df: pd.DataFrame, col: int) -> List[Tuple[str, int]]:
    """检测某一列中的平台标记位置"""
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


def parse_version_block(df: pd.DataFrame, version_block: VersionBlock, sheet_name: str) -> List[Dict]:
    """解析单个版本块的数据"""
    data_list = []
    col = version_block.start_col
    
    # 检测平台位置
    platforms = detect_platform_sections(df, col)
    
    if not platforms:
        print(f"  Warning: No platform markers found in column {col}")
        return data_list
    
    # 确定模型名称
    model_name = version_block.model_name
    if not model_name:
        # 从sheet名称构造
        model_name = f"{sheet_name}-onnx-ryzenai-npu"
    
    # 解析每个平台的数据
    for i, (platform, start_row) in enumerate(platforms):
        # 确定该平台数据的结束行
        if i + 1 < len(platforms):
            end_row = platforms[i + 1][1]
        else:
            end_row = len(df)
        
        # 解析数据行
        for row_idx in range(start_row + 1, end_row):
            try:
                row = df.iloc[row_idx]
                first_val = row.iloc[col]
                
                # 检查是否是数据行（第一个值是有效的prompt长度）
                if pd.isna(first_val):
                    continue
                    
                try:
                    prompt = int(float(first_val))
                except (ValueError, TypeError):
                    continue
                    
                if prompt not in [128, 256, 512, 1024, 2048, 3072, 4096]:
                    continue
                
                # 读取其他列的数据
                output_val = row.iloc[col + 1] if col + 1 < len(row) else None
                ttft_val = row.iloc[col + 2] if col + 2 < len(row) else None
                speed_val = row.iloc[col + 3] if col + 3 < len(row) else None
                e2e_val = row.iloc[col + 4] if col + 4 < len(row) else None
                mem_val = row.iloc[col + 5] if col + 5 < len(row) else None
                
                # 验证数据
                if any(pd.isna(v) for v in [output_val, ttft_val, speed_val, e2e_val, mem_val]):
                    continue
                
                output = int(float(output_val))
                ttft = float(ttft_val)
                token_speed = float(speed_val)
                e2e = float(e2e_val)
                memory = float(mem_val)
                
                # 数据范围验证
                if not (0 < ttft < 100 and 0 < token_speed < 100 and 0 < e2e < 2000 and 0 < memory < 50):
                    continue
                
                # Extract base model name for filtering
                base_model = extract_base_model_name(model_name)
                
                record = {
                    'model': model_name,
                    'baseModel': base_model,
                    'mode': 'NPU',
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
                
            except (ValueError, TypeError, IndexError) as e:
                continue
    
    return data_list


def parse_sheet(df: pd.DataFrame, sheet_name: str) -> List[Dict]:
    """解析整个sheet的数据"""
    all_data = []
    
    # 检测版本块
    version_blocks = detect_version_blocks(df)
    
    if not version_blocks:
        print(f"  Warning: No version blocks detected in sheet '{sheet_name}'")
        return all_data
    
    print(f"  Detected {len(version_blocks)} version blocks:")
    for vb in version_blocks:
        print(f"    - Version {vb.version} (col {vb.start_col}): {vb.model_name or 'unknown model'}")
    
    # Parse each version block
    for vb in version_blocks:
        block_data = parse_version_block(df, vb, sheet_name)
        all_data.extend(block_data)
        print(f"    Version {vb.version}: found {len(block_data)} records")
    
    return all_data


def generate_statistics(data: List[Dict]) -> Dict:
    """生成数据统计信息"""
    stats = {
        'total_records': len(data),
        'models': defaultdict(int),
        'versions': defaultdict(int),
        'platforms': defaultdict(int),
        'model_version_matrix': defaultdict(lambda: defaultdict(int))
    }
    
    for record in data:
        stats['models'][record['model']] += 1
        stats['versions'][record['version']] += 1
        stats['platforms'][record['platform']] += 1
        stats['model_version_matrix'][record['model']][record['version']] += 1
    
    return stats


def print_statistics(stats: Dict):
    """Print statistics"""
    print("\n" + "="*60)
    print("Data Statistics Report")
    print("="*60)
    
    print(f"\nTotal records: {stats['total_records']}")
    
    print(f"\nVersion distribution:")
    for version, count in sorted(stats['versions'].items()):
        print(f"  - {version}: {count} records")
    
    print(f"\nPlatform distribution:")
    for platform, count in sorted(stats['platforms'].items()):
        print(f"  - {platform}: {count} records")
    
    print(f"\nTotal models: {len(stats['models'])}")
    
    print(f"\nModel-Version Matrix:")
    print(f"{'Model Name':<50} | 1.5 | 1.6 | 1.7 |")
    print("-" * 70)
    for model in sorted(stats['model_version_matrix'].keys()):
        versions = stats['model_version_matrix'][model]
        v15 = versions.get('1.5', 0)
        v16 = versions.get('1.6', 0)
        v17 = versions.get('1.7', 0)
        model_short = model[:48] + '..' if len(model) > 50 else model
        print(f"{model_short:<50} | {v15:>3} | {v16:>3} | {v17:>3} |")


def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    excel_path = os.path.join(script_dir, '..', 'OGA_Test-NPU.xlsx')
    output_path = os.path.join(script_dir, 'data.js')
    
    print("="*60)
    print("Excel to JavaScript Converter v2.0")
    print("="*60)
    print(f"\nInput file: {excel_path}")
    print(f"Output file: {output_path}")
    
    if not os.path.exists(excel_path):
        print(f"\nError: Excel file not found {excel_path}")
        return
    
    xl = pd.ExcelFile(excel_path)
    
    print(f"\nFound {len(xl.sheet_names)} worksheets")
    
    all_data = []
    
    for sheet_name in xl.sheet_names:
        if sheet_name == 'Info':
            print(f"\nSkipping: {sheet_name}")
            continue
            
        print(f"\nProcessing: {sheet_name}")
        df = pd.read_excel(xl, sheet_name=sheet_name, header=None)
        sheet_data = parse_sheet(df, sheet_name)
        all_data.extend(sheet_data)
    
    stats = generate_statistics(all_data)
    print_statistics(stats)
    
    js_content = """// AMD Ryzen AI LLM Performance Data - Auto-generated from Excel
// Generated: auto-generated
// Script: convert_excel_to_js_v2.py
const LLM_DATA = { npuData: """
    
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
    print(f"[OK] Total {len(all_data)} records")


if __name__ == '__main__':
    main()
