---
name: app-test
description: 移动端 App 测试 — 使用 Appium 进行 Android/iOS 自动化测试
---

# 📱 移动端 App 测试

使用 Appium 进行移动应用自动化测试。支持 Android（uiautomator2）和 iOS（XCUITest）。

## 前提条件

在开始之前，确保环境就绪：

```powershell
# 运行环境检查
python "工具/_reference/03-mobile-testing/appium/env_check.py"
```

## 环境搭建（首次使用）

参考 `方法论/10-App测试-Appium搭建.md` 中的详细步骤：

1. **安装 Appium Server**
   ```bash
   npm install -g appium
   appium driver install uiautomator2    # Android
   appium driver install xcuitest        # iOS (仅 macOS)
   ```

2. **确认 adb 可用**
   ```bash
   adb devices
   ```

3. **准备测试设备**
   - 模拟器：Android Studio → AVD Manager
   - 真机：USB 连接，开启开发者选项 + USB 调试

4. **启动 Appium**
   ```bash
   appium -p 4723
   ```

## 运行测试

安装 `Appium-Python-Client`，按下节设置环境变量。从仓库根目录运行 Android 示例。

```powershell
# 启动 Appium 后运行
python -m pytest "工具/可运行示例/mobile/test_appium_example.py" -v

# 带 Allure 报告（需 allure-pytest）
python -m pytest "工具/可运行示例/mobile/test_appium_example.py" --alluredir=allure-results
```

## 设备配置

按 `工具/可运行示例/.env.example` 将以下参数设置为当前项目的进程环境变量：

- `ANDROID_DEVICE_ID` 为 `adb devices` 列出的设备 ID。
- `ANDROID_APP_PACKAGE` 和 `ANDROID_APP_ACTIVITY` 分别为被测 App 的包名和入口 Activity。
- `APPIUM_SERVER_URL` 可选，默认 `http://127.0.0.1:4723`。

iOS 项目需提供 XCUITest 用例和对应设备参数。

## 元素定位方式

| 方式 | 示例 |
|------|------|
| ID | `(AppiumBy.ID, "login_btn")` |
| XPath | `(AppiumBy.XPATH, "//Button[@text='登录']")` |
| Accessibility ID | `(AppiumBy.ACCESSIBILITY_ID, "login")` |
| UIAutomator | `(AppiumBy.ANDROID_UIAUTOMATOR, 'new UiSelector().text("登录")')` |

## 定位工具

- **Appium Inspector**（推荐）: https://github.com/appium/appium-inspector/releases
- **uiautomatorviewer**: Android SDK 自带
- `adb shell uiautomator dump` 命令行快速定位

## 常用操作

```python
# 滑动
driver.swipe(start_x, start_y, end_x, end_y, duration=800)

# 截图
driver.save_screenshot("screenshot.png")

# 等待元素
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
WebDriverWait(driver, 10).until(EC.presence_of_element_located((AppiumBy.ID, "result")))

# 切换上下文（WebView）
contexts = driver.contexts
driver.switch_to.context(contexts[-1])
```
