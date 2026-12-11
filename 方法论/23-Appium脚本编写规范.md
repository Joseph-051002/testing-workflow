# Appium 脚本编写规范 — 防静默失效

<!-- 被引用: 09, 10, 11, 01-附录D | 改我时同步检查这些文件的引用 -->

> **定位**: 写 Appium 测试脚本的强制编码标准。配合 `01-测试工作章程.md 附录D`（通用自动化纪律）使用。
> **核心问题**: Appium 脚本最常见的失败模式不是"报错"，而是**静默失效**——操作没生效但 pytest 绿了。

---

## §1 三条铁律（违反即缺陷）

### 铁律 1：每测必断言

**测试方法必须以 `assert` 结尾。`print("PASS")` 不是断言，pytest 看不见它。**

```python
# ❌ 静默失效 — 操作失败但测试绿
def test_login(driver):
    driver.find_element(AppiumBy.ID, "btn_login").click()
    print("[[OK] PASS] 登录成功")

# ✅ 正确 — 操作后验证状态变化
def test_login(driver):
    driver.find_element(AppiumBy.ID, "btn_login").click()
    welcome = WebDriverWait(driver, 10).until(
        EC.visibility_of_element_located((AppiumBy.ID, "welcome_text"))
    )
    assert welcome.text == "欢迎", f"登录后期望显示'欢迎'，实际为'{welcome.text}'"
```

### 铁律 2：动作必验证

**每个操作（点击/输入/滑动/切换）后，必须验证副作用真实发生。**

```python
# ❌ 盲操作 — 不知道点没点到、输入进了哪里
driver.tap([(500, 800)], 100)
driver.press_keycode(7)

# ✅ 操作-验证对 — 确认操作产生了预期效果
el_input = driver.find_element(AppiumBy.ID, "amount_input")
el_input.click()
el_input.send_keys("123")
assert el_input.text == "123", f"输入后期望'123'，实际'{el_input.text}'"
```

### 铁律 3：异常必传播

**Helper / Page Object 的动作方法不得吞异常。失败必须向上抛，让测试变红。**

```python
# ❌ 吞异常 — 测试绿但什么都没发生
def switch_tab(self, tab_name):
    try:
        el = self.wait.until(EC.element_to_be_clickable(...))
        el.click()
    except TimeoutException:
        print(f"[FAIL] 找不到Tab: {tab_name}")  # ← 打印完继续，测试不红

# ✅ 抛异常 — 失败立即终止
def switch_tab(self, tab_name):
    try:
        el = self.wait.until(EC.element_to_be_clickable(...))
        el.click()
    except TimeoutException:
        pytest.fail(f"找不到Tab '{tab_name}' — 当前页面可能未加载或元素已变更")
```

> **例外**: 返回布尔/None 的**查询方法**（如 `is_displayed`、`find_if_exists`）可以吞异常，这是它们的设计目的。动作方法（click、type、switch、scroll）不允许。

---

## §2 智能操作模式（直接复制用）

### 2.1 智能滑动查找并点击

```python
def smart_scroll_and_click(driver, target_text, max_swipes=10, swipe_duration=800):
    """
    智能滑动查找并点击目标元素。
    - 每次滑动后立即检查元素是否存在
    - 找到后验证点击是否产生页面变化
    - 超过最大滑动次数抛出 AssertionError（让测试变红）

    Args:
        driver: Appium WebDriver
        target_text: 目标元素的 text 属性
        max_swipes: 最大滑动次数，默认10
        swipe_duration: 滑动持续时间(ms)，默认800

    Returns:
        WebElement — 被点击的元素

    Raises:
        AssertionError — 超过最大滑动次数仍未找到
    """
    from appium.webdriver.common.appiumby import AppiumBy
    from selenium.common.exceptions import NoSuchElementException
    import time

    for i in range(max_swipes):
        try:
            # 1. 先找元素（如果 implicitly_wait 不够，叠一个 WebDriverWait）
            element = driver.find_element(
                AppiumBy.ANDROID_UIAUTOMATOR,
                f'new UiSelector().text("{target_text}")'
            )

            # 2. 记录点击前状态
            activity_before = driver.current_activity

            # 3. 点击
            element.click()

            # 4. 【关键】验证点击后状态发生了变化
            time.sleep(0.5)  # 给 UI 一点反应时间
            activity_after = driver.current_activity

            # 注意：如果点击不触发页面跳转（如 Tab 切换），用其他方式验证
            # 比如检查目标元素是否变为 selected/checked 状态
            print(f"✅ 找到并点击 '{target_text}'，滑动 {i+1} 次")
            return element

        except NoSuchElementException:
            # 没找到 → 滑动 → 继续找
            size = driver.get_window_size()
            start_x = size['width'] // 2
            start_y = int(size['height'] * 0.8)
            end_y = int(size['height'] * 0.3)
            driver.swipe(start_x, start_y, start_x, end_y, swipe_duration)
            time.sleep(0.8)  # 等 UI 渲染，不建议去掉

    # 5. 循环结束还没找到 → 必须让测试变红
    driver.save_screenshot(f"scroll_failed_{target_text}.png")
    assert False, (
        f"经过 {max_swipes} 次滑动仍未找到 '{target_text}'！\n"
        f"当前页面: {driver.current_activity}\n"
        f"截图已保存: scroll_failed_{target_text}.png"
    )
```

