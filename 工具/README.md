# 工具路由

先根据 `方法论/01-测试工作章程.md` 确定任务，再读 API、Web、App、性能或通用工具专项章程。历史参考实现保存在 `_reference/` 和 `midscene/`，便于查阅完整写法；可运行的无业务示例在 `可运行示例/`。

| 任务 | 优先入口 | 依赖 |
|---|---|---|
| API 与契约 | [API 示例](可运行示例/tests/api/) | 安装 [基础依赖](可运行示例/requirements.txt)并启动本地演示服务 |
| Web | [Web 示例](可运行示例/web/) | Node.js、Playwright，或 Selenium 和 Chrome。示例使用本地演示服务 |
| Android/iOS 原生 | [Appium 示例](可运行示例/mobile/test_appium_example.py)和 [Appium 环境搭建](../方法论/10-App测试-Appium搭建.md) | 自带示例使用 Android。iOS 需配置 XCUITest 和对应设备 |
| Android WebView / 自绘 | `midscene/`、`可运行示例/mobile/` | Node.js、`@midscene/android`、模型环境变量、adb |
| 性能 | `可运行示例/performance/` | Locust 或 JMeter，且目标已获压测授权 |
| Word、Excel、OCR、日志、测试数据 | `可运行示例/utils/`；原始实现见 `_reference/06-common-utils/` | 按需安装可选依赖 |
| APK 静态线索 | `可运行示例/utils/apk_inspect.py`、`midscene/extract-pages.js` | 进一步拆包需 apktool；静态结果待真机确认 |

`midscene/package.json` 提供原 SDK 依赖声明，可在该目录执行 `npm install`。不要复制旧设备的 `.env`、登录态或产品配置。`midscene/` 脚本需要当前项目参数，单凭解压包不能运行真实产品测试。

从仓库根目录执行 [README 的快速开始](../README.md#快速开始)可启动本地演示服务并运行 API 与 Web 示例。

官方安装与平台兼容性以 [Playwright](https://playwright.dev/docs/intro)、[Appium](https://appium.io/docs/en/latest/quickstart/install/)、[Midscene Android](https://midscenejs.com/platforms/android) 文档为准。

