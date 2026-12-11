# API 接口测试 — 入局指示
<!-- 被引用: CLAUDE.md §工作索引 | 改我时检查反向引用的文件 -->

> **本目录用途**: API 接口自动化测试，使用 pytest + requests。

| 文件/子目录 | 干什么的 | 什么时候用 |
|-------------|---------|-----------|
| `工具/可运行示例/tests/api/test_demo_api.py` | 本地 GET 与契约测试示范 | 新人学习、复制模板 |
| `工具/_reference/01-api-testing/pytest-api/tests/conftest.py` | pytest fixture 参考 | 给用例提供 Base URL |
| `工具/_reference/01-api-testing/pytest-api/utils/client.py` | requests 封装（超时与 Token） | 写测试用例时 import |
| `工具/_reference/01-api-testing/pytest-api/utils/schema_validator.py` | JSON Schema 校验 | 契约测试 |
| `工具/可运行示例/tests/api/demo.postman_collection.json` | Postman 集合模板 | 手动测试/Newman 命令行 |

## 快速命令

按根目录 README 安装基础依赖并在另一终端启动本地演示服务。以下命令从仓库根目录运行。

```bash
# 跑 demo 验证环境
python -m pytest "工具/可运行示例/tests/api/test_demo_api.py" -v

# 并行并生成 HTML 报告（需额外安装 pytest-xdist 和 pytest-html）
python -m pytest "工具/可运行示例/tests/api" -n auto --html=report.html

# 只跑冒烟
python -m pytest "工具/可运行示例/tests/api" -m smoke -v

# 只跑某个关键字的用例
python -m pytest "工具/可运行示例/tests/api" -k "health" -v
```

## 写新测试

1. 将 `test_demo_api.py` 复制到当前项目，按接口改写用例和断言。
2. 运行前设置 `API_BASE_URL` 为当前项目已授权的地址。
3. 每个接口至少覆盖: 正常请求 + 参数缺失 + Token过期 + 超长参数

## 详细文档

- 零基础教程: `方法论/04-测试工具集-使用手册.md` §2
- 操作 SOP: `方法论/05-测试工具集-操作SOP.md` SOP-07
- 工具集总览: `方法论/03-测试工具集-README.md`
