# uni-app 自动化测试方案
<!-- 被引用: 09 | 改我时同步检查 09-App测试-入局指示.md 的方案选择引用 -->

> 适用项目：<产品名>、<产品名> 等 uni-app Vue 3 项目
> 痛点：uiautomator 抓不到 WebView 内元素，只能盲点坐标
> **已验证项目**: 见 `模板/项目状态.md` §已验证 App

---

## 方案一：WebView 调试模式（最快）

### 原理
开启 WebView 调试后，Chrome DevTools 可以直接 inspect App 页面，拿到完整 DOM 树，Appium 就能用 CSS/文字选择器定位元素，不再盲点坐标。

### 操作步骤

#### 1. 修改 APK 开启调试

方法 A — 开发侧改源码（推荐）：

```json
// manifest.json → app-plus 节点
{
  "app-plus": {
    "debug": true
  }
}
```

方法 B — 直接改安装包（不需要开发）：

```bash
# 1. 反编译
java -jar apktool.jar d 应用.apk -o 应用_unpack

# 2. 修改 AndroidManifest.xml
# 在 <application 标签内加: android:debuggable="true"

# 3. 回编译 + 签名
java -jar apktool.jar b 应用_unpack -o 应用_debug.apk
jarsigner -keystore 你的密钥 -storepass 密码 应用_debug.apk 别名
```

#### 2. 连接 Chrome 调试

```bash
# 装好调试版 APK 打开 App
# PC 上 Chrome 打开:
chrome://inspect
# 就能看到 App 页面，点 inspect 进入 DevTools
```

#### 3. Appium 脚本示例

```python
# 切换到 WebView 上下文
contexts = driver.contexts
for ctx in contexts:
    if 'WEBVIEW' in ctx:
        driver.switch_to.context(ctx)
        break

# 现在可以直接用 CSS 选择器了
driver.find_element(By.CSS_SELECTOR, ".tab-item").click()
driver.find_element(By.XPATH, "//*[contains(text(),'添加货币')]").click()
```

### 优缺点

| 优点 | 缺点 |
|------|------|
| 选择器稳定，不依赖坐标 | 需要改包/签名 |
| 能读 DOM 结构和文字 | 只对 WebView/uni-app 有效 |
| 可以精确断言结果 | 原生控件仍需 Appium 原生定位 |

---

## 方案二：Appium 原生定位器（通用）

### 原理
不依赖 WebView，直接用 Appium 的原生定位策略找控件。对 uni-app 来说，底部 Tab 栏通常是原生组件，可以用这个方案。

### 支持的类型

| 定位策略 | 示例 | 适用场景 |
|---------|------|---------|
| **Accessibility ID** | `driver.find_element(By.ACCESSIBILITY_ID, "首页")` | 最推荐，稳定 |
| **XPath** | `driver.find_element(By.XPATH, "//*[@text='汇率换算']")` | 通用，略慢 |
| **UIAutomator** | `driver.find_element(By.ANDROID_UIAUTOMATOR, 'new UiSelector().text("添加货币")')` | 安卓专用 |
| **Class Name** | `driver.find_element(By.CLASS_NAME, "android.widget.TextView")` | 不精确 |

### 对 uni-app 的实际情况

| 控件 | 能否用原生定位 | 原因 |
|------|:-------------:|------|
| 底部 Tab 栏 | ✅ 可 | 原生 RelativeLayout |
| 隐私协议弹窗 | ✅ 可 | 原生 Dialog |
| 页面内容（WebView内） | ❌ 不可 | 在 WebView 里渲染 |
| 小组件内容 | ❌ 不可 | 在 WebView 里渲染 |

### 混合方案（推荐）

```python
# 1. 原生定位 Tab 栏
driver.find_element(By.XPATH, "//*[@text='汇率换算']").click()

# 2. 切进 WebView 找内容
driver.switch_to.context("WEBVIEW_<包名>")
driver.find_element(By.CSS_SELECTOR, ".currency-item").click()

# 3. 再切回原生
driver.switch_to.context("NATIVE_APP")
```

---

## 方案对比

| 方案 | 学习成本 | 稳定性 | 通用性 | 是否需要改包 |
|:----:|:-------:|:-----:|:-----:|:----------:|
| 盲点坐标 | 低 | ❌ 差 | ✅ 通用 | ❌ 不需要 |
| WebView 调试 | 中 | ✅ 高 | ⚠️ 仅 WebView | ✅ 需要 |
| 原生定位器 | 中 | ✅ 高 | ⚠️ 仅原生层 | ❌ 不需要 |
| 混合方案 | 高 | ✅ 最高 | ✅ WebView+原生 | ✅ 需要 |

---

## 推荐路线

> **【当前推荐】第一步: 改 APK 开 WebView 调试**（方案一），配合原生定位做混合方案。盲点坐标仅作最后兜底。

```
当前状态: 盲点坐标 → 不稳定
        ↓
【推荐】第一步: 改 APK 开 WebView 调试
        ↓
第二步: 写 Appium 脚本，Tab栏用原生定位，内容用 WebView 定位
        ↓
最终态: 一键跑全功能测试，解放双手
```
