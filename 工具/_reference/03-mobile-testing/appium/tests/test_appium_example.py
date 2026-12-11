"""Copy and adapt to a real app. Skips until explicit device/app settings exist."""

import os

import pytest


@pytest.mark.mobile
def test_app_launches():
    webdriver = pytest.importorskip("appium.webdriver")
    from appium.options.android import UiAutomator2Options

    device = os.environ.get("ANDROID_DEVICE_ID")
    package = os.environ.get("ANDROID_APP_PACKAGE")
    activity = os.environ.get("ANDROID_APP_ACTIVITY")
    if not all((device, package, activity)):
        pytest.skip("设置 ANDROID_DEVICE_ID / ANDROID_APP_PACKAGE / ANDROID_APP_ACTIVITY 后运行")
    options = UiAutomator2Options().load_capabilities({
        "platformName": "Android",
        "appium:automationName": "UiAutomator2",
        "appium:udid": device,
        "appium:appPackage": package,
        "appium:appActivity": activity,
    })
    driver = webdriver.Remote(
        os.environ.get("APPIUM_SERVER_URL", "http://127.0.0.1:4723"),
        options=options,
    )
    try:
        assert driver.current_package == package
    finally:
        driver.quit()
