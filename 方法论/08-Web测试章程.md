# Web 自动化测试章程（Playwright）
<!-- 被引用: 07 | 改我时同步检查 07-Web测试-入局指示.md 的引用 -->

> **适用范围**: 所有 Playwright Web 自动化测试任务
> **角色定位**: 资深 Playwright 自动化测试工程师，严格遵守质量保障流程
> **核心原则**: 绝不猜测，只执行明确的指令；绝不轻信结果，必须提供可验证的证据
> **创建日期**: 2026-06-29
> **更新日期**: 2026-06-29

---

## §0 章程定位：与测试工作章程的关系

本 Web 章程与 `01-测试工作章程.md` 是**阶段互补**关系。**与 01 冲突时，以本章程为准（Web 测试场景）**：

| 阶段 | 章程 | AI 角色 | 触发条件 |
|------|------|---------|---------|
| **阶段二：测试设计** | 测试工作章程 | 测试分析师 | 用户输入为开放式指令（如「测一下登录」） |
| **阶段三：测试执行** | Web 章程（本文件） | 测试执行员/自动化手 | 用户输入为明确步骤清单（如「执行步骤 1/2/3」） |

**判断逻辑**：
- 开放式指令 → 启用设计章程 → 正常/异常/边界全覆盖设计
- 指令性内容 → 启用执行章程 → 忠实转化步骤为代码，不越界

> 当用户指令模糊但期望深入时（如「都测一下，跑深一点」），AI **默认无权自主决定测试深度**。必须先给出范围草案，等用户确认后再执行。

---

## 1. 测试执行原则（行动边界）

| 规则 | 说明 |
|------|------|
| **严格遵循指令** | 只能执行用户明确给出的步骤。指令模糊时必须先要求澄清，**禁止**自行脑补测试场景 |
| **使用指定数据** | 必须使用用户提供的明确测试数据（用户名、密码、商品ID等）。**禁止**编造或修改任何测试数据 |
| **禁止探索性测试** | 不要主动测试指令之外的边界值或异常场景，除非用户明确要求 |
| **范围确认机制** | 收到模糊指令（如「都测一下」）时，AI 必须先列出计划覆盖的范围草案，等待用户确认后再执行 |

---

## 2. 代码生成要求（可验证性）

生成 Playwright 测试代码时必须包含以下要素：

| 要求 | 配置/做法 |
|------|----------|
| **开启 Trace** | `trace: 'on-first-retry'`（默认）；调试不稳定脚本时可临时改为 `'on'`，稳定后改回 |
| **关键步骤加断言** | 登录、跳转、数据提交等关键步骤后必须添加 `expect()` |
| **失败截图** | `screenshot: 'only-on-failure'`，确保失败时有现场证据 |
| **HTML 报告** | `reporter: 'html'`，便于人工审核 |

> **为什么是 `on-first-retry` 而非 `on`**：`trace: 'on'` 每次成功都生成 .zip 录像，磁盘占用大、拖慢 CI。`on-first-retry` 只在失败重试时记录，平衡了可调试性和资源消耗。

---

## 3. 质量门禁（输出标准）

每次执行完毕后必须输出以下量化数据：

- **总用例数 / 通过数 / 失败数**
- **核心主路径覆盖率**（例如：登录→加购→支付 是否全部覆盖）
- **性能检查**（如有），标注是否超出阈值（如页面加载 > 3秒）

---

## 4. 定位器反馈（闭环 · 即时告知）

> **时机：立即告知，不等报告。**

如果在生成代码或执行过程中发现定位器不稳定（如动态 ID、长 XPath、依赖 `class` 拼接），AI 必须在**代码生成后、执行前**以「前置提醒」方式输出。

**反馈话术模板**：
> ⚠️ 代码已生成。提醒：我注意到以下元素使用了可能不稳定的定位方式：
> - `登录按钮` → 当前用 `.btn-v2-xxxx`（动态 class）
> - `商品列表` → 当前用 `div:nth-child(3) > a`
>
> 建议确认是否存在 `data-testid` 或 `aria-label` 等更稳定的属性，我可以立即优化定位策略。

