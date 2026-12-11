"""移动端 Screen Object 基类 —— 封装通用屏幕操作

v2.0 更新 (2026-07-01): 新增安全操作方法，防止静默失效。
  详见 方法论/23-Appium脚本编写规范.md

使用方式:
    class LoginScreen(BaseScreen):
        USERNAME_FIELD = (AppiumBy.ID, "username_input")
        PASSWORD_FIELD = (AppiumBy.ID, "password_input")
        LOGIN_BTN     = (AppiumBy.ID, "login_button")

        def login(self, username, password):
            self.type(*self.USERNAME_FIELD, username)
            self.type(*self.PASSWORD_FIELD, password)
            self.click(*self.LOGIN_BTN)
            return HomeScreen(self.driver)  # 页面跳转

    class HomeScreen(BaseScreen):
        TITLE_LABEL = (AppiumBy.ID, "home_title")

        def get_title(self):
            return self.get_text(*self.TITLE_LABEL)
"""
import time
import pytest
from appium.webdriver.common.appiumby import AppiumBy
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException


class BaseScreen:
    """所有 Screen Object 的基类"""

    DEFAULT_TIMEOUT = 10

    def __init__(self, driver):
        self.driver = driver
        self.wait = WebDriverWait(driver, self.DEFAULT_TIMEOUT)

    # ── 元素定位 ──────────────────────────

    def find(self, by, value, timeout=None):
        """等待元素可见并返回"""
        t = timeout or self.DEFAULT_TIMEOUT
        return WebDriverWait(self.driver, t).until(
            EC.visibility_of_element_located((by, value))
        )

    def find_clickable(self, by, value, timeout=None):
        """等待元素可点击并返回"""
        t = timeout or self.DEFAULT_TIMEOUT
        return WebDriverWait(self.driver, t).until(
            EC.element_to_be_clickable((by, value))
        )

    def find_elements(self, by, value):
        """查找所有匹配元素（不等待）"""
        return self.driver.find_elements(by, value)

    def is_displayed(self, by, value, timeout=3) -> bool:
        """检查元素是否可见（不抛异常）"""
        try:
            WebDriverWait(self.driver, timeout).until(
                EC.visibility_of_element_located((by, value))
            )
            return True
        except TimeoutException:
            return False

    def is_present(self, by, value, timeout=3) -> bool:
        """检查元素是否存在于 DOM（不计可见性）"""
        try:
            WebDriverWait(self.driver, timeout).until(
                EC.presence_of_element_located((by, value))
            )
            return True
        except TimeoutException:
            return False

    # ── 元素操作 ──────────────────────────

    def click(self, by, value, timeout=None):
        """点击元素"""
        self.find_clickable(by, value, timeout).click()

    def type(self, by, value, text: str, clear_first=True, timeout=None):
        """输入文本"""
        el = self.find(by, value, timeout)
        if clear_first:
            el.clear()
        el.send_keys(text)

    def get_text(self, by, value, timeout=None) -> str:
        """获取元素文本"""
        return self.find(by, value, timeout).text

    def get_attribute(self, by, value, attr: str, timeout=None) -> str:
        """获取元素属性"""
        return self.find(by, value, timeout).get_attribute(attr)

    # ── 智能定位（Appium + 视觉兜底） ──────────────────────────

    def find_smart(self, by, value, description: str = "", timeout=None):
        """
        先尝试 Appium 原生定位，失败则用视觉模型兜底。

        Args:
            by: AppiumBy 策略
            value: 定位值
            description: 视觉兜底时的元素描述，如"底部导航栏的汇率换算Tab"
                         为空则用 value 作为描述

        Returns:
            WebElement（Appium 定位成功）或 None（仅视觉点击时）

        用法:
            # 原生定位优先
            el = screen.find_smart(AppiumBy.ID, "btn_login", "登录按钮")

            # 纯视觉定位（by=None 直接走视觉）
            screen.find_smart(None, None, "弹窗上的同意按钮")
        """
        desc = description or str(value or "")
        t = timeout or self.DEFAULT_TIMEOUT

        # 纯视觉模式（by 为 None）
        if by is None:
            try:
                from mobile_helpers import VisionHelper
                vh = VisionHelper(self.driver)
                ok = vh.locate_and_click(str(desc))
                if ok:
                    return None  # 视觉点击无 WebElement 可返回
                print(f"  👁️ 视觉定位失败: {desc}")
                return None
            except ImportError:
                print("  ⚠️ VisionHelper 不可用")
                return None

        # 先试 Appium 原生定位
        try:
            return self.find(by, value, timeout=t)
        except (TimeoutException, NoSuchElementException):
            pass

        # Appium 找不到 → 视觉兜底
        print(f"  🔍 Appium 未找到 {by}={value}，尝试视觉兜底...")
        self.screenshot("vision_fallback")
        try:
            from mobile_helpers import VisionHelper
            vh = VisionHelper(self.driver)
            ok = vh.locate_and_click(str(desc))
            if ok:
                return None
        except ImportError:
            print("  ⚠️ VisionHelper 不可用")
        return None

    # ── 屏幕级别操作 ──────────────────────────

    def swipe_up(self, duration=800):
        """向上滑动"""
        size = self.driver.get_window_size()
        start_x = size["width"] // 2
        start_y = int(size["height"] * 0.7)
        end_y = int(size["height"] * 0.3)
        self.driver.swipe(start_x, start_y, start_x, end_y, duration)

    def swipe_down(self, duration=800):
        """向下滑动"""
        size = self.driver.get_window_size()
        start_x = size["width"] // 2
        start_y = int(size["height"] * 0.3)
        end_y = int(size["height"] * 0.7)
        self.driver.swipe(start_x, start_y, start_x, end_y, duration)

    def scroll_to(self, text: str, max_swipes=5):
        """滚动直到找到包含指定文本的元素"""
        import time
        try:
            return self.driver.find_element(
                AppiumBy.ANDROID_UIAUTOMATOR,
                f'new UiScrollable(new UiSelector().scrollable(true))'
                f'.scrollIntoView(new UiSelector().text("{text}"))'
            )
        except NoSuchElementException:
            for _ in range(max_swipes):
                try:
                    return self.driver.find_element(
                        AppiumBy.XPATH,
                        f'//*[contains(@text,"{text}")]'
                    )
                except NoSuchElementException:
                    self.swipe_up()
                    time.sleep(0.5)
            return None

    def go_back(self):
        """Android 返回键"""
        self.driver.back()

    def screenshot(self, name: str):
        """保存截图（用于调试）"""
        from pathlib import Path
        Path("screenshots").mkdir(exist_ok=True)
        filepath = f"screenshots/{name}_{type(self).__name__}.png"
        self.driver.save_screenshot(filepath)
        print(f"📸 截图: {filepath}")
        return filepath

    # ── 页面状态 ──────────────────────────

    @property
    def page_source(self) -> str:
        """当前页面 XML"""
        return self.driver.page_source

    @property
    def current_activity(self) -> str:
        """当前 Activity"""
        return self.driver.current_activity

    @property
    def current_package(self) -> str:
        """当前包名"""
        return self.driver.current_package

    @property
    def screen_size(self) -> dict:
        """屏幕尺寸 {width, height}"""
        return self.driver.get_window_size()

    # ── 安全操作方法（防静默失效） ──────────────────────────

    def safe_click_and_verify(self, click_locator, verify_locator, timeout=None):
        """点击元素并验证另一元素出现。失败抛 AssertionError。"""
        t = timeout or self.DEFAULT_TIMEOUT
        self.find_clickable(*click_locator, timeout=t).click()
        try:
            WebDriverWait(self.driver, t).until(
                EC.visibility_of_element_located(verify_locator)
            )
        except TimeoutException:
            self.screenshot("click_verify_failed")
            pytest.fail(
                f"点击 {click_locator} 后验证元素未出现: {verify_locator}"
            )

    def safe_type_and_verify(self, by, value, text: str, timeout=None):
        """输入文本并验证内容写入。失败抛 AssertionError。"""
        t = timeout or self.DEFAULT_TIMEOUT
        el = WebDriverWait(self.driver, t).until(
            EC.element_to_be_clickable((by, value))
        )
        el.clear()
        el.send_keys(text)
        actual = el.text or el.get_attribute("text") or el.get_attribute("value")
        if actual != text:
            pytest.fail(f"输入验证失败: 期望'{text}'，实际'{actual}'")

    def assert_visible(self, by, value, timeout=None):
        """断言元素可见，不可见则测试失败"""
        t = timeout or self.DEFAULT_TIMEOUT
        try:
            WebDriverWait(self.driver, t).until(
                EC.visibility_of_element_located((by, value))
            )
        except TimeoutException:
            self.screenshot("assert_visible_failed")
            pytest.fail(f"元素不可见: {by}={value}")

    def assert_text(self, by, value, expected: str, timeout=None):
        """断言元素文本等于预期值"""
        t = timeout or self.DEFAULT_TIMEOUT
        el = WebDriverWait(self.driver, t).until(
            EC.visibility_of_element_located((by, value))
        )
        actual = el.text or el.get_attribute("text") or ""
        assert actual == expected, f"文本断言失败: 期望'{expected}'，实际'{actual}'"

    def debug_dump(self, name="debug"):
        """调试钩子：保存截图 + page_source 到 debug_dumps/ 方便发给 AI 分析"""
        from pathlib import Path
        debug_dir = Path("debug_dumps")
        debug_dir.mkdir(exist_ok=True)
        self.driver.save_screenshot(str(debug_dir / f"{name}.png"))
        with open(debug_dir / f"{name}.xml", "w", encoding="utf-8") as f:
            f.write(self.driver.page_source)
        print(f"🐛 调试转储: {debug_dir}/{name}.png + .xml")
