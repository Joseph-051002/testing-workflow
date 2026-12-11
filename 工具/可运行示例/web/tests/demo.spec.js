const { test, expect } = require('@playwright/test');

test('本地演示页可提交名称', async ({ page }) => {
  await page.goto('/');
  await page.getByLabel('名称').fill('测试者');
  await page.getByRole('button', { name: '提交' }).click();
  await expect(page.getByRole('status')).toHaveText('你好，测试者');
});

test('空值有提示', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('button', { name: '提交' }).click();
  await expect(page.getByRole('status')).toHaveText('请输入名称');
});
