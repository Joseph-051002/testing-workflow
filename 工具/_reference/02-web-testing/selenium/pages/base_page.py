"""Selenium Page Object 基类 —— 封装通用页面操作"""
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException


class BasePage:
    """所有 Page Object 的基类"""

    DEFAULT_TIMEOUT = 10

    def __init__(self, driver):
        self.driver = driver
        self.wait = WebDriverWait(driver, self.DEFAULT_TIMEOUT)

    # ── 元素等待 ──────────────────────────

    def find(self, by, value):
        """等待元素可见并返回"""
        return self.wait.until(EC.visibility_of_element_located((by, value)))

    def find_clickable(self, by, value):
        """等待元素可点击并返回"""
        return self.wait.until(EC.element_to_be_clickable((by, value)))

    def is_displayed(self, by, value, timeout=3) -> bool:
        """检查元素是否可见（不抛异常）"""
        try:
            WebDriverWait(self.driver, timeout).until(
                EC.visibility_of_element_located((by, value))
            )
            return True
        except TimeoutException:
            return False

    # ── 页面操作 ──────────────────────────

    def click(self, by, value):
        """点击元素"""
        self.find_clickable(by, value).click()

    def type(self, by, value, text: str):
        """输入文本"""
        el = self.find(by, value)
        el.clear()
        el.send_keys(text)

    def get_text(self, by, value) -> str:
        """获取元素文本"""
        return self.find(by, value).text

    def get_url(self) -> str:
        return self.driver.current_url

    def get_title(self) -> str:
        return self.driver.title
