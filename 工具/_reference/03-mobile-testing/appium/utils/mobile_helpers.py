"""移动端测试工具库 —— 元素操作、手势、截图、ADB 命令封装

v2.0 更新 (2026-07-01): 新增 §安全操作方法，防止静默失效。
  详见 方法论/23-Appium脚本编写规范.md
"""
import time
import subprocess
import tempfile
from pathlib import Path
import pytest
from appium.webdriver.common.appiumby import AppiumBy
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException

# TouchAction 在新版 Appium 中已移除，改用 W3C Actions / driver.tap
try:
    from appium.webdriver.common.touch_action import TouchAction
    _has_touch_action = True
except ImportError:
    _has_touch_action = False


class MobileHelpers:
    """封装常用的移动端测试操作，配合 driver 使用"""

    def __init__(self, driver):
        self.driver = driver
        self.wait = WebDriverWait(driver, 10)

    # ── 元素等待 ──────────────────────────

    def find(self, by, value, timeout=10):
        """等待元素可见并返回"""
        return WebDriverWait(self.driver, timeout).until(
            EC.visibility_of_element_located((by, value))
        )

    def find_clickable(self, by, value, timeout=10):
        """等待元素可点击"""
        return WebDriverWait(self.driver, timeout).until(
            EC.element_to_be_clickable((by, value))
        )

    def find_if_exists(self, by, value, timeout=3):
        """尝试查找元素，超时返回 None（不抛异常）"""
        try:
            return WebDriverWait(self.driver, timeout).until(
                EC.presence_of_element_located((by, value))
            )
        except TimeoutException:
            return None

    def is_displayed(self, by, value, timeout=3) -> bool:
        """检查元素是否可见"""
        return self.find_if_exists(by, value, timeout) is not None

    def wait_and_click(self, by, value, timeout=10):
        """等待元素可点击后点击"""
        el = self.find_clickable(by, value, timeout)
        el.click()

    def wait_and_type(self, by, value, text: str, clear_first=True, timeout=10):
        """等待元素出现并输入文本"""
        el = self.find(by, value, timeout)
        if clear_first:
            el.clear()
        el.send_keys(text)

    def get_text(self, by, value, timeout=10) -> str:
        """获取元素文本"""
        return self.find(by, value, timeout).text

    def get_element_count(self, by, value) -> int:
        """获取匹配元素数量"""
        return len(self.driver.find_elements(by, value))

    # ── 手势操作 ──────────────────────────

    def swipe_up(self, duration=800):
        """向上滑动（从屏幕中间偏下 → 偏上）"""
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

    def swipe_left(self, duration=500):
        """向左滑动"""
        size = self.driver.get_window_size()
        start_x = int(size["width"] * 0.8)
        end_x = int(size["width"] * 0.2)
        y = size["height"] // 2
        self.driver.swipe(start_x, y, end_x, y, duration)

    def swipe_right(self, duration=500):
        """向右滑动"""
        size = self.driver.get_window_size()
        start_x = int(size["width"] * 0.2)
        end_x = int(size["width"] * 0.8)
        y = size["height"] // 2
        self.driver.swipe(start_x, y, end_x, y, duration)

    def scroll_to_text(self, text: str, max_swipes=5):
        """滚动查找包含指定文本的元素（Android UiAutomator2 原生滚动）"""
        try:
            el = self.driver.find_element(
                AppiumBy.ANDROID_UIAUTOMATOR,
                f'new UiScrollable(new UiSelector().scrollable(true))'
                f'.scrollIntoView(new UiSelector().text("{text}"))'
            )
            return el
        except NoSuchElementException:
            # 降级：手动滑动查找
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

    def tap(self, x, y):
        """轻点指定坐标"""
        self.driver.tap([(x, y)])

    def long_press(self, x, y, duration=1000):
        """长按指定坐标"""
        if _has_touch_action:
            TouchAction(self.driver).long_press(x=x, y=y, duration=duration).release().perform()
        else:
            # W3C Actions 替代
            from selenium.webdriver.common.actions.action_builder import ActionBuilder
            from selenium.webdriver.common.actions.pointer_input import PointerInput
            actions = ActionBuilder(self.driver, mouse=PointerInput("touch", "touch"))
            actions.pointer_action.move_to_location(x, y)
            actions.pointer_action.pointer_down()
            actions.pointer_action.pause(duration / 1000.0)
            actions.pointer_action.pointer_up()
            actions.perform()

    # ── 截图 ──────────────────────────

    def screenshot(self, name: str, directory="screenshots"):
        """保存截图到指定目录"""
        Path(directory).mkdir(parents=True, exist_ok=True)
        filepath = str(Path(directory) / f"{name}_{int(time.time())}.png")
        self.driver.save_screenshot(filepath)
        print(f"📸 截图: {filepath}")
        return filepath

    # ── 页面导航 ──────────────────────────

    def go_back(self):
        """Android 返回键"""
        self.driver.back()

    def go_home(self):
        """回到桌面（Android）"""
        self.driver.press_keycode(3)

    def get_current_activity(self) -> str:
        """获取当前 Activity 名称"""
        return self.driver.current_activity

    def get_current_package(self) -> str:
        """获取当前包名"""
        return self.driver.current_package

    # ── 安全操作方法（防静默失效） ──────────────────────────
    # 详见 方法论/23-Appium脚本编写规范.md

    def smart_scroll_and_click(self, target_text: str, max_swipes=10, swipe_duration=800):
        """
        智能滑动查找并点击目标元素。
        - 每次滑动后立即检查元素是否存在
        - 超过最大滑动次数抛出 AssertionError（让测试变红）

        Args:
            target_text: 目标元素的 text 属性
            max_swipes: 最大滑动次数
            swipe_duration: 滑动持续时间(ms)

        Returns:
            WebElement — 被点击的元素

        Raises:
            AssertionError — 超过最大滑动次数仍未找到
        """
        for i in range(max_swipes):
            try:
                element = self.driver.find_element(
                    AppiumBy.ANDROID_UIAUTOMATOR,
                    f'new UiSelector().text("{target_text}")'
                )
                activity_before = self.driver.current_activity
                element.click()
                time.sleep(0.5)
                print(f"✅ 找到并点击 '{target_text}'，滑动 {i+1} 次")
                return element
            except NoSuchElementException:
                size = self.driver.get_window_size()
                start_x = size['width'] // 2
                start_y = int(size['height'] * 0.8)
                end_y = int(size['height'] * 0.3)
                self.driver.swipe(start_x, start_y, start_x, end_y, swipe_duration)
                time.sleep(0.8)

        # 超限 → 必须失败
        self.screenshot(f"scroll_failed_{target_text}")
        assert False, (
            f"经过 {max_swipes} 次滑动仍未找到 '{target_text}'！\n"
            f"当前页面: {self.driver.current_activity}\n"
            f"截图已保存: scroll_failed_{target_text}"
        )

    def safe_click_and_verify(self, click_locator, verify_locator, timeout=10):
        """
        点击元素并验证另一个元素出现（证明操作生效）。

        Args:
            click_locator: (By, value) 要点击的元素
            verify_locator: (By, value) 点击后应出现的元素
            timeout: 验证超时(秒)

        Raises:
            AssertionError — 点击后验证元素未出现
        """
        el = WebDriverWait(self.driver, timeout).until(
            EC.element_to_be_clickable(click_locator)
        )
        el.click()

        try:
            WebDriverWait(self.driver, timeout).until(
                EC.visibility_of_element_located(verify_locator)
            )
            print(f"✅ 点击成功，验证元素已出现: {verify_locator}")
        except TimeoutException:
            self.screenshot("click_verify_failed")
            pytest.fail(
                f"点击 {click_locator} 后，验证元素 {verify_locator} 在 {timeout}s 内未出现！\n"
                f"截图已保存: click_verify_failed"
            )

    def safe_type_and_verify(self, locator, text: str, timeout=10):
        """
        向输入框输入文本并验证内容真实写入。

        Args:
            locator: (By, value) 输入框定位器
            text: 要输入的文本
            timeout: 超时(秒)

        Raises:
            AssertionError — 输入后文本框内容与预期不符
        """
        el = WebDriverWait(self.driver, timeout).until(
            EC.element_to_be_clickable(locator)
        )
        el.clear()
        el.send_keys(text)

        actual = el.text or el.get_attribute("text") or el.get_attribute("value")
        if actual != text:
            pytest.fail(
                f"输入验证失败: 期望输入'{text}'，实际'{actual}'。"
                f"元素可能未正确聚焦或输入被拦截。"
            )
        print(f"✅ 输入验证通过: '{text}'")

    def safe_switch_to_webview(self, timeout=15):
        """
        切换到 WebView 上下文并验证切换成功。

        Returns:
            str — WebView context 名称

        Raises:
            AssertionError — 无可用 WebView 或切换失败
        """
        webview_contexts = []
        for attempt in range(timeout):
            contexts = self.driver.contexts
            webview_contexts = [c for c in contexts if 'WEBVIEW' in c]
            if webview_contexts:
                break
            time.sleep(1)
        else:
            available = ', '.join(self.driver.contexts)
            pytest.fail(
                f"等待 {timeout}s 后仍未出现 WebView 上下文！\n"
                f"当前可用上下文: [{available}]\n"
                f"可能原因: manifest.json 未开启 debug:true，或 WebView 未加载完成"
            )

        target = webview_contexts[0]
        self.driver.switch_to.context(target)

        actual = self.driver.current_context
        assert actual == target, (
            f"上下文切换失败！期望 '{target}'，实际 '{actual}'"
        )

        page_source = self.driver.page_source
        assert len(page_source) > 100, (
            f"WebView 页面内容为空（长度={len(page_source)}），"
            f"可能 WebView 未开启调试或页面空白"
        )

        print(f"✅ 已切换到 WebView: {target}")
        return target

    def safe_switch_to_native(self):
        """切换回 Native 上下文并验证"""
        self.driver.switch_to.context("NATIVE_APP")
        assert self.driver.current_context == "NATIVE_APP", "切换回 NATIVE_APP 失败"
        print("✅ 已切换回 NATIVE_APP")

    def safe_switch_tab(self, tab_name: str, timeout=10):
        """
        切换底部 Tab 并验证切换成功。

        Raises:
            AssertionError — Tab 不存在或切换后未变为选中态
        """
        tab = WebDriverWait(self.driver, timeout).until(
            EC.element_to_be_clickable((
                AppiumBy.ANDROID_UIAUTOMATOR,
                f'new UiSelector().text("{tab_name}")'
            ))
        )
        tab.click()
        time.sleep(0.8)

        # 验证：重新定位并检查 selected 属性
        tab_after = self.driver.find_element(
            AppiumBy.ANDROID_UIAUTOMATOR,
            f'new UiSelector().text("{tab_name}")'
        )
        is_selected = tab_after.get_attribute("selected")
        if is_selected is not None:
            assert is_selected == "true", f"Tab '{tab_name}' 点击后未变为选中态"
        else:
            assert tab_after.is_displayed(), f"Tab '{tab_name}' 点击后元素不可见"

        print(f"✅ Tab 切换成功: {tab_name}")

    def assert_element_visible(self, by, value, timeout=10):
        """断言元素可见，不可见则测试失败"""
        try:
            WebDriverWait(self.driver, timeout).until(
                EC.visibility_of_element_located((by, value))
            )
        except TimeoutException:
            self.screenshot("assert_visible_failed")
            pytest.fail(f"元素在 {timeout}s 内不可见: {by}={value}")

    def assert_element_text(self, by, value, expected: str, timeout=10):
        """断言元素文本等于预期值"""
        el = WebDriverWait(self.driver, timeout).until(
            EC.visibility_of_element_located((by, value))
        )
        actual = el.text or el.get_attribute("text") or ""
        assert actual == expected, (
            f"文本断言失败: 期望'{expected}'，实际'{actual}'"
        )

    def debug_dump(self, name="debug"):
        """调试钩子：保存截图 + page_source，方便发给 AI 分析定位问题"""
        from pathlib import Path
        debug_dir = Path("debug_dumps")
        debug_dir.mkdir(exist_ok=True)
        self.driver.save_screenshot(str(debug_dir / f"{name}.png"))
        with open(debug_dir / f"{name}.xml", "w", encoding="utf-8") as f:
            f.write(self.driver.page_source)
        print(f"🐛 调试转储: {debug_dir}/{name}.png + .xml")
        print(f"   把这两个文件发给 AI 分析：'为什么定位器找不到这个元素？'")

    # ── 弹窗处理（不猜文案，检测存在性） ──────────────────────────

    def is_dialog_present(self) -> bool:
        """
        检测当前屏幕是否有弹窗/对话框遮挡。
        不靠文案猜测 — 靠结构特征 + 视觉模型（如果可用）。
        """
        page_source = self.driver.page_source

        # 检查1: Android 原生弹窗类名
        dialog_markers = [
            'android.widget.Dialog',
            'android.app.AlertDialog',
            'android.widget.PopupWindow',
        ]
        for marker in dialog_markers:
            if marker in page_source:
                return True

        # 检查2: 底部 Tab 是否被遮挡
        try:
            nav_elements = self.driver.find_elements(
                AppiumBy.XPATH,
                "//*[contains(@resource-id, 'tab') or contains(@resource-id, 'nav') or contains(@resource-id, 'bottom')]"
            )
            for el in nav_elements:
                if el.is_displayed():
                    return False  # 导航栏可见 → 无弹窗遮挡
        except Exception:
            pass

        # 检查3: 用视觉模型（如果已配置）
        try:
            from vision_locator import get_locator
            vl = get_locator()
            if vl:
                result = vl.detect_dialog(self.driver)
                if result.get("found"):
                    print(f"  👁️ 视觉模型检测到弹窗: {result.get('title', '')}")
                    print(f"     按钮: {result.get('buttons', [])}")
                    return True
        except ImportError:
            pass
        except Exception as e:
            print(f"  ⚠️ 视觉模型弹窗检测异常: {e}")

        return False

    def smart_dismiss_dialog(self, timeout=15):
        """
        智能解除弹窗：不猜文案，遍历所有可点击元素 + 视觉模型辅助。

        流程:
          1. 检测弹窗是否存在（is_dialog_present）
          2. 优先问视觉模型"点哪个按钮能关"
          3. 如果视觉模型不可用，遍历所有 clickable 元素
          4. 每次点击后重新检测弹窗是否消失
          5. 超时 → pytest.fail + 截图 + 证据

        Returns:
            True — 弹窗已解除（或本来就没有）
        """
        start = time.time()

        # 先检查有没有弹窗
        if not self.is_dialog_present():
            print("✅ 无弹窗遮挡")
            return True

        print("🔔 检测到弹窗，开始智能解除...")

        # ── 策略1: 视觉循环 — 每次弹窗变化后重新检测按钮 ──
        try:
            from vision_locator import get_locator
            vl = get_locator()
            if vl:
                tried_btns = set()
                vision_rounds = 0

                while vision_rounds < 5 and self.is_dialog_present():
                    vision_rounds += 1
                    dialog_info = vl.detect_dialog(self.driver)
                    if not dialog_info.get("found"):
                        break

                    buttons = dialog_info.get("buttons", [])
                    title = dialog_info.get("title", "")
                    print(f"  📋 弹窗#{vision_rounds}: '{title}' → 按钮: {[b.get('text', str(b)) for b in buttons]}")

                    if not buttons:
                        break

                    clicked_this_round = False
                    for btn in buttons:
                        btn_text = btn.get("text", str(btn))
                        if not btn_text or len(btn_text) > 20 or btn_text in tried_btns:
                            continue

                        print(f"  👆 视觉点击: '{btn_text}'")
                        success = vl.tap_element_by_vision(self.driver, btn_text)
                        tried_btns.add(btn_text)
                        if success:
                            clicked_this_round = True
                            time.sleep(1.5)
                            if not self.is_dialog_present():
                                print(f"  ✅ 弹窗已解除（视觉点击 '{btn_text}'）")
                                return True
                            # 弹窗还在但可能变了 → break 内层循环，重新检测
                            break

                    if not clicked_this_round:
                        break  # 所有按钮都试过了，跳出视觉循环
        except ImportError:
            pass
        except Exception as e:
            print(f"  ⚠️ 视觉模型辅助失败: {e}")

        # ── 策略2: 遍历所有可点击元素 ──
        tried = set()
        while time.time() - start < timeout:
            if not self.is_dialog_present():
                print("✅ 弹窗已解除")
                return True

            clickable = self.driver.find_elements(
                AppiumBy.XPATH,
                "//*[@clickable='true']"
            )
            for el in clickable:
                try:
                    text = (el.get_attribute("text") or
                            el.get_attribute("content-desc") or "")
                    bounds = el.get_attribute("bounds") or ""
                    uid = f"{text[:30]}|{bounds}"

                    if uid in tried or not el.is_displayed():
                        continue
                    tried.add(uid)

                    el.click()
                    print(f"  🖱️ 尝试点击: '{text[:30]}' @ {bounds}")
                    time.sleep(0.5)

                    if not self.is_dialog_present():
                        print(f"  ✅ 弹窗已解除（点击了'{text[:20]}'）")
                        return True
                except Exception:
                    continue

            # 策略3: 返回键
            self.driver.back()
            time.sleep(0.5)
            if not self.is_dialog_present():
                print("  ✅ 弹窗已解除（返回键）")
                return True

            # 策略4: 点屏幕外侧
            size = self.driver.get_window_size()
            for edge_x in [50, size['width'] - 50]:
                for edge_y in [size['height'] // 2, int(size['height'] * 0.2)]:
                    self.driver.tap([(edge_x, edge_y)], 50)
                    time.sleep(0.3)
                    if not self.is_dialog_present():
                        print(f"  ✅ 弹窗已解除（点击边缘 ({edge_x},{edge_y})）")
                        return True

        # ── 超时 → 自曝 ──
        self.screenshot("dialog_stuck")
        page_source = self.driver.page_source

        # 找弹窗相关 XML 片段
        import re
        dialog_match = re.search(
            r'<(?:Dialog|PopupWindow|AlertDialog)[^>]*>',
            page_source
        )
        context = ""
        if dialog_match:
            pos = dialog_match.start()
            context = page_source[max(0, pos-300):pos+800]

        pytest.fail(
            f"⛔ 弹窗在 {timeout}s 内无法自动解除！\n"
            f"---弹窗周边XML---\n{context}\n"
            f"---\n截图已保存: dialog_stuck\n"
            f"请查看截图，告知弹窗按钮的文案/位置，我来改进策略。"
        )


# ── ADB 命令工具（纯 Python，不依赖 Appium） ──

class AdbHelper:
    """ADB 命令封装 —— 适用于 Android 设备管理、APK 安装、截图等"""

    def __init__(self, device_id: str | None = None):
        self.device_id = device_id

    def _cmd(self, *args) -> list[str]:
        cmd = ["adb"]
        if self.device_id:
            cmd += ["-s", self.device_id]
        cmd.extend(args)
        return cmd

    def _run(self, *args, timeout=15) -> tuple[bool, str, str]:
        """执行 ADB 命令，返回 (成功, stdout, stderr)"""
        try:
            result = subprocess.run(
                self._cmd(*args), capture_output=True, text=True, timeout=timeout
            )
            return result.returncode == 0, result.stdout.strip(), result.stderr.strip()
        except Exception as e:
            return False, "", str(e)

    def devices(self) -> list[str]:
        """列出已连接设备"""
        ok, out, _ = self._run("devices")
        if not ok:
            return []
        lines = out.split("\n")[1:]
        return [l.split("\t")[0] for l in lines if "\tdevice" in l]

    def install(self, apk_path: str) -> bool:
        """安装 APK"""
        ok, out, err = self._run("install", "-r", apk_path, timeout=120)
        return ok and "Success" in out

    def uninstall(self, package: str) -> bool:
        """卸载 App"""
        ok, out, _ = self._run("uninstall", package)
        return ok

    def start_app(self, package: str, activity: str):
        """启动 App"""
        return self._run("shell", "am", "start", "-n", f"{package}/{activity}")

    def stop_app(self, package: str):
        """强制停止 App"""
        return self._run("shell", "am", "force-stop", package)

    def screenshot(self, local_path: str) -> bool:
        """ADB 截图并拉到本地（需 MSYS_NO_PATHCONV=1 前缀在 Git Bash 中）"""
        ok, _, _ = self._run("shell", "screencap", "/sdcard/sc.png")
        if not ok:
            return False
        ok, _, _ = self._run("pull", "/sdcard/sc.png", local_path)
        return ok

    def get_current_activity(self) -> str:
        """获取当前 Activity"""
        ok, out, _ = self._run(
            "shell", "dumpsys", "window", timeout=5
        )
        if ok:
            for line in out.split("\n"):
                if "mCurrentFocus" in line:
                    return line.strip()
        return ""

    def get_package_list(self, filter_keyword: str = "") -> list[str]:
        """列出所有已安装包，可按关键词过滤"""
        ok, out, _ = self._run("shell", "pm", "list", "packages")
        if not ok:
            return []
        packages = [l.replace("package:", "").strip() for l in out.split("\n") if l]
        if filter_keyword:
            packages = [p for p in packages if filter_keyword in p]
        return packages

    def get_app_info(self, package: str) -> dict:
        """获取 App 基本信息"""
        ok, out, _ = self._run("shell", "dumpsys", "package", package, timeout=10)
        if not ok:
            return {}
        info = {"package": package}
        for line in out.split("\n"):
            if "versionName=" in line:
                info["version_name"] = line.split("versionName=")[1].strip()
            if "versionCode=" in line and "versionCode" not in info:
                info["version_code"] = line.split("versionCode=")[1].split()[0].strip()
        return info


# ── 视觉辅助（GLM-4.6V 集成） ──────────────────────────

class VisionHelper:
    """
    视觉模型辅助定位器 — 当 Appium XML 找不到元素时的兜底方案。

    用途:
      - 弹窗检测 + 解除（不猜文案）
      - 图标 Tab 识别（无 text 属性时）
      - WebView 内容读取（调试未开启时）
      - 操作前后对比验证

    依赖:
      vision_locator.py + GLM-4.6V API key

    用法:
      vh = VisionHelper(driver)
      vh.smart_dismiss_dialog()           # 视觉辅助解除弹窗
      vh.locate_and_click("汇率换算")      # 视觉定位 + 点击
      texts = vh.read_screen_text()       # 读取屏幕上的文字
    """

    def __init__(self, driver, api_key: str | None = None):
        self.driver = driver
        self._locator = None
        self._api_key = api_key

    @property
    def locator(self):
        """延迟加载 VisionLocator"""
        if self._locator is None:
            try:
                from vision_locator import get_locator, set_api_key
                if self._api_key:
                    set_api_key(self._api_key)
                self._locator = get_locator()
            except ImportError:
                print("⚠️ vision_locator 模块未安装，视觉功能不可用")
                return None
        return self._locator

    def available(self) -> bool:
        """检查视觉功能是否可用"""
        return self.locator is not None

    # ── 高级操作 ──────────────────────────

    def describe_screen(self) -> dict:
        """描述当前屏幕内容，返回结构化信息"""
        if not self.locator:
            return {"error": "视觉模块不可用"}
        return self.locator.describe_screen(self.driver)

    def detect_dialog(self) -> dict:
        """检测弹窗"""
        if not self.locator:
            return {"found": False, "error": "视觉模块不可用"}
        return self.locator.detect_dialog(self.driver)

    def locate_and_click(self, description: str) -> bool:
        """
        用自然语言描述找元素 → 视觉定位 → 点击。

        Args:
            description: 如 "底部的汇率换算Tab"、"弹窗上的同意按钮"

        Returns:
            True 如果找到并点击成功
        """
        if not self.locator:
            print(f"  ⚠️ 视觉模块不可用，无法定位: '{description}'")
            return False
        return self.locator.tap_element_by_vision(self.driver, description)

    def read_screen_text(self, region: str = "") -> list[str]:
        """读取屏幕上的文字"""
        if not self.locator:
            return []
        result = self.locator.read_text(self.driver, region)
        return [t.get("content", str(t)) for t in result.get("texts", [])]

    def compare_screens(self, before_desc: str = "操作前", after_desc: str = "操作后",
                        question: str = "") -> dict:
        """
        对比两张截图。after_desc 对应的截图取自当前 driver 状态。
        before_desc 对应的截图需要调用前自己保存。
        """
        if not self.locator:
            return {"changed": False, "error": "视觉模块不可用"}
        after = self.driver.get_screenshot_as_base64()
        return self.locator.compare_screens(self._last_before or after, after, question)

    # ── 图标 Tab 专用 ──────────────────────────

    def identify_bottom_tabs(self) -> list[dict]:
        """
        识别底部导航栏的 Tab（特别适合纯图标无文字的场景）。

        Returns:
            [
                {"index": 0, "icon": "房子图标", "label": "首页", "position": "左下"},
                {"index": 1, "icon": "货币符号", "label": "汇率换算", "position": "中下"},
                ...
            ]

        配合等分坐标点击：
            vh.tap_tab_by_index(0)  # 点击第一个 Tab
        """
        if not self.locator:
            return []
        desc = self.locator.describe_screen(self.driver)
        tabs = desc.get("bottom_tabs", [])
        result = []
        for i, tab in enumerate(tabs):
            result.append({
                "index": i,
                "description": tab,
                "label": tab,
            })
        return result

    def tap_tab_by_index(self, index: int, total_tabs: int = 4):
        """
        按底部导航栏等分位置点击第 N 个 Tab。
        不需要知道图标长什么样 — 只要知道有几个 Tab。
        """
        size = self.driver.get_window_size()
        w, h = size['width'], size['height']
        tab_width = w / total_tabs
        x = int(tab_width * index + tab_width / 2)
        y = int(h * 0.95)

        print(f"  👆 点击底部第 {index} 个 Tab: ({x}, {y})")
        self.driver.tap([(x, y)])
        time.sleep(0.5)
        return True

    def tap_tab_by_description(self, description: str):
        """
        先问视觉模型"这个图标是什么"，再按等分定位点击。

        流程:
          1. 视觉模型分析底部导航栏
          2. 找到 description 对应的 index
          3. 按等分坐标点击
        """
        tabs = self.identify_bottom_tabs()
        if not tabs:
            print(f"  ⚠️ 无法识别底部 Tab，尝试视觉定位点击")
            return self.locate_and_click(f"底部导航栏的{description}")

        for tab in tabs:
            if description in tab.get("description", "") or description in tab.get("label", ""):
                return self.tap_tab_by_index(tab["index"], len(tabs))

        # 没匹配到 → 回退到视觉定位
        print(f"  👁️ Tab 列表未匹配 '{description}'，回退到视觉定位")
        return self.locate_and_click(f"底部导航栏的{description}")

    def take_snapshot(self, label: str):
        """保存当前屏幕截图 + 页面描述，用于调试"""
        from pathlib import Path
        d = Path("debug_dumps")
        d.mkdir(exist_ok=True)
        b64 = self.driver.get_screenshot_as_base64()
        import base64 as b64m
        with open(d / f"{label}.png", "wb") as f:
            f.write(b64m.b64decode(b64))

        if self.locator:
            desc = self.locator.describe_screen(b64, detail="quick")
            with open(d / f"{label}_vision.txt", "w", encoding="utf-8") as f:
                f.write(str(desc))

        print(f"📸 快照: debug_dumps/{label}.png + _vision.txt")


# ── 滚动检测与智能遍历 ──────────────────────────

class ScrollHelper:
    """
    滚动检测器 — 解决"不知道能不能滚、不知道滚没滚到底"的问题。

    用法:
      sh = ScrollHelper(driver)
      if sh.is_scrollable():
          items = sh.scroll_and_collect(
              item_locator=(AppiumBy.ID, "item_title"),
              max_scrolls=20
          )
          print(f"共发现 {len(items)} 个列表项")
    """

    def __init__(self, driver):
        self.driver = driver

    def is_scrollable(self) -> bool:
        """
        检测当前页面是否有可滚动区域。
        不靠猜 — 直接查 page_source 里有没有滚动容器。
        """
        page_source = self.driver.page_source
        scroll_markers = [
            'ScrollView',
            'RecyclerView',
            'ListView',
            'HorizontalScrollView',
            'NestedScrollView',
            'ViewPager',
            'scrollable="true"',
        ]
        found = [m for m in scroll_markers if m in page_source]
        if found:
            print(f"  📜 检测到可滚动容器: {found}")
            return True
        else:
            print(f"  📄 页面无可滚动容器")
            return False

    def scroll_down_one_page(self, duration=600):
        """向下滚动一屏"""
        size = self.driver.get_window_size()
        w, h = size['width'], size['height']
        start_x = w // 2
        start_y = int(h * 0.75)
        end_y = int(h * 0.25)
        self.driver.swipe(start_x, start_y, start_x, end_y, duration)
        time.sleep(0.6)  # 等 UI 渲染

    def scroll_up_one_page(self, duration=600):
        """向上滚动一屏"""
        size = self.driver.get_window_size()
        w, h = size['width'], size['height']
        start_x = w // 2
        start_y = int(h * 0.25)
        end_y = int(h * 0.75)
        self.driver.swipe(start_x, start_y, start_x, end_y, duration)
        time.sleep(0.6)

    def has_reached_bottom(self) -> bool:
        """
        判断是否滚到底了。
        方法: 截屏 → 滚一下 → 截屏 → 对比底部区域是否相同。
        不需要 API 调用 — 纯像素 hash 比较。
        """
        import hashlib
        import base64 as b64m

        def bottom_hash(b64_str):
            """取截图底部 30% 区域的 hash"""
            data = b64m.b64decode(b64_str)
            # 用简单的字节采样替代完整 PNG 解码（够快够用）
            # 取后半段字节（对应图片下半部分）
            third = len(data) // 3
            return hashlib.md5(data[-third:]).hexdigest()

        before_b64 = self.driver.get_screenshot_as_base64()
        before_h = bottom_hash(before_b64)

        self.scroll_down_one_page()

        after_b64 = self.driver.get_screenshot_as_base64()
        after_h = bottom_hash(after_b64)

        reached = before_h == after_h
        if reached:
            print("  ⏹️ 已到达底部（截图对比无变化）")
        return reached

    def has_more_content_vision(self) -> bool:
        """
        用视觉模型判断下方是否还有更多内容。
        仅在 has_reached_bottom() 不确定时作为二次确认。
        """
        try:
            from vision_locator import get_locator
            vl = get_locator()
            if vl:
                b64 = self.driver.get_screenshot_as_base64()
                resp = vl._call(b64, "这张截图里的列表/页面是否还有更多内容在屏幕下方没有显示？只回答 YES 或 NO，再加一句简短原因。",
                                model="glm-4v-flash")
                if isinstance(resp, str) and resp.strip().upper().startswith("YES"):
                    return True
        except Exception:
            pass
        return False

    def scroll_until_bottom(self, max_scrolls=20) -> int:
        """
        向下滚动直到到达底部。
        返回滚动了多少次。
        """
        if not self.is_scrollable():
            return 0

        for i in range(max_scrolls):
            if self.has_reached_bottom():
                return i + 1
            print(f"  📜 滚动 {i+1}/{max_scrolls}")

        # 达到最大次数 → 用视觉模型二次确认
        if self.has_more_content_vision():
            print(f"  ⚠️ 已滚 {max_scrolls} 次，视觉模型认为仍有内容，继续...")
            # 继续滚（但给一个硬上限）
            for j in range(max_scrolls, max_scrolls + 10):
                if self.has_reached_bottom():
                    return j + 1
                print(f"  📜 滚动 {j+1}")

        return max_scrolls

    def scroll_and_collect(self, item_locator, max_scrolls=20, key_attr="text"):
        """
        滚到底的同时收集所有唯一列表项。

        Args:
            item_locator: (By, value) 每个列表项的定位器
            max_scrolls: 最大滚动次数
            key_attr: 用于去重的属性（text / content-desc / resource-id）

        Returns:
            list[str] — 去重后的列表项文本集合
        """
        seen = set()
        result = []

        for i in range(max_scrolls + 1):
            # 收集当前页面的项
            items = self.driver.find_elements(*item_locator)
            for el in items:
                try:
                    key = el.get_attribute(key_attr) or el.text or ""
                    if key and key not in seen:
                        seen.add(key)
                        result.append(key)
                except Exception:
                    continue

            print(f"  📜 第{i}屏: {len(items)} 个元素, 累计去重 {len(result)} 个")

            # 滚前先判断
            if i < max_scrolls and not self.has_reached_bottom():
                continue  # has_reached_bottom 内部已经滚了
            else:
                break

        return result

    def scroll_to_element(self, target_text: str, max_scrolls=15) -> bool:
        """
        在可滚动页面中查找目标文本的元素，找到后点击。
        与 smart_scroll_and_click 不同：这个会先判断页面是否可滚动，
        并且滚动步长是一整屏而不是微量滑动。

        Returns:
            True 如果找到并点击成功
        """
        if not self.is_scrollable():
            # 不可滚动 → 在当前可见区域找
            try:
                el = self.driver.find_element(
                    AppiumBy.ANDROID_UIAUTOMATOR,
                    f'new UiSelector().text("{target_text}")'
                )
                el.click()
                return True
            except NoSuchElementException:
                print(f"  ⚠️ 页面不可滚动且当前屏幕无 '{target_text}'")
                return False

        for i in range(max_scrolls):
            try:
                el = self.driver.find_element(
                    AppiumBy.ANDROID_UIAUTOMATOR,
                    f'new UiSelector().text("{target_text}")'
                )
                el.click()
                print(f"  ✅ 找到 '{target_text}'，滚动 {i} 次")
                return True
            except NoSuchElementException:
                if self.has_reached_bottom():
                    break

        print(f"  ❌ 滚动 {max_scrolls} 次仍未找到 '{target_text}'")
        return False


# ── 瞬态弹窗捕获（Toast / 加载提示 / 网络错误） ──────────

class TransientCapture:
    """
    瞬态 UI 捕获器 — 后台持续截图 + 事后回溯查找一闪而过的弹窗。

    适用场景:
      - Toast 消息（出现 1-2 秒消失）
      - 网络超时提示（自动关闭）
      - 加载中/发送成功/失败提示
      - 任何 appium page_source 来不及抓的瞬态元素

    用法:
      tc = TransientCapture(driver)
      tc.start()                          # 开始后台截图

      # ... 执行可能触发瞬态弹窗的操作 ...
      driver.find_element(...).click()

      # 检查刚才有没有瞬态弹窗
      findings = tc.check_recent(seconds=5)  # 检查过去5秒的截图
      # → {"found": True, "content": "网络连接超时", "screenshot_index": 3, ...}

      tc.stop()                            # 停止后台截图
    """

    def __init__(self, driver, interval=0.3, buffer_size=30):
        """
        Args:
            driver: Appium WebDriver
            interval: 截图间隔（秒），默认 300ms
            buffer_size: 环形缓冲区大小（张数），默认 30 张 = ~9 秒
        """
        self.driver = driver
        self.interval = interval
        self.buffer_size = buffer_size
        self._buffer = []          # [(timestamp, b64_screenshot), ...]
        self._running = False
        self._thread = None

    def start(self):
        """启动后台截图线程"""
        if self._running:
            return
        self._running = True
        import threading
        self._thread = threading.Thread(target=self._capture_loop, daemon=True)
        self._thread.start()
        print(f"📸 瞬态捕获已启动（每 {self.interval}s 截图，保留 {self.buffer_size} 张）")

    def stop(self):
        """停止后台截图线程"""
        self._running = False
        if self._thread:
            self._thread.join(timeout=2)
        print(f"📸 瞬态捕获已停止（共捕获 {len(self._buffer)} 张截图）")

    def _capture_loop(self):
        """后台线程：持续截图存入环形缓冲区"""
        while self._running:
            try:
                b64 = self.driver.get_screenshot_as_base64()
                self._buffer.append((time.time(), b64))
                # 环形缓冲区 — 超出容量删最旧的
                if len(self._buffer) > self.buffer_size:
                    self._buffer = self._buffer[-self.buffer_size:]
            except Exception as e:
                print(f"  ⚠️ 瞬态截图失败: {e}")
            time.sleep(self.interval)

    def check_recent(self, seconds=5) -> dict:
        """
        检查最近 N 秒的截图缓冲区中是否有瞬态弹窗。

        策略:
          1. 取过去 seconds 秒内的截图
          2. 相邻截图两两比较，找出变化最大的那张（弹窗出现/消失帧）
          3. 把变化最大的帧发给视觉模型识别

        Returns:
          {
            "found": bool,
            "content": "弹窗/Toast 的文字内容" 或 "",
            "type": "toast / dialog / loading / error / none",
            "screenshot_saved": "文件路径" 或 ""
          }
        """
        import base64 as b64m

        if not self._buffer:
            return {"found": False, "content": "", "type": "none"}

        # 取最近 seconds 秒的截图
        cutoff = time.time() - seconds
        recent = [(ts, b64) for ts, b64 in self._buffer if ts >= cutoff]

        if len(recent) < 3:
            return {"found": False, "content": "", "type": "none",
                    "note": f"缓冲区只有 {len(recent)} 张截图（{seconds}s 内）"}

        # 找变化最大的相邻帧对
        import hashlib
        max_diff_idx = 0
        max_diff_val = 0
        for i in range(len(recent) - 1):
            h1 = hashlib.md5(b64m.b64decode(recent[i][1])).hexdigest()
            h2 = hashlib.md5(b64m.b64decode(recent[i+1][1])).hexdigest()
            diff = sum(a != b for a, b in zip(h1, h2))
            if diff > max_diff_val:
                max_diff_val = diff
                max_diff_idx = i

        # 如果所有帧都一样 → 没有瞬态弹窗
        if max_diff_val < 2:
            return {"found": False, "content": "", "type": "none",
                    "note": "截图无明显变化"}

        # 取变化发生后的那张截图（弹窗出现帧）
        target_b64 = recent[max_diff_idx + 1][1]

        # 保存到文件
        from pathlib import Path
        d = Path("debug_dumps")
        d.mkdir(exist_ok=True)
        ts_str = f"{time.time():.0f}"
        fp = str(d / f"transient_{ts_str}.png")
        with open(fp, "wb") as f:
            f.write(b64m.b64decode(target_b64))
        print(f"  📸 瞬态帧已保存: {fp}")

        # 丢给视觉模型识别
        result = {"found": True, "screenshot_saved": fp}
        try:
            from vision_locator import get_locator
            vl = get_locator()
            if vl:
                prompt = """这张手机截图上是否有瞬态的提示信息？
包括但不限于：Toast消息、网络错误提示、加载失败提示、操作成功/失败反馈。

用JSON回答：{"found": true/false, "content": "弹窗文字内容", "type": "toast/dialog/loading/error/none"}"""
                resp = vl._call(target_b64, prompt, model="glm-4v-flash")
                parsed = vl._parse_json_response(resp) if isinstance(resp, str) else {}
                result.update(parsed)
        except Exception as e:
            result["vision_error"] = str(e)

        return result

    def dump_buffer(self, label="transient_dump"):
        """把整个缓冲区导出到文件夹（用于深度排查）"""
        import base64 as b64m
        from pathlib import Path
        d = Path("debug_dumps") / label
        d.mkdir(parents=True, exist_ok=True)

        for i, (ts, b64) in enumerate(self._buffer):
            fp = str(d / f"{i:03d}_{ts:.1f}.png")
            with open(fp, "wb") as f:
                f.write(b64m.b64decode(b64))

        print(f"📸 缓冲区已导出: {d}/ ({len(self._buffer)} 张)")
        return str(d)

    def __enter__(self):
        self.start()
        return self

    def __exit__(self, *args):
        self.stop()
