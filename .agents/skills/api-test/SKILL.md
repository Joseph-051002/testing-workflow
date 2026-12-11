---
name: api-test
description: API 接口测试 — 使用 pytest + requests 进行接口自动化测试和契约校验
---

# 🔌 API 接口测试

使用 pytest + requests/httpx 进行 REST API 自动化测试，支持 JSON Schema 契约校验。

## 快速运行

按仓库 README 安装基础依赖并启动本地演示服务。在另一终端从仓库根目录执行以下命令。

```powershell
# 运行示例测试
python -m pytest "工具/可运行示例/tests/api/test_demo_api.py" -v

# 并行执行（需 pytest-xdist）
python -m pytest "工具/可运行示例/tests/api" -n auto

# 生成 HTML 报告（需 pytest-html）
python -m pytest "工具/可运行示例/tests/api" --html=report.html --self-contained-html

# 生成 Allure 报告（需 allure-pytest 和 Allure 命令行）
python -m pytest "工具/可运行示例/tests/api" --alluredir=allure-results
allure serve allure-results
```

## 编写测试

### 基础 GET/POST 测试

将存档中的 `utils/client.py` 复制到测试项目后，可按下例使用 `ApiClient`。示例地址和断言应按当前项目调整。

```python
from utils.client import ApiClient

client = ApiClient(base_url="https://jsonplaceholder.typicode.com")

def test_get_posts():
    response = client.request("GET", "/posts/1")
    assert response.status_code == 200
    assert response.json()["id"] == 1

def test_create_post():
    payload = {"title": "测试", "body": "内容", "userId": 1}
    response = client.request("POST", "/posts", json=payload)
    assert response.status_code == 201
```

### JSON Schema 契约校验

```python
from utils.schema_validator import validate_json

post_schema = {
    "type": "object",
    "required": ["id", "title", "body", "userId"],
    "properties": {
        "id": {"type": "integer"},
        "title": {"type": "string"},
        "body": {"type": "string"},
        "userId": {"type": "integer"}
    }
}

def test_schema_validation():
    response = client.request("GET", "/posts/1")
    validate_json(response.json(), post_schema)  # 不抛异常即通过
```

## 存档结构

```
工具/_reference/01-api-testing/
├── pytest-api/
│   ├── tests/
│   │   ├── conftest.py        # fixtures & 公共配置
│   │   └── test_api_basic.py   # 测试用例
│   └── utils/
│       ├── client.py     # HTTP 请求封装
│       └── schema_validator.py # JSON Schema 校验
└── postman/collections/       # Postman 集合
```

## 环境配置

在运行环境中设置 `API_BASE_URL`。若用例需要令牌，从环境读取 `API_TOKEN`，由当前项目传给客户端。使用 `.env` 时，可参考：

```env
API_BASE_URL=https://your-api.example.com
API_TOKEN=your-auth-token
```

本包的 API 示例直接读取进程环境变量。若当前项目需要从 `.env` 加载，请安装 `python-dotenv` 后在 `conftest.py` 中加载：

```python
from dotenv import load_dotenv
load_dotenv()
```
