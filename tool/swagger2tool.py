#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Swagger/OpenAPI 文档转换为 MCP 工具格式的转换器

用法:
    python swagger2tool.py api-docs.json output.json
    
    或者:
    python swagger2tool.py api-docs.json  # 输出到 stdout
"""

import json
import sys
import argparse
from typing import Dict, List, Any, Optional
from urllib.parse import urljoin


class SwaggerToMCPConverter:
    """Swagger/OpenAPI 到 MCP 工具格式的转换器"""
    
    def __init__(self):
        self.base_url = ""
        self.global_auth = None
        self.global_headers = {}
    
    def convert(self, swagger_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """转换Swagger文档为MCP工具格式"""
        mcp_tools = []
        
        # 获取基础URL
        self.base_url = self._extract_base_url(swagger_data)
        
        # 获取全局认证和头部信息
        self.global_auth = self._extract_global_auth(swagger_data)
        self.global_headers = self._extract_global_headers(swagger_data)
        
        # 遍历所有路径和方法
        paths = swagger_data.get('paths', {})
        for path, path_item in paths.items():
            for method, operation in path_item.items():
                if method.upper() in ['GET', 'POST', 'PUT', 'DELETE', 'PATCH']:
                    tool = self._convert_operation_to_tool(path, method, operation)
                    if tool:
                        mcp_tools.append(tool)
        
        return mcp_tools
    
    def _extract_base_url(self, swagger_data: Dict[str, Any]) -> str:
        """提取基础URL"""
        # OpenAPI 3.x
        if 'servers' in swagger_data and swagger_data['servers']:
            return swagger_data['servers'][0].get('url', '')
        
        # Swagger 2.x
        scheme = swagger_data.get('schemes', ['https'])[0]
        host = swagger_data.get('host', 'localhost')
        base_path = swagger_data.get('basePath', '')
        
        return f"{scheme}://{host}{base_path}"
    
    def _extract_global_auth(self, swagger_data: Dict[str, Any]) -> Optional[Dict[str, str]]:
        """提取全局认证信息"""
        # 简单的认证提取，可以根据需要扩展
        security_definitions = swagger_data.get('securityDefinitions', {})
        components = swagger_data.get('components', {})
        security_schemes = components.get('securitySchemes', {})
        
        # 合并认证方案
        all_schemes = {**security_definitions, **security_schemes}
        
        for scheme_name, scheme_data in all_schemes.items():
            scheme_type = scheme_data.get('type', '')
            if scheme_type == 'apiKey':
                return {
                    'type': 'apikey',
                    'key': scheme_data.get('name', 'X-API-Key'),
                    'value': 'your-api-key-here'
                }
            elif scheme_type == 'http':
                scheme_scheme = scheme_data.get('scheme', '')
                if scheme_scheme == 'bearer':
                    return {
                        'type': 'bearer',
                        'value': 'your-bearer-token-here'
                    }
                elif scheme_scheme == 'basic':
                    return {
                        'type': 'basic',
                        'value': 'username:password'
                    }
        
        return None
    
    def _extract_global_headers(self, swagger_data: Dict[str, Any]) -> Dict[str, str]:
        """提取全局头部信息"""
        headers = {
            'Accept': 'application/json',
            'User-Agent': 'MCP-Gateway/1.0'
        }
        
        # 可以根据Swagger文档中的信息添加更多默认头部
        return headers
    
    def _convert_operation_to_tool(self, path: str, method: str, operation: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """将单个操作转换为MCP工具"""
        operation_id = operation.get('operationId')
        summary = operation.get('summary', '')
        description = operation.get('description', summary)
        
        # 生成工具名称
        tool_name = operation_id or self._generate_tool_name(path, method)
        
        # 生成显示名称
        display_name = summary or f"{method.upper()} {path}"
        
        # 构建完整URL
        full_url = urljoin(self.base_url, path)
        
        # 转换参数为JSON Schema
        input_schema = self._convert_parameters_to_schema(operation)
        
        # 确定认证类型
        auth_info = self._determine_auth_for_operation(operation)
        
        # 构建头部信息
        headers = dict(self.global_headers)
        if method.upper() in ['POST', 'PUT', 'PATCH']:
            headers['Content-Type'] = 'application/json'
        
        # 生成标签
        tags = operation.get('tags', [])
        if not tags:
            tags = [self._extract_tag_from_path(path)]
        
        tool = {
            'name': tool_name,
            'displayName': display_name,
            'url': full_url,
            'integration_type': 'REST',
            'request_type': method.upper(),
            'description': description,
            'headers': headers,
            'input_schema': input_schema,
            'tags': tags
        }
        
        # 添加认证信息
        if auth_info:
            tool.update(auth_info)
        
        return tool
    
    def _generate_tool_name(self, path: str, method: str) -> str:
        """根据路径和方法生成工具名称"""
        # 清理路径，移除参数
        clean_path = path.replace('/', '-').replace('{', '').replace('}', '')
        if clean_path.startswith('-'):
            clean_path = clean_path[1:]
        if clean_path.endswith('-'):
            clean_path = clean_path[:-1]
        
        return f"{method.lower()}-{clean_path}".replace('--', '-')
    
    def _convert_parameters_to_schema(self, operation: Dict[str, Any]) -> Dict[str, Any]:
        """将参数转换为JSON Schema"""
        schema = {
            'type': 'object',
            'properties': {},
            'required': []
        }
        
        parameters = operation.get('parameters', [])
        
        # 处理路径参数、查询参数等
        for param in parameters:
            param_name = param.get('name')
            param_type = param.get('type', 'string')
            param_description = param.get('description', '')
            param_required = param.get('required', False)
            param_in = param.get('in', 'query')
            
            if param_name:
                # 处理body参数
                if param_in == 'body' and 'schema' in param:
                    body_schema = param['schema']
                    if body_schema.get('type') == 'object':
                        # 合并body对象的属性
                        body_properties = body_schema.get('properties', {})
                        body_required = body_schema.get('required', [])
                        
                        schema['properties'].update(body_properties)
                        schema['required'].extend(body_required)
                else:
                    # 转换类型
                    json_type = self._convert_swagger_type_to_json_type(param_type)
                    
                    schema['properties'][param_name] = {
                        'type': json_type,
                        'description': param_description
                    }
                    
                    # 添加枚举值
                    if 'enum' in param:
                        schema['properties'][param_name]['enum'] = param['enum']
                    
                    # 添加默认值
                    if 'default' in param:
                        schema['properties'][param_name]['default'] = param['default']
                    
                    if param_required:
                        schema['required'].append(param_name)
        
        # 处理请求体（OpenAPI 3.x）
        request_body = operation.get('requestBody')
        if request_body:
            content = request_body.get('content', {})
            json_content = content.get('application/json')
            if json_content and 'schema' in json_content:
                body_schema = json_content['schema']
                
                # 处理引用
                if '$ref' in body_schema:
                    # 这里简化处理，实际应该解析引用
                    schema['properties']['requestBody'] = {
                        'type': 'object',
                        'description': '请求体对象（引用类型）'
                    }
                    schema['required'].append('requestBody')
                elif body_schema.get('type') == 'object':
                    # 合并属性
                    body_properties = body_schema.get('properties', {})
                    body_required = body_schema.get('required', [])
                    
                    schema['properties'].update(body_properties)
                    schema['required'].extend(body_required)
                else:
                    # 处理非对象类型的请求体
                    body_type = body_schema.get('type', 'object')
                    body_description = body_schema.get('description', '请求体参数')
                    
                    schema['properties']['requestBody'] = {
                        'type': body_type,
                        'description': body_description
                    }
                    if request_body.get('required', False):
                        schema['required'].append('requestBody')
        
        return schema
    
    def _convert_swagger_type_to_json_type(self, swagger_type: str) -> str:
        """转换Swagger类型到JSON Schema类型"""
        type_mapping = {
            'integer': 'integer',
            'number': 'number',
            'string': 'string',
            'boolean': 'boolean',
            'array': 'array',
            'object': 'object'
        }
        return type_mapping.get(swagger_type, 'string')
    
    def _determine_auth_for_operation(self, operation: Dict[str, Any]) -> Optional[Dict[str, str]]:
        """确定操作的认证信息"""
        if self.global_auth:
            auth_type = self.global_auth['type']
            auth_value = self.global_auth['value']
            
            if auth_type == 'bearer':
                return {
                    'auth_type': 'bearer',
                    'auth_value': auth_value
                }
            elif auth_type == 'basic':
                return {
                    'auth_type': 'basic',
                    'auth_value': auth_value
                }
            elif auth_type == 'apikey':
                return {
                    'auth_type': 'authheaders',
                    'auth_value': f"{self.global_auth['key']}: {auth_value}"
                }
        
        return None
    
    def _extract_tag_from_path(self, path: str) -> str:
        """从路径中提取标签"""
        parts = path.strip('/').split('/')
        if parts:
            return parts[0]
        return 'api'


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description='将Swagger/OpenAPI文档转换为MCP工具格式',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python swagger2tool.py api-docs.json output.json
  python swagger2tool.py api-docs.json  # 输出到控制台
        """
    )
    
    parser.add_argument('input_file', help='输入的Swagger/OpenAPI JSON文件路径')
    parser.add_argument('output_file', nargs='?', help='输出的JSON文件路径（可选，默认输出到控制台）')
    parser.add_argument('--indent', type=int, default=2, help='JSON输出缩进（默认2）')
    parser.add_argument('--base-url', help='覆盖基础URL')
    
    args = parser.parse_args()
    
    try:
        # 读取输入文件
        with open(args.input_file, 'r', encoding='utf-8') as f:
            swagger_data = json.load(f)
        
        # 创建转换器并转换
        converter = SwaggerToMCPConverter()
        
        # 如果指定了基础URL，覆盖它
        if args.base_url:
            converter.base_url = args.base_url
        
        mcp_tools = converter.convert(swagger_data)
        
        # 输出结果
        output_json = json.dumps(mcp_tools, indent=args.indent, ensure_ascii=False)
        
        if args.output_file:
            with open(args.output_file, 'w', encoding='utf-8') as f:
                f.write(output_json)
            print(f"转换完成！输出到: {args.output_file}")
            print(f"共转换了 {len(mcp_tools)} 个API接口")
        else:
            print(output_json)
    
    except FileNotFoundError:
        print(f"错误: 找不到文件 '{args.input_file}'")
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"错误: JSON解析失败 - {e}")
        sys.exit(1)
    except Exception as e:
        print(f"错误: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()
