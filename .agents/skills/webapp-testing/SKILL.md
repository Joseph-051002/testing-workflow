---
name: webapp-testing
description: Web 应用全流程测试 — 按测试章程对 Web 应用执行需求分析、用例设计、自动化执行、缺陷跟踪和报告生成
---

# 🧪 Web 应用全流程测试

对 Web 应用执行端到端测试，覆盖功能、兼容性、性能和安全性。**必须遵循测试工作章程 10 步流程**。

## 触发条件

当用户说「测一下这个网站」「帮我测 XX 功能」「跑一遍 Web 测试」等时启用。

## 标准流程

### 第一步：信息收集
- 确认被测 URL、测试范围、验收标准
- 确认浏览器/设备矩阵（Chrome / Firefox / Mobile Chrome）
- 确认是否需要登录、测试账号

### 第二步：环境准备
```bash
cd "工具/可运行示例/web"
npm install
npx playwright install chromium
```

### 第三步：测试计划
- 将 `模板/report_config.example.json` 和 `模板/02-测试用例.csv` 复制到当前项目，将 JSON 改名为 `report_config.json`，保留用例表文件名。
- 列出功能特点清单（模块 + 功能点）

### 第四步：用例设计
按功能树设计用例，每功能至少覆盖：
- ✅ 正常流程（Happy Path）
- ❌ 异常输入（空值、超长、特殊字符、XSS）
- 📐 边界值（最小值、最大值、临界值）
- 🔀 兼容性（不同浏览器、分辨率）

### 第五步：自动化执行

确认 CP-Start 后，在当前项目的 Playwright 目录执行。若只验证本包示例，在另一个终端从仓库根目录启动 `python "工具/可运行示例/demo_server.py"`。

```bash
# 运行所有测试
npx playwright test

# 指定用例文件
npx playwright test tests/xxx.spec.js

# 带 trace 调试
npx playwright test --trace on

# UI 模式
npx playwright test --ui
```

### 第六步：结果记录
- 截图保存至 `test-results/`
- 失败用例自动截图 + trace
- 将实际结果、状态及相应证据记入 `02-测试用例.csv`，将确认的缺陷记入报告配置的 `defects`。

### 第七步：缺陷追踪
按 L1-L5 分级记录缺陷：
- **L1** 致命 — 系统崩溃、数据丢失
- **L2** 严重 — 核心功能不可用
- **L3** 一般 — 功能异常但有替代方案
- **L4** 轻微 — UI 偏差、文案错误
- **L5** 建议 — 体验优化建议

### 第八步：报告生成

按主章程在 CP-Execute 确认结果，从仓库根目录执行：

```bash
python workflow.py summary "<项目目录>" --strict
python "工具/可运行示例/utils/report_docx.py" --config "<项目目录>/report_config.json" --cases "<项目目录>/02-测试用例.csv" --output "<项目目录>/功能特点与测试重点报告.docx"
```

提交报告后在 CP-Close 等待确认，再按主章程执行回归和归档。

## 常用 Playwright 模式

### 页面对象模式
```javascript
class LoginPage {
  constructor(page) {
    this.page = page;
    this.usernameInput = page.locator('[data-testid="username"]');
    this.passwordInput = page.locator('[data-testid="password"]');
    this.submitButton = page.locator('button[type="submit"]');
  }

  async login(username, password) {
    await this.usernameInput.fill(username);
    await this.passwordInput.fill(password);
    await this.submitButton.click();
  }
}
```

### 等待策略
```javascript
// 等待网络空闲
await page.waitForLoadState('networkidle');

// 等待元素可见
await page.locator('.result').waitFor({ state: 'visible' });

// 等待 API 响应
const response = await page.waitForResponse(resp =>
  resp.url().includes('/api/') && resp.status() === 200
);
```

### 断言模式
```javascript
// 可见性
await expect(page.locator('.success-msg')).toBeVisible();

// 文本内容
await expect(page.locator('.title')).toHaveText('预期标题');

// 输入值
await expect(page.locator('input')).toHaveValue('');

// 数量
await expect(page.locator('.list-item')).toHaveCount(5);

// 截图对比
await expect(page).toHaveScreenshot('homepage.png');
```

## 定位器优先级（从高到低）

1. `page.getByRole(...)` — 语义化，最稳定
2. `page.getByLabel(...)` — 表单标签
3. `page.getByTestId(...)` — data-testid 属性
4. `page.getByText(...)` — 文本内容
5. `page.locator('css')` — CSS 选择器（最后手段）

> 🚨 禁止使用依赖 class 属性的脆弱定位器（如 `.btn-primary .inner span`），运行前检查定位器稳定性。

## 配置标准

```javascript
// playwright.config.js
{
  trace: 'on-first-retry',      // 失败重试时记录 trace
  screenshot: 'only-on-failure', // 失败时截图
  video: 'retain-on-failure',    // 失败时保留录像
  reporter: [['html'], ['list']],
  retries: process.env.CI ? 2 : 1,
  timeout: 30000,
}
```
