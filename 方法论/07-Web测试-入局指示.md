# Web 自动化测试 — 入局指示
<!-- 被引用: CLAUDE.md §工作索引, 08 | 改我时检查反向引用的文件 -->

> **本目录用途**: Web 浏览器自动化测试，提供 Selenium (Python) 和 Playwright (JS) 两套方案。

| 文件/子目录 | 干什么的 | 什么时候用 |
|-------------|---------|-----------|
| `工具/可运行示例/web/` | Playwright 测试（推荐） | 新项目首选，速度快，自带移动端模拟 |
| `工具/可运行示例/web/tests/demo.spec.js` | Playwright 示范用例 | 学习/复制模板 |
| `工具/可运行示例/web/playwright.config.js` | 浏览器/设备/报告配置 | 改配置时 |
| `方法论/08-Web测试章程.md` | **Web 测试执行章程** | 指令式测试任务必读 |
| `工具/可运行示例/web/selenium_example.py` | Selenium 示范用例 | Selenium 项目 |
| `工具/_reference/02-web-testing/selenium/pages/base_page.py` | Page Object 基类 | 写页面对象时继承 |

## 快速命令

从仓库根目录另开终端运行 `python "工具/可运行示例/demo_server.py"`，浏览器示例默认访问该本地服务。

```bash
# === Playwright（推荐）===
cd "工具/可运行示例/web"
npm install
npx playwright install chromium

# 运行
npx playwright test                  # 无头模式
npx playwright test --ui             # 带 UI
npx playwright test --headed         # 有头模式（看浏览器操作）

# === Selenium（从仓库根目录运行，需 Selenium 和 Chrome）===
python "工具/可运行示例/web/selenium_example.py"
```

## 选 Playwright 还是 Selenium

| 场景 | 推荐 |
|------|------|
| 新项目 | Playwright（更快，自动等待，移动端模拟） |
| 老项目已有 Selenium 用例 | Selenium（不折腾迁移） |
| 需要测 IE | Selenium（Playwright 不支持 IE） |

## 配置标准

Playwright 默认配置（`playwright.config.js`）:
- `trace: 'retain-on-failure'` — 保留失败用例的 trace
- `screenshot: 'only-on-failure'` — 失败截图
- 列表报告输出到终端，HTML 报告写入 `playwright-report/`

> 调试不稳定脚本时可临时改 `trace: 'on'`，稳定后改回。

## 详细文档

- **Web 测试章程（执行规范）**: `方法论/08-Web测试章程.md`
- 测试工作章程（设计规范）: `方法论/01-测试工作章程.md`
- 零基础教程: `方法论/04-测试工具集-使用手册.md` §3