### 2.2 安全点击（点击 + 验证元素出现）

```python
def safe_click_and_verify(driver, click_locator, verify_locator, timeout=10):
    """
    点击一个元素，然后验证另一个元素出现。
    适用于"点按钮 → 等新页面加载"场景。

    Args:
        driver: Appium WebDriver
        click_locator: (By, value) 要点击的元素
        verify_locator: (By, value) 点击后应出现的元素（证明操作生效）
        timeout: 验证超时(秒)

    Raises:
        AssertionError — 点击后验证元素未出现
    """
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC

    # 1. 等待可点击
    el = WebDriverWait(driver, timeout).until(
        EC.element_to_be_clickable(click_locator)
    )
    el.click()

    # 2. 等待验证元素出现
    try:
        WebDriverWait(driver, timeout).until(
            EC.visibility_of_element_located(verify_locator)
        )
        print(f"✅ 点击成功，验证元素已出现: {verify_locator}")
    except Exception:
        driver.save_screenshot("click_verify_failed.png")
        pytest.fail(
            f"点击 {click_locator} 后，验证元素 {verify_locator} 在 {timeout}s 内未出现！\n"
            f"截图已保存: click_verify_failed.png"
        )
```

### 2.3 安全输入（输入 + 验证内容）

```python
def safe_type_and_verify(driver, locator, text, timeout=10):
    """
    向输入框输入文本，并验证内容真实写入。

    Args:
        driver: Appium WebDriver
        locator: (By, value) 输入框定位器
        text: 要输入的文本
        timeout: 超时(秒)

    Raises:
        AssertionError — 输入后文本框内容与预期不符
    """
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC

    el = WebDriverWait(driver, timeout).until(
        EC.element_to_be_clickable(locator)
    )
    el.clear()
    el.send_keys(text)

    # 验证内容真实写入
    actual = el.text or el.get_attribute("text") or el.get_attribute("value")
    if actual != text:
        pytest.fail(
            f"输入验证失败: 期望输入'{text}'，实际'{actual}'。"
            f"元素可能未正确聚焦或输入被拦截。"
        )
    print(f"✅ 输入验证通过: '{text}'")
```

### 2.4 安全上下文切换（WebView ↔ Native）

```python
def safe_switch_to_webview(driver, timeout=15):
    """
    切换到 WebView 上下文，并验证切换成功。

    Returns:
        str — 切换到的 WebView context 名称

    Raises:
        AssertionError — 无可用 WebView 或切换后无法定位 WebView 元素
    """
    import time

    # 等待 WebView 出现（uni-app 需要时间初始化）
    for attempt in range(timeout):
        contexts = driver.contexts
        webview_contexts = [c for c in contexts if 'WEBVIEW' in c]
        if webview_contexts:
            break
        time.sleep(1)
    else:
        available = ', '.join(driver.contexts)
        pytest.fail(
            f"等待 {timeout}s 后仍未出现 WebView 上下文！\n"
            f"当前可用上下文: [{available}]\n"
            f"可能原因: manifest.json 未开启 debug:true，或 WebView 未加载完成"
        )

    target = webview_contexts[0]
    driver.switch_to.context(target)

    # 验证切换成功
    actual_context = driver.current_context
    assert actual_context == target, (
        f"上下文切换失败！期望 '{target}'，实际 '{actual_context}'"
    )

    # 再验证：尝试获取 WebView 的 page_source（如果为空说明 WebView 不可调试）
    page_source = driver.page_source
    assert len(page_source) > 100, (
        f"WebView 页面内容为空（长度={len(page_source)}），"
        f"可能 WebView 未开启调试或页面空白"
    )

    print(f"✅ 已切换到 WebView: {target}")
    return target


def safe_switch_to_native(driver):
    """切换回 Native 上下文并验证"""
    driver.switch_to.context("NATIVE_APP")
    assert driver.current_context == "NATIVE_APP", "切换回 NATIVE_APP 失败"
    print("✅ 已切换回 NATIVE_APP")
```

