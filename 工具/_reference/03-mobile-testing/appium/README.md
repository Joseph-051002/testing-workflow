# Appium 通用入口

先运行 `python env_check.py` 检查本机依赖。设置当前项目的 `APPIUM_SERVER_URL`、`ANDROID_APP_PACKAGE`、`ANDROID_APP_ACTIVITY`、`ANDROID_DEVICE_ID` 等环境变量，启动 Appium 与设备后，从仓库根目录运行 `python -m pytest "工具/可运行示例/mobile/test_appium_example.py" -q`。规范与反模式见 `方法论/23-Appium脚本编写规范.md`。

`utils/vision_locator.py` 是保留下来的参考实现。密钥已改为读取 `VISION_API_KEY` 环境变量；模型接口、计费与输入图片的隐私要求应在当前项目核对。原探索脚本含业务状态和凭据，不随包分发。

