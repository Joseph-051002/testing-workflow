# 移动端 App 测试 — 入局指示
<!-- 被引用: CLAUDE.md §工作索引, 14 | 改我时检查反向引用的文件 -->

> **本目录用途**: Android/iOS App 自动化测试，使用 Appium。

| 文件/子目录 | 干什么的 | 什么时候用 |
|-------------|---------|-----------|
| `方法论/10-App测试-Appium搭建.md` | **环境搭建步骤清单** | 入职第一天 |
| `工具/_reference/03-mobile-testing/appium/env_check.py` | 环境检查脚本 | 搭完环境验证 |
| `工具/可运行示例/.env.example` | 环境变量清单 | 改设备/App时 |
| `工具/可运行示例/mobile/test_appium_example.py` | Android Appium 测试示范 | 学习/复制模板 |

## 快速命令

先安装 Python 的 `Appium-Python-Client`，并将 `ANDROID_DEVICE_ID`、`ANDROID_APP_PACKAGE`、`ANDROID_APP_ACTIVITY` 设置为当前项目的进程环境变量。可用 `APPIUM_SERVER_URL` 指定 Appium 地址，默认 `http://127.0.0.1:4723`。iOS 项目需编写使用 XCUITest 的用例。

```bash
# 1. 环境检查
python "工具/_reference/03-mobile-testing/appium/env_check.py"

# 2. 启动 Appium Server
appium -p 4723

# 3. 运行测试
python -m pytest "工具/可运行示例/mobile/test_appium_example.py" -v
```

## ADB 速查

```bash
adb devices                          # 查看已连设备
adb install app.apk                  # 安装 App
adb uninstall com.example.app        # 卸载 App
adb shell pm list packages | grep "关键词"  # 找包名
adb shell dumpsys package <包名> | grep "MAIN"  # 找入口 Activity
adb shell am start -n <包名>/<Activity名>      # 启动 App
```

> Git Bash 下 adb pull 路径加 `MSYS_NO_PATHCONV=1` 前缀。

## 环境搭建流程

详见 `方法论/10-App测试-Appium搭建.md`，摘要：
1. `npm install -g appium`
2. `appium driver install uiautomator2`
3. 确认 `adb devices` 能连上设备
4. 启动 `appium` → 从仓库根目录运行 `python "工具/_reference/03-mobile-testing/appium/env_check.py"`

## 详细文档

- **环境搭建**: `方法论/10-App测试-Appium搭建.md`
- 测试工作章程（通用流程）: `方法论/01-测试工作章程.md`
- App 专项 SOP: `方法论/05-测试工具集-操作SOP.md` SOP-06
- 零基础教程: `方法论/04-测试工具集-使用手册.md` §4
- uni-app 自动化方案: `方法论/11-UniApp自动化方案.md`
