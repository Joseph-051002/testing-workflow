# 🧰 软件测试工具集
<!-- 被引用: 02(三层导航), 04, 05 | 改我时同步检查这些文件的引用 -->

> 入职即用 | 按需取用 | 开箱即配
>
> ⚠️ **本文件定位**: 历史工具集总览，属于**新人上手手册**，不参与 10 步测试流程。
> 执行测试请以 `方法论/01-测试工作章程.md` 为主。
> 下列目录树记录迁移前的结构。**本包**中依赖清单在 `工具/可运行示例/`，
> 工具选择见 `工具/README.md`，专项章程见 `方法论/06~13`。

---

## 📂 目录总览

```
工具/
│
├── 01-api-testing/                     🔌 API 接口测试
│   ├── pytest-api/
│   │   ├── tests/
│   │   │   ├── conftest.py            fixtures & 配置
│   │   │   └── test_api_demo.py       GET/POST/契约测试示范
│   │   └── utils/
│   │       ├── http_client.py         requests 封装
│   │       └── schema_validator.py    JSON Schema 校验
│   └── postman/collections/
│       └── demo.postman_collection.json  Postman 集合模板
│
├── 02-web-testing/                     🌐 Web 自动化测试
│   ├── selenium/
│   │   ├── tests/test_web_demo.py     Selenium 搜索测试
│   │   └── pages/base_page.py         Page Object 基类
│   └── playwright/
│       ├── playwright.config.js       含 Chromium/Firefox/Mobile
│       └── tests/demo.spec.js         搜索测试示范
│
├── 03-mobile-testing/                  📱 移动端测试
│   └── appium/
│       ├── README.md                   📖 环境搭建步骤清单
│       ├── env_check.py               环境检查脚本
│       ├── config/desired_caps.json   设备连接配置模板
│       └── tests/test_mobile_demo.py  Appium 测试示范
│
├── 04-performance-testing/             ⚡ 性能/压力测试
│   ├── jmeter/
│   │   ├── plans/demo.jmx             JMeter 测试计划模板
│   │   └── scripts/setup_jmeter.bat   一键下载 JMeter
│   └── locust/
│       └── locustfile.py              Locust 性能测试
│
├── 05-mock-server/                     🧪 Mock 服务
│   ├── json-server/
│   │   ├── package.json
│   │   └── db.json                    假数据（posts/comments/users）
│   └── python-mock/
│       └── mock_api.py                Flask Mock API（含慢网络/失败模拟）
│
├── 06-common-utils/                    🛠 通用工具
│   ├── data_generator.py              测试数据工厂（中文/Faker）
│   ├── health_check.py                服务健康检查
│   └── log_parser.py                  日志分析工具
│
├── requirements.txt                    Python 全局依赖  ← 原工作区位置
├── pytest.ini                          pytest 配置
└── .gitignore
```

> ⚠️ 上图是**原工作区结构**。本包中 `requirements.txt` 与 `pytest.ini` 位于
> `工具/可运行示例/`，`工具/` 下没有这两个文件。

---

## 🚀 快速开始

按 [仓库快速开始](../README.md#快速开始) 安装依赖、启动本地演示服务并运行 API 或 Web 示例。其它能力从 [工具路由](../工具/README.md) 选择。

---

## 📋 按需启动

| 场景 | 操作 |
|------|------|
| 测接口 | `工具/可运行示例/tests/api/`（pytest 或 Postman 集合） |
| Mock 后端 | `工具/_reference/05-mock-server/`（json-server 或 Python Mock） |
| Web 自动化 | `工具/可运行示例/web/`（Selenium 或 Playwright） |
| App 测试 | `方法论/10-App测试-Appium搭建.md` |
| 压力测试 | `工具/可运行示例/performance/`（JMeter 或 Locust） |
| 造数据 | `python "工具/可运行示例/utils/test_data.py"` |
| 查环境 | `python "工具/可运行示例/utils/health_check.py" "<URL>"` |
