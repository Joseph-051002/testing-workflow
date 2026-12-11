---
name: systematic-debugging
description: 系统化调试 — 按标准流程分析测试失败、定位根因、分类问题并给出修复建议
---

# 🔍 系统化调试

当测试失败时，按结构化流程定位根因。**不猜测、不跳步、不略过证据**。

## 触发条件

- 测试运行后出现 FAILED / TIMEOUT / FLAKY
- 用户说「帮我看看这个失败」「为什么挂了」「debug 一下」
- CI 流水线报红

## 调试标准流程（5 步法）

### 第一步：收集证据 🔎

```bash
# 1. 查看测试报告
npx playwright show-report

# 2. 查看失败截图
ls test-results/

# 3. 查看 trace（最完整的调试信息）
# 在 test-results 中找到 trace.zip，用 https://trace.playwright.dev 打开

# 4. 查看终端错误输出
npx playwright test --reporter=list 2>&1 | tail -50
```

**必须收集的证据清单：**
- [ ] 失败用例名称和位置
- [ ] 错误消息（完整堆栈）
- [ ] 失败截图
- [ ] Trace / HAR 文件
- [ ] 失败时的页面 URL
- [ ] 失败发生的时间点（网络请求/点击/断言）

### 第二步：分类问题 🏷️

根据错误类型归类：

| 类别 | 典型错误 | 常见原因 |
|------|---------|---------|
| **定位器失效** | `locator.fill: element not found` | 页面改版、动态 class、异步渲染 |
| **超时** | `Timeout 30000ms exceeded` | 页面加载慢、网络问题、无限等待 |
| **断言失败** | `expected X but got Y` | 数据变化、预期错误、竞态条件 |
| **网络错误** | `net::ERR_CONNECTION_REFUSED` | 服务宕机、接口变更、证书问题 |
| **JS 错误** | `page.evaluate: ReferenceError` | 前端报错、依赖缺失 |
| **竞态条件** | 间歇性失败 | 未等待异步完成、动画未结束 |

### 第三步：隔离复现 🧪

```bash
# 1. 只跑失败的用例
npx playwright test --grep "失败用例名"

# 2. 调试模式逐行执行
npx playwright test --debug --grep "失败用例名"

# 3. 加长超时排除网络抖动
npx playwright test --timeout=60000 --grep "失败用例名"

# 4. 重复运行检测是否为 Flaky
npx playwright test --repeat-each=5 --grep "失败用例名"

# 5. 当前项目已定义并安装 Firefox 时，切换浏览器确认是否浏览器特有问题
npx playwright test --project=firefox --grep "失败用例名"
```

### 第四步：根因分析 🎯

按优先级排查：

1. **页面变化** — 对比上次成功的截图，检查页面是否有 UI 变更
2. **数据变化** — 检查测试数据是否过期（如固定的用户/订单ID）
3. **环境变化** — 检查 URL/端口/证书/代理是否变化
4. **依赖变化** — 检查 npm/pip 包是否有更新
5. **时序问题** — 检查是否正确等待了异步操作完成

### 第五步：记录与修复建议 📝

```markdown
**失败用例**: tests/login.spec.js:15 › 登录失败 - 密码错误
**错误类型**: 定位器失效
**根因**: 登录按钮 class 从 `.btn-submit` 改为 `.btn-primary`
**修复建议**: 改用 `page.getByRole('button', { name: '登录' })`
**影响范围**: 仅 login.spec.js 中的 3 处引用
```

## 常用 Playwright 调试命令

```bash
# 查看 trace（最强大）
npx playwright show-trace test-results/xxx/trace.zip

# 打开 trace 在线查看器
# 浏览器打开 https://trace.playwright.dev，拖入 trace.zip

# 调试模式（逐步执行）
npx playwright test --debug

# UI 模式（可视化 + 时间旅行）
npx playwright test --ui

# 打印所有 console 日志
npx playwright test 2>&1 | grep "console.log"

# 只跑失败用例
npx playwright test --only-failed

# 更新截图基准（预期变化时）
npx playwright test --update-snapshots
```

## Flaky Test 检测

```bash
# 重复运行 10 次检测稳定性
npx playwright test --repeat-each=10 --grep "可疑用例"

# 如果某用例 10 次中失败 ≥ 2 次 → 标记为 Flaky
# Flaky 修复优先级：隔离修复 > 重写等待逻辑 > 增加 retries（最后手段）
```

## 调试清单（每次调试必做）

- [ ] 读了完整错误堆栈
- [ ] 看了失败截图
- [ ] 检查了 trace（至少定位到失败步骤）
- [ ] 确认不是环境/数据问题
- [ ] 重复运行确认是否 Flaky
- [ ] 记录了根因和修复建议
