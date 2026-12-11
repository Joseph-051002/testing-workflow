"""Selenium alternative against the local demo page."""

import os

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


def main() -> int:
    url = os.environ.get("WEB_BASE_URL", "http://127.0.0.1:8765")
    driver = webdriver.Chrome()
    try:
        driver.get(url)
        wait = WebDriverWait(driver, 10)
        heading = wait.until(EC.visibility_of_element_located((By.TAG_NAME, "h1")))
        assert heading.text == "测试演示页", f"标题不符：{heading.text}"
        field = driver.find_element(By.ID, "name")
        field.send_keys("测试者")
        assert field.get_attribute("value") == "测试者", "输入未生效"
        driver.find_element(By.ID, "submit").click()
        result = wait.until(EC.text_to_be_present_in_element((By.ID, "result"), "你好，测试者"))
        assert result, "提交后结果未更新"
    finally:
        driver.quit()
    print("演示页验证通过")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
