# 📱 Appium 移动端测试 — 环境搭建指南
<!-- 被引用: 09 | 改我时检查反向引用的文件 -->

## 入职后按此顺序搭建

### 第一步：安装 Appium Server
```bash
npm install -g appium           # 安装 Appium 主程序
appium driver install uiautomator2   # Android 驱动
appium driver install xcuitest       # iOS 驱动（仅 macOS）
```

### 第二步：确认 adb 可用
```bash
adb version    # 检查是否安装
adb devices    # 列出已连接设备/模拟器
```
- 如果 `adb` 不可用 → 安装 [Android Platform Tools](https://developer.android.com/tools/releases/platform-tools)
- 把 `platform-tools/` 加入系统 PATH

### 第三步：准备测试设备
- **选项 A — 模拟器**：Android Studio → AVD Manager → 创建虚拟设备
- **选项 B — 真机**：USB 连接 → 手机开启「开发者选项」+「USB 调试」
- `adb devices` 应能看到设备列表

### 第四步：启动 Appium
```bash
appium           # 前台启动，默认 http://localhost:4723
appium -p 4723   # 指定端口
```
看到 `Appium REST http interface listener started on 0.0.0.0:4723` 即成功

### 第五步：运行环境检查
```bash
python "工具/_reference/03-mobile-testing/appium/env_check.py"
```

### 第六步：运行 Android 示例测试

安装 `Appium-Python-Client`，并设置当前项目的 `ANDROID_DEVICE_ID`、`ANDROID_APP_PACKAGE`、`ANDROID_APP_ACTIVITY` 环境变量。从仓库根目录执行：

```bash
python -m pytest "工具/可运行示例/mobile/test_appium_example.py" -v
```

## 定位元素工具
- **Appium Inspector** (推荐)：图形化元素定位
  - 下载：https://github.com/appium/appium-inspector/releases
- **uiautomatorviewer** (Android SDK 自带)
- **Accessibility Inspector** (Xcode，用于 iOS)

## 常见定位方式
| 方式 | 示例 |
|------|------|
| ID | `(AppiumBy.ID, "login_btn")` |
| XPath | `(AppiumBy.XPATH, "//Button[@text='登录']")` |
| Accessibility ID | `(AppiumBy.ACCESSIBILITY_ID, "login")` |
| UIAutomator | `(AppiumBy.ANDROID_UIAUTOMATOR, 'new UiSelector().text("登录")')` |