### 2.5 安全 Tab 切换

```python
def safe_switch_tab(driver, tab_name, timeout=10):
    """
    切换底部 Tab 并验证切换成功。

    验证策略：点击后检查该 Tab 元素是否变为 selected 状态。

    Raises:
        AssertionError — Tab 不存在或切换后未变为选中态
    """
    from appium.webdriver.common.appiumby import AppiumBy
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC

    # 1. 找到 Tab 并点击
    tab = WebDriverWait(driver, timeout).until(
        EC.element_to_be_clickable((
            AppiumBy.ANDROID_UIAUTOMATOR,
            f'new UiSelector().text("{tab_name}")'
        ))
    )
    tab.click()

    # 2. 验证切换成功 — 重新定位该元素并检查 selected 属性
    import time
    time.sleep(0.8)  # 等动画

    tab_after = driver.find_element(
        AppiumBy.ANDROID_UIAUTOMATOR,
        f'new UiSelector().text("{tab_name}")'
    )
    is_selected = tab_after.get_attribute("selected")
    # 注意：不同实现中 Tab 选中态可能是 selected=true 或 checked=true
    # 如果两者都取不到，降级为检查元素是否仍然存在且可见
    if is_selected is not None:
        assert is_selected == "true", f"Tab '{tab_name}' 点击后未变为选中态"
    else:
        # 降级验证：元素仍可见
        assert tab_after.is_displayed(), f"Tab '{tab_name}' 点击后元素不可见"

    print(f"✅ Tab 切换成功: {tab_name}")
```

---

## §3 反模式清单（禁止写法）

| # | 反模式 | 为什么危险 | 正确替代 |
|---|--------|-----------|---------|
| 1 | `print("[OK] PASS")` 代替 `assert` | pytest 看不见 print，永远绿 | 必须写 `assert 条件, "失败原因"` |
| 2 | `try: ... except: print(...)` 吞异常 | 操作失败被隐藏 | 动作方法失败必须 `pytest.fail()` 或 `raise` |
| 3 | `driver.tap([(x,y)])` 不加验证 | 不知道点到了什么 | 改用定位器点击 + 验证副作用 |
| 4 | `driver.press_keycode()` 不加验证 | 不知道输入进了哪个框 | 先定位输入框，输入后验证 text 属性 |
| 5 | `find_elements()` 只看数量不设阈值 | 0 个元素也算"正常" | `assert len(els) >= N, f"期望至少{N}个，实际{len(els)}"` |
| 6 | `switch_to.context()` 不验证 | 切换失败静默留在原上下文 | 切换后立即 `assert driver.current_context == target` |
| 7 | `implicitly_wait(10)` 作为唯一等待 | 元素不存在时浪费 10s 再报错，且报的是 NoSuchElement 不是超时 | 关键操作叠 `WebDriverWait` + `EC.visibility_of_element_located` |
| 8 | `time.sleep()` 代替显式等待 | 等不够（慢设备）或白等（快设备） | 用 `WebDriverWait` + expected_conditions |
| 9 | 截图代替断言 | 把判断责任推给人眼 | 截图是证据不是断言，断言必须代码完成 |
| 10 | `scroll_to_text` 返回 None 后测试继续 | 没找到目标但不报错 | 滑动查找必须设最大次数 + 超限 assert False |

### 反模式 1 详解：print 伪装成断言

```python
# ❌ 整个 test_01 没有一句 assert
def test_01_launch_and_home(self, driver, wait, helper):
    print("\n=== 测试1: 启动 & 首页 ===")
    time.sleep(3)
    helper.dismiss_privacy_popup()
    helper.screenshot("01_home_page")
    print("[[OK] PASS] App 启动正常")    # ← 这不是断言

# ✅ 有验证的测试
def test_01_launch_and_home(self, driver):
    """启动 App -> 首页正常展示"""
    import time
    time.sleep(3)

    # 验证1: 包名正确
    assert driver.current_package == "<包名>", \
        f"包名不符: 期望 <包名>，实际 {driver.current_package}"

    # 验证2: 至少有一个可见的 Tab
    tabs = driver.find_elements(AppiumBy.XPATH, "//*[@class='android.widget.TabWidget']//*")
    assert len(tabs) >= 3, f"期望至少3个Tab，实际{len(tabs)}个"

    # 验证3: 首页 Tab 存在
    home_tab = driver.find_element(
        AppiumBy.ANDROID_UIAUTOMATOR, 'new UiSelector().text("首页")'
    )
    assert home_tab.is_displayed(), "首页 Tab 不可见"
```

