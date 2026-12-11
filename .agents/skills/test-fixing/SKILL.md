---
name: test-fixing
description: 测试修复 — 根据调试结果修复失败的自动化测试，包括定位器更新、等待策略优化、断言修正和健壮性提升
---

# 🔧 测试修复

根据调试结果对失败/不稳定的测试进行修复，提升测试健壮性。

## 触发条件

- 调试完成后需要修测试
- 用户说「修一下这个测试」「fix this test」
- 测试框架/依赖升级后批量修复

## 修复原则

> 🚨 **黄金法则**：修测试前必须先调试（用 `systematic-debugging` 技能），确认根因后再改代码。禁止盲修。

## 常见修复模式

### 1. 定位器修复

**症状**: `Error: locator.fill: element not found`

```javascript
// ❌ 脆弱：依赖动态 class
await page.locator('.btn-primary-v2-large').click();

// ❌ 脆弱：长 XPath
await page.locator('//*[@id="app"]/div[2]/div[3]/button').click();

// ✅ 稳定：语义化定位
await page.getByRole('button', { name: '提交' }).click();

// ✅ 稳定：data-testid
await page.getByTestId('submit-btn').click();

// ✅ 稳定：label 关联
await page.getByLabel('用户名').fill('admin');
```

**定位器修复优先级**：
1. 先看有没有 `data-testid` → 建议开发加
2. 用 `getByRole` + name
3. 用 `getByLabel` (表单)
4. 用 `getByText` (文本唯一时)
5. 才考虑 CSS/XPath（并加注释说明为什么）

### 2. 等待策略修复

**症状**: `TimeoutError: waiting for selector` / 间歇性失败

```javascript
// ❌ 硬等待（慢 + 不稳定）
await page.waitForTimeout(3000);

// ❌ 缺少等待
await page.click('.submit');
await expect(page.locator('.result')).toBeVisible(); // 可能还没渲染

// ✅ 等待网络空闲
await page.waitForLoadState('networkidle');

// ✅ 等待 API 响应
await page.waitForResponse(resp =>
  resp.url().includes('/api/submit') && resp.status() === 200
);

// ✅ 等待元素可见后操作
await page.locator('.result').waitFor({ state: 'visible' });
await expect(page.locator('.result')).toBeVisible();

// ✅ 等待加载动画消失
await page.locator('.loading-spinner').waitFor({ state: 'hidden' });
```

### 3. 断言修复

**症状**: `Expected X but received Y`

```javascript
// ❌ 过于精确（易受时间/随机数影响）
await expect(page.locator('.time')).toHaveText('2024-01-15 14:30:00');

// ✅ 正则匹配
await expect(page.locator('.time')).toHaveText(/\d{4}-\d{2}-\d{2}/);

// ✅ 包含检查
await expect(page.locator('.msg')).toContainText('成功');

// ❌ 断言过早
await page.click('.delete');
await expect(page.locator('.list-item')).toHaveCount(4); // 动画还没完

// ✅ 先等待再断言
await page.click('.delete');
await page.locator('.list-item:nth-child(5)').waitFor({ state: 'hidden' });
await expect(page.locator('.list-item')).toHaveCount(4);
```

### 4. 测试隔离性修复

**症状**: 单独跑通过，一起跑失败

```javascript
// ❌ 依赖上一个用例的登录状态
test('查看订单', async ({ page }) => {
  await page.goto('/orders'); // 假设已登录
});

// ✅ 每个用例独立登录
test('查看订单', async ({ page }) => {
  await loginPage.login('<邮箱>', 'password');
  await page.goto('/orders');
});

// ✅ 用 storageState 复用登录态（性能优化）
// playwright.config.js
{
  projects: [{
    name: 'authenticated',
    use: { storageState: 'auth.json' }
  }]
}
```

### 5. 数据清理修复

**症状**: 重复跑测试数据冲突

```javascript
// ✅ 在 beforeEach 中准备数据，afterEach 中清理
test.describe('订单管理', () => {
  let orderId;

  test.beforeEach(async ({ request }) => {
    // 通过 API 创建测试数据
    const resp = await request.post('/api/orders', {
      data: { product: '测试商品', qty: 1 }
    });
    orderId = (await resp.json()).id;
  });

  test.afterEach(async ({ request }) => {
    // 清理测试数据
    await request.delete(`/api/orders/${orderId}`);
  });

  test('取消订单', async ({ page }) => {
    await page.goto(`/orders/${orderId}`);
    // ...
  });
});
```

## 批量修复工作流

```bash
# 1. 列出所有失败用例
npx playwright test --reporter=list 2>&1 | grep "✘" > failed.txt

# 2. 逐个分析根因（用 systematic-debugging 技能）

# 3. 按修复模式分类批量处理
#    - 定位器问题 → 统一替换为语义化定位器
#    - 等待问题   → 统一加 waitFor 或 waitForResponse
#    - 断言问题   → 统一调整为宽松断言

# 4. 修复后验证
npx playwright test --grep "修复的用例" --repeat-each=3

# 5. 全量回归
npx playwright test
```

## 修复后验证清单

- [ ] 单用例跑 3 次全部通过
- [ ] 整文件跑 2 次全部通过
- [ ] 全量回归无新增失败
- [ ] 没有用 `waitForTimeout` 硬等待（除非有充分理由+注释）
- [ ] 定位器优先使用语义化方法
- [ ] 测试用例间无状态泄漏

## 禁止事项

- 🚫 不调试直接修 — 必须先定位根因
- 🚫 靠加 `waitForTimeout` 掩盖问题 — 这是治标不治本
- 🚫 删断言而非修断言 — 降低测试质量
- 🚫 增加 `retries` 来掩盖 Flaky — 先修再考虑加
- 🚫 修改业务代码来让测试通过 — 除非确认是代码 bug
