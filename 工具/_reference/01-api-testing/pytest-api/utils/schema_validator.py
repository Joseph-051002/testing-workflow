"""JSON Schema 校验工具"""
import json
from jsonschema import validate, ValidationError, SchemaError


def validate_json(data: dict | list, schema: dict) -> bool:
    """
    校验 JSON 数据是否符合 Schema。

    Args:
        data: 待校验的 JSON（dict 或 list）
        schema: JSON Schema 定义

    Returns:
        True 如果通过

    Raises:
        ValidationError: 校验失败时抛出
    """
    try:
        validate(instance=data, schema=schema)
        return True
    except SchemaError as e:
        raise ValueError(f"Schema 定义有误: {e}")


def load_and_validate(data_path: str, schema_path: str) -> bool:
    """
    从文件加载 JSON 和 Schema，执行校验。

    Args:
        data_path: JSON 数据文件路径
        schema_path: JSON Schema 文件路径

    Returns:
        True 如果通过
    """
    with open(data_path, encoding="utf-8") as f:
        data = json.load(f)
    with open(schema_path, encoding="utf-8") as f:
        schema = json.load(f)
    return validate_json(data, schema)


def quick_schema(example: dict) -> dict:
    """
    快速生成基础 JSON Schema —— 根据样例自动推断。
    仅推断顶层字段的类型。嵌套对象需手动调整。

    Args:
        example: 样例 JSON 数据

    Returns:
        基础的 JSON Schema dict
    """
    type_map = {
        str:   "string",
        int:   "integer",
        float: "number",
        bool:  "boolean",
        list:  "array",
        dict:  "object",
    }
    properties = {}
    for key, val in example.items():
        json_type = type_map.get(type(val), "string")
        properties[key] = {"type": json_type}

    return {
        "type": "object",
        "required": list(example.keys()),
        "properties": properties,
    }