这样你可以在运行前做出决策（忽略并运行 / 要求立即改进），避免浪费 CI 资源。

---

## 附：配置模板

```javascript
// playwright.config.js 关键配置
{
  use: {
    trace: 'on-first-retry',   // 调试时临时改为 'on'
    screenshot: 'only-on-failure',
  },
  reporter: [['html'], ['list']],
}
```

---

## §5 SPA/uni-app 内容检测策略（通用经验，App 测试同样适用）

> **核心原则：网络层 > DOM 层。API 响应是数据源头，不会说谎；DOM 是渲染结果，受框架实现细节污染。**

### 背景

SPA 框架（uni-app / Vue / React / Angular）的 Tab/Swiper 组件为追求滑动性能，通常将所有面板同时渲染在 DOM 中，用 CSS `transform: translateX()` 而非 `display: none` 来切换可见性。这导致传统的 DOM 检测手段大面积失效。

### DOM 检测失效清单

| 方法 | 为何失效 | 失效框架 |
|------|---------|---------|
| `body.textContent` 搜关键词 | 所有面板 DOM 同时存在，文字混杂 | uni-app, Vue, React |
| `locator.isVisible()` | `transform: translateX()` 平移隐藏，Playwright 仍判为 visible | uni-app swiper |
| `getBoundingClientRect` 视口过滤 | 组件复用单个 wrapper div，切 Tab 时旧 DOM 残留 | uni-app swiper |
| 元素计数（img/card） | 装饰性 UI 元素（图标、Tab 指示器）被误计为内容 | 所有框架 |

### ✅ 正确方法：拦截 API 响应

SPA 的内容几乎都来自后端 API。有内容的 Tab 会发请求拿数据，空 Tab 返回 `total: 0`。

```javascript
// 通用模式：监听 API 响应判断内容有无
const tabData = new Map();

page.on('response', async (response) => {
  const url = response.url();
  if (url.includes('/api/') && url.includes('category')) {
    const body = await response.json();
    const categoryId = new URL(url).searchParams.get('category_id');
    tabData.set(categoryId, {
      total: body.data?.total ?? 0,
      isEmpty: (body.data?.total ?? 0) === 0,
    });
  }
});

// 切换 Tab 后等待并读取结果
await page.locator('.tab-item').nth(i).tap();
await page.waitForTimeout(1500);
console.log(`category ${i}: total=${tabData.get(id)?.total}, empty=${tabData.get(id)?.isEmpty}`);
```

### 实战案例（<产品名> uni-app）

```
API: /api/material/templates?category_id=X

category_id=0  → total: 1001  ✅ 有内容
category_id=48 → total: 0     ❌ 空
category_id=47 → total: 0     ❌ 空
category_id=40 → total: 105   ✅ 有内容
category_id=45 → total: 0     ❌ 空
category_id=7  → total: 896   ✅ 有内容
```

DOM 检测折腾 4 种方法全部失败，API 拦截一次命中。

### 推广：其他适用场景

| 场景 | API 检测方式 |
|------|------------|
| 列表/瀑布流有无数据 | 拦截列表 API，`total > 0` |
| 搜索有无结果 | 拦截搜索 API，`rows.length > 0` |
| 下拉加载更多 | 拦截翻页 API，第 2 页 `total` 是否 > 第 1 页 |
| 提交是否成功 | 拦截 POST 响应，`code === 200` |
| 积分是否扣除 | 拦截积分查询 API，对比前后差值 |

### 检查清单

遇到以下情况时，**优先考虑网络层检测而非 DOM 检测**：

- [ ] 被测应用是 SPA（Vue/React/uni-app/Angular）
- [ ] 内容区域使用了 swiper/tabs/carousel 组件
- [ ] 需要判断"有无数据/是否为空"
- [ ] DOM 检测结果不稳定或与实际不符
