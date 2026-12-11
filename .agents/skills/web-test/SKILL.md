---
name: web-test
description: Web 自动化测试 — 使用 Playwright 或 Selenium 进行浏览器端自动化测试
---

# 🌐 Web 自动化测试

支持两种主流框架：**Playwright**（推荐）和 **Selenium**。

## Playwright（推荐）

### 安装

```bash
cd "工具/可运行示例/web"
npm install
npx playwright install chromium
```

### 运行测试

从仓库根目录另开终端运行 `python "工具/可运行示例/demo_server.py"`。以下命令在上一步的 Web 示例目录执行。

```bash
# 运行所有测试
npx playwright test

# 调试模式
npx playwright test --debug

# UI 模式（可视化）
npx playwright test --ui

# 生成测试代码（录制操作）
npx playwright codegen https://example.com
```

### 配置

示例默认运行 Chromium。需要切换浏览器或设备时，在当前项目的 `playwright.config.js` 声明项目并安装对应浏览器，再用 `--project` 选择已定义的项目。

### 编写测试

```javascript
// tests/demo.spec.js
const { test, expect } = require('@playwright/test');

test('搜索功能', async ({ page }) => {
  await page.goto('https://www.baidu.com');
  await page.fill('#kw', 'Playwright');
  await page.click('#su');
  await expect(page.locator('#content_left')).toBeVisible();
});
```

## Selenium

### 运行测试

保持演示服务运行，从仓库根目录执行。需安装 Selenium 和 Chrome。

```powershell
python "工具/可运行示例/web/selenium_example.py"
```

### Page Object 模式

```python
# pages/base_page.py
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

class BasePage:
    def __init__(self, driver):
        self.driver = driver
        self.wait = WebDriverWait(driver, 10)

    def find(self, by, value):
        return self.wait.until(EC.presence_of_element_located((by, value)))

    def click(self, by, value):
        self.wait.until(EC.element_to_be_clickable((by, value))).click()
```

## Mock 服务配合

后端未就绪时，可从仓库根目录选择一个演示服务启动：

```bash
# JSON Server (RESTful Mock)
npm --prefix "工具/_reference/05-mock-server/json-server" install
npm --prefix "工具/_reference/05-mock-server/json-server" start

# Python 本地演示服务（在独立终端从仓库根目录运行）
python "工具/可运行示例/demo_server.py"
```

## 常用调试命令

```powershell
# Playwright — 查看测试报告
npx playwright show-report

# Playwright — 截图
await page.screenshot({ path: 'screenshot.png', fullPage: true })

# Selenium — 截图
driver.save_screenshot('screenshot.png')
```