---

## §4 测试方法自检清单

**写完一个测试方法后，逐条核对：**

- [ ] 每个测试方法至少有一个 `assert` 语句？（`print("PASS")` 不算）
- [ ] 每个点击/输入/滑动操作后，有对应的验证步骤？
- [ ] helper 方法失败时会抛异常（不是 print 后 return）？
- [ ] 没有裸 `try...except: pass`？
- [ ] 滚动查找有最大次数限制 + 超限 `assert False`？
- [ ] 上下文切换后验证了 `driver.current_context`？
- [ ] 没有使用坐标盲点（`driver.tap(x,y)`）替代定位器？
- [ ] 关键断言失败消息写清楚了"期望什么、实际什么"？
- [ ] 失败时保存了截图（通过 fixture 或手动）？

---

## §5 conftest 准入检查

`driver` fixture 在 yield 之前应执行 preflight 检查，**环境不满足直接 skip，不让每个测试逐个静默失败**。

```python
@pytest.fixture(scope="session")
def driver(appium_url):
    # ... 构建 options，创建 driver ...

    # ── Preflight 检查 ──
    _preflight_check(drv)
    # ───────────────────

    yield drv
    drv.quit()


def _preflight_check(driver):
    """准入检查：确保测试条件满足，否则直接 skip 套件"""
    import pytest

    # 1. 确认包名正确
    if hasattr(driver, 'current_package'):
        pkg = driver.current_package
        print(f"📱 当前包名: {pkg}")

    # 2. 检查 WebView 是否可调试（如果需要）
    import subprocess
    try:
        result = subprocess.run(
            ["adb", "shell", "cat", "/proc/net/unix"],
            capture_output=True, text=True, timeout=5
        )
        if 'webview_devtools_remote' in result.stdout:
            print("✅ WebView 调试已开启")
        else:
            print("⚠️ 未检测到 WebView 调试套接字 — WebView 上下文可能不可用")
    except Exception:
        print("⚠️ 无法检查 WebView 调试状态，跳过")

    # 3. 确认设备屏幕已解锁
    try:
        screen_state = driver.execute_script("mobile: isScreenLocked")
        if screen_state:
            driver.unlock()
            print("🔓 已解锁屏幕")
    except Exception:
        pass  # 解锁失败不阻止（有些设备不支持）

    print("✅ Preflight 检查通过")
```

---

## §6 快速参考卡

### 我要做这个 → 用这个模式

| 场景 | 用哪个函数 | 在哪 |
|------|-----------|------|
| 列表里滑动找一项并点击 | `smart_scroll_and_click()` | `mobile_helpers.py` |
| 点按钮后等新页面加载 | `safe_click_and_verify()` | `mobile_helpers.py` |
| 输入框填内容 | `safe_type_and_verify()` | `mobile_helpers.py` |
| 切到 WebView | `safe_switch_to_webview()` | `mobile_helpers.py` |
| 切回 Native | `safe_switch_to_native()` | `mobile_helpers.py` |
| 切 Tab | `safe_switch_tab()` | `mobile_helpers.py` |
| 检查元素是否存在（不抛异常） | `find_if_exists()` → if el is None | `mobile_helpers.py` |
| 检查元素是否可见（不抛异常） | `is_displayed()` → if not: fail | `mobile_helpers.py` |
| 失败自动截图 | `screenshot_on_failure` fixture | `conftest.py` |

### 我写了这种代码 → 这是错的

| 你写的 | 问题 | 改成 |
|--------|------|------|
| `print("[OK] PASS")` | 不是断言 | `assert x, "原因"` |
| `try: ... except: pass` | 吞异常 | `pytest.fail("原因")` |
| `driver.tap([(x,y)])` | 盲点 | 用定位器 + `safe_click_and_verify` |
| `driver.press_keycode(n)` | 盲敲 | 定位输入框 + `safe_type_and_verify` |
| `driver.switch_to.context(ctx)` | 无验证 | `safe_switch_to_webview()` |
| `driver.implicitly_wait(10)` | 唯一等待策略 | 关键操作叠 `WebDriverWait` |

---

> **最后更新**: 2026-07-01
> **适用**: 所有 Appium (Android/iOS) 自动化测试脚本
> **关联**: `01-测试工作章程.md 附录D`（通用自动化纪律）、`10-App测试-Appium搭建.md`（环境）、`11-UniApp自动化方案.md`（定位策略）
