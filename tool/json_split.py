#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
JSON切割工具

支持将大的JSON数组按指定大小分割成多个小文件

用法:
    python json_split.py input.json --size 200
    python json_split.py input.json --size 100 --output-dir output/
    python json_split.py input.json --size 50 --prefix chunk_
"""

import json
import sys
import argparse
import os
from typing import List, Dict, Any, Union, Optional, Sequence
from pathlib import Path


class JSONSplitter:
    """JSON切割器"""
    
    def __init__(self, chunk_size: int = 200, output_dir: str = ".", prefix: str = "chunk_"):
        self.chunk_size = chunk_size
        self.output_dir = Path(output_dir)
        self.prefix = prefix
        
        # 确保输出目录存在
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def split_json_array(self, data: List[Any]) -> List[List[Any]]:
        """
        将JSON数组按指定大小分割
        
        Args:
            data: 要分割的JSON数组
            
        Returns:
            分割后的数组列表
        """
        chunks = []
        for i in range(0, len(data), self.chunk_size):
            chunk = data[i:i + self.chunk_size]
            chunks.append(chunk)
        return chunks
    
    def split_json_object_by_key(self, data: Dict[str, Any], key: str) -> List[Dict[str, Any]]:
        """
        根据指定键值分割JSON对象
        
        Args:
            data: 要分割的JSON对象
            key: 包含数组的键名
            
        Returns:
            分割后的对象列表
        """
        if key not in data:
            raise ValueError(f"键 '{key}' 在JSON对象中不存在")
        
        array_data = data[key]
        if not isinstance(array_data, list):
            raise ValueError(f"键 '{key}' 对应的值不是数组")
        
        chunks = self.split_json_array(array_data)
        result = []
        
        for chunk in chunks:
            # 复制原对象，替换指定键的值
            new_obj = data.copy()
            new_obj[key] = chunk
            result.append(new_obj)
        
        return result
    
    def save_chunks(self, chunks: Sequence[Union[List[Any], Dict[str, Any]]], 
                   input_filename: str, indent: int = 2) -> List[str]:
        """
        保存分割后的数据块到文件
        
        Args:
            chunks: 分割后的数据块
            input_filename: 输入文件名（用于生成输出文件名）
            indent: JSON缩进
            
        Returns:
            生成的文件路径列表
        """
        input_path = Path(input_filename)
        base_name = input_path.stem  # 不包含扩展名的文件名
        extension = input_path.suffix or '.json'
        
        output_files = []
        
        for i, chunk in enumerate(chunks, 1):
            # 生成输出文件名
            output_filename = f"{self.prefix}{base_name}_{i:03d}{extension}"
            output_path = self.output_dir / output_filename
            
            # 保存文件
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(chunk, f, indent=indent, ensure_ascii=False)
            
            output_files.append(str(output_path))
            print(f"已生成: {output_path} (包含 {len(chunk)} 个项目)")
        
        return output_files
    
    def split_file(self, input_file: str, target_key: Optional[str] = None, 
                  indent: int = 2, dry_run: bool = False) -> List[str]:
        """
        分割JSON文件
        
        Args:
            input_file: 输入文件路径
            target_key: 目标键名（对于对象类型）
            indent: JSON缩进
            dry_run: 是否只预览不实际保存
            
        Returns:
            生成的文件路径列表
        """
        # 读取输入文件
        with open(input_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # 根据数据类型进行分割
        if isinstance(data, list):
            print(f"检测到JSON数组，共 {len(data)} 个项目")
            chunks = self.split_json_array(data)
        elif isinstance(data, dict):
            if target_key:
                print(f"按键 '{target_key}' 分割JSON对象")
                chunks = self.split_json_object_by_key(data, target_key)
            else:
                # 自动检测包含数组的键
                array_keys = [k for k, v in data.items() if isinstance(v, list)]
                if len(array_keys) == 1:
                    target_key = array_keys[0]
                    print(f"自动检测到数组键: '{target_key}'，共 {len(data[target_key])} 个项目")
                    chunks = self.split_json_object_by_key(data, target_key)
                elif len(array_keys) > 1:
                    print(f"检测到多个数组键: {array_keys}")
                    print("请使用 --key 参数指定要分割的键")
                    return []
                else:
                    print("未找到可分割的数组")
                    return []
        else:
            print("不支持的JSON数据类型，只支持数组或包含数组的对象")
            return []
        
        total_chunks = len(chunks)
        print(f"将分割为 {total_chunks} 个文件，每个文件最多 {self.chunk_size} 个项目")
        
        if dry_run:
            print("\n预览模式 - 不会实际生成文件:")
            for i, chunk in enumerate(chunks, 1):
                filename = f"{self.prefix}{Path(input_file).stem}_{i:03d}.json"
                size = len(chunk) if isinstance(chunk, list) else len(chunk.get(target_key, []))
                print(f"  {filename} - {size} 个项目")
            return []
        
        # 保存分割后的文件
        return self.save_chunks(chunks, input_file, indent)
    
    def merge_files(self, pattern: str, output_file: str, 
                   target_key: Optional[str] = None, indent: int = 2) -> str:
        """
        合并分割的文件
        
        Args:
            pattern: 文件名模式（支持通配符）
            output_file: 输出文件路径
            target_key: 目标键名（如果原始是对象类型）
            indent: JSON缩进
            
        Returns:
            输出文件路径
        """
        import glob
        
        files = sorted(glob.glob(pattern))
        if not files:
            raise ValueError(f"未找到匹配的文件: {pattern}")
        
        print(f"找到 {len(files)} 个文件进行合并")
        
        merged_data = []
        first_obj_template = None
        
        for file_path in files:
            print(f"处理: {file_path}")
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            if isinstance(data, list):
                merged_data.extend(data)
            elif isinstance(data, dict):
                if target_key:
                    if target_key in data:
                        merged_data.extend(data[target_key])
                        if first_obj_template is None:
                            first_obj_template = {k: v for k, v in data.items() if k != target_key}
                else:
                    # 自动检测数组键
                    array_keys = [k for k, v in data.items() if isinstance(v, list)]
                    if array_keys:
                        key = array_keys[0]
                        merged_data.extend(data[key])
                        if first_obj_template is None:
                            target_key = key
                            first_obj_template = {k: v for k, v in data.items() if k != key}
        
        # 根据原始结构保存
        if first_obj_template is not None and target_key:
            # 原始是对象结构
            result = first_obj_template.copy()
            result[target_key] = merged_data
        else:
            # 原始是数组结构
            result = merged_data
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(result, f, indent=indent, ensure_ascii=False)
        
        print(f"合并完成: {output_file} (共 {len(merged_data)} 个项目)")
        return output_file


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description='JSON切割和合并工具',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 分割JSON数组为每200个一组
  python json_split.py data.json --size 200
  
  # 分割JSON对象中的特定数组
  python json_split.py api-docs.json --size 100 --key paths
  
  # 指定输出目录和前缀
  python json_split.py large.json --size 50 --output-dir chunks/ --prefix part_
  
  # 预览分割结果（不实际生成文件）
  python json_split.py data.json --size 200 --dry-run
  
  # 合并分割的文件
  python json_split.py --merge "chunk_*.json" --output merged.json
        """
    )
    
    # 主要操作参数
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('input_file', nargs='?', help='输入的JSON文件路径')
    group.add_argument('--merge', metavar='PATTERN', help='合并文件模式（支持通配符）')
    
    # 分割参数
    parser.add_argument('--size', type=int, default=200, help='每个分块的大小（默认200）')
    parser.add_argument('--key', help='要分割的数组键名（对于JSON对象）')
    parser.add_argument('--output-dir', default='.', help='输出目录（默认当前目录）')
    parser.add_argument('--prefix', default='chunk_', help='输出文件前缀（默认"chunk_"）')
    parser.add_argument('--indent', type=int, default=2, help='JSON缩进（默认2）')
    parser.add_argument('--dry-run', action='store_true', help='预览模式，不实际生成文件')
    
    # 合并参数
    parser.add_argument('--output', help='合并时的输出文件路径')
    
    args = parser.parse_args()
    
    try:
        if args.merge:
            # 合并模式
            if not args.output:
                print("错误: 合并模式需要指定 --output 参数")
                sys.exit(1)
            
            splitter = JSONSplitter()
            splitter.merge_files(args.merge, args.output, args.key, args.indent)
        else:
            # 分割模式
            if not args.input_file:
                print("错误: 请指定输入文件")
                sys.exit(1)
            
            if not os.path.exists(args.input_file):
                print(f"错误: 文件不存在 '{args.input_file}'")
                sys.exit(1)
            
            splitter = JSONSplitter(
                chunk_size=args.size,
                output_dir=args.output_dir,
                prefix=args.prefix
            )
            
            output_files = splitter.split_file(
                args.input_file,
                target_key=args.key,
                indent=args.indent,
                dry_run=args.dry_run
            )
            
            if output_files:
                print(f"\n分割完成！生成了 {len(output_files)} 个文件")
                print(f"输出目录: {args.output_dir}")
    
    except FileNotFoundError as e:
        print(f"错误: 文件不存在 - {e}")
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"错误: JSON解析失败 - {e}")
        sys.exit(1)
    except ValueError as e:
        print(f"错误: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"错误: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()