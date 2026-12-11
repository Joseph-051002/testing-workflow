"""
GLM-4.6V 视觉定位模块 — 截图 → 视觉模型分析 → 返回结构化结果

用途: 当 Appium 无法通过 XML/DOM 定位元素时（如 WebView 未开启调试、纯图标按钮），
      用视觉模型"看"屏幕截图来辅助定位。

使用:
    from vision_locator import VisionLocator
    vl = VisionLocator(api_key="<模型密钥>")

    # 场景1: 描述屏幕内容
    result = vl.describe_screen(driver)  # → {"has_dialog": True, "elements": [...], ...}

    # 场景2: 找特定元素坐标
    x, y = vl.find_element(driver, "汇率换算按钮")  # → (540, 1200)

    # 场景3: 检测弹窗
    dialog = vl.detect_dialog(driver)  # → {"found": True, "buttons": ["同意", "拒绝"], ...}
"""

import os
import base64
import json
import time
from pathlib import Path
import requests


# ════════════════════════════════════════════════════════════════
# 配置
# ════════════════════════════════════════════════════════════════

GLM4V_ENDPOINT = "https://open.bigmodel.cn/api/paas/v4/chat/completions"
GLM4V_MODEL_DEFAULT = "glm-4v-flash"   # 默认用免费版，省钱
GLM4V_MODEL_PAID = "glm-4v"            # 付费高精度版，仅在需要精确坐标时用
DEFAULT_TIMEOUT = 15                    # API 超时(秒)
MAX_RETRIES = 2                         # 网络错误重试


# ════════════════════════════════════════════════════════════════
# 核心类
# ════════════════════════════════════════════════════════════════

class VisionLocator:
    """GLM-4.6V 视觉定位器 — 让 AI '看' 屏幕截图并返回结构化信息"""

    def __init__(self, api_key: str, endpoint: str = GLM4V_ENDPOINT):
        self.api_key = api_key
        self.endpoint = endpoint

    # ── 底层 API 调用 ──────────────────────────

    def _call(self, image_b64: str, prompt: str, model: str = GLM4V_MODEL_DEFAULT,
              timeout: int = DEFAULT_TIMEOUT) -> dict | str:
        """
        发送截图 + 文字 prompt 到 GLM-4.6V，返回响应。
        网络/API 错误永远不抛异常 — 返回 {"error": "..."}
        """
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        # 图片 URL 格式（data:image/png;base64,...）
        image_url = f"data:image/png;base64,{image_b64}"

        messages = [
            {
                "role": "user",
                "content": [
                    {"type": "image_url", "image_url": {"url": image_url}},
                    {"type": "text", "text": prompt},
                ],
            }
        ]

        body = {
            "model": model,
            "messages": messages,
            "max_tokens": 1024,
            "temperature": 0.1,  # 低温度 → 更确定性的输出
        }

        for attempt in range(MAX_RETRIES + 1):
            try:
                resp = requests.post(
                    self.endpoint, headers=headers, json=body,
                    timeout=timeout
                )
                if resp.status_code == 200:
                    data = resp.json()
                    content = data["choices"][0]["message"]["content"]
                    return content
                else:
                    err = f"API {resp.status_code}: {resp.text[:300]}"
                    if attempt < MAX_RETRIES:
                        time.sleep(1)
                        continue
                    return {"error": err}
            except requests.exceptions.Timeout:
                if attempt < MAX_RETRIES:
                    time.sleep(1)
                    continue
                return {"error": f"API 超时 ({timeout}s)"}
            except requests.exceptions.ConnectionError as e:
                if attempt < MAX_RETRIES:
                    time.sleep(1)
                    continue
                return {"error": f"API 连接失败: {e}"}
            except Exception as e:
                return {"error": f"未知错误: {e}"}

        return {"error": "超过最大重试次数"}

    # ── 高层方法 ──────────────────────────

    def describe_screen(self, driver_or_b64, detail: str = "normal") -> dict:
        """
        描述屏幕内容 — 最通用的入口。

        Args:
            driver_or_b64: Appium driver 或 base64 截图字符串
            detail: "quick" / "normal" / "detailed"

        Returns:
            {
                "has_dialog": bool,        # 是否有弹窗遮挡
                "dialog_buttons": [...],    # 弹窗按钮文案列表
                "main_elements": [...],     # 主要可交互元素
                "bottom_tabs": [...],       # 底部导航栏
                "page_type": str,           # 页面类型描述
                "error": str | None         # API 错误信息
            }
        """
        b64 = self._get_screenshot(driver_or_b64)
        if b64 is None:
            return {"error": "无法获取截图"}

        detail_prompts = {
            "quick": "快速描述: 1.是否有弹窗/对话框? 2.底部有几个Tab? 3.页面主要内容是什么? 用中文回答，尽量简短。",
            "normal": """分析这张手机截图，用JSON格式回答（不要markdown代码块，直接给纯JSON）：
{
  "has_dialog": true或false,
  "dialog_buttons": ["按钮1文案", "按钮2文案"] 或 [],
  "dialog_description": "弹窗内容简述" 或 "",
  "bottom_tabs": ["Tab1文字或图标描述", ...],
  "main_elements": ["可见的主要按钮/输入框/列表项"],
  "page_type": "页面类型简述",
  "notes": "其他值得注意的信息"
}""",
            "detailed": "详细描述这个手机屏幕上的所有内容，包括每个按钮的位置、文字、大致区域。列出所有可交互的元素。",
        }

        prompt = detail_prompts.get(detail, detail_prompts["normal"])
        # 详细描述用付费版（精度更高），其他用免费版
        model = GLM4V_MODEL_PAID if detail == "detailed" else GLM4V_MODEL_DEFAULT
        response = self._call(b64, prompt, model=model)

        if isinstance(response, dict) and "error" in response:
            return response

        # 尝试解析 JSON
        if detail == "normal":
            return self._parse_json_response(response)
        else:
            return {"raw_response": response, "error": None}

    def detect_dialog(self, driver_or_b64) -> dict:
        """
        检测并描述弹窗/对话框。

        Returns:
            {
                "found": bool,
                "buttons": [{"text": "同意", "position": "左下"}, ...],
                "title": "隐私政策",
                "can_dismiss_by_back": bool,     # 返回键能否关闭
                "can_dismiss_by_outside": bool,   # 点外面能否关闭
                "raw": "模型原始回复",
                "error": str | None
            }
        """
        b64 = self._get_screenshot(driver_or_b64)
        if b64 is None:
            return {"found": False, "error": "无法获取截图"}

        prompt = """这张手机截图上是否有弹窗/对话框/权限请求覆盖在主界面上？

用JSON回答（纯JSON，不要markdown）：
{
  "found": true或false,
  "buttons": [{"text": "按钮文案", "position": "大致位置如'底部居中'"}],
  "title": "弹窗标题或内容简述",
  "can_dismiss_by_back": true或false,
  "can_dismiss_by_outside": true或false,
  "dismiss_hint": "如果要关闭这个弹窗，应该点哪个按钮？给最可能的按钮文案"
}"""

        response = self._call(b64, prompt, model=GLM4V_MODEL_DEFAULT)
        if isinstance(response, dict) and "error" in response:
            return {"found": False, "error": response["error"], "buttons": []}

        result = self._parse_json_response(response)
        result["raw"] = response if isinstance(response, str) else str(response)
        return result

    def find_element_position(self, driver_or_b64, description: str) -> dict:
        """
        用自然语言描述要找的元素，返回相对位置 → 代码计算实际像素坐标。

        注意: 不直接让模型返回像素坐标（模型内部分辨率与设备不一致），
              而是让模型描述相对位置（百分比），用代码根据实际屏幕尺寸计算。

        Args:
            description: 要定位的元素描述，如"弹窗上的同意按钮"

        Returns:
            {"found": bool, "x": int, "y": int, "confidence": "high/medium/low", "method": str, "error": str|None}
        """
        b64 = self._get_screenshot(driver_or_b64)
        if b64 is None:
            return {"found": False, "error": "无法获取截图"}

        prompt = f"""在这张手机截图中找到"{description}"的位置。

用JSON回答（绝对不要用像素坐标！用百分比位置）：
{{
  "found": true或false,
  "horizontal": "left"或"center"或"right",
  "vertical": "top"或"middle"或"bottom",
  "h_percent": 水平位置百分比(0=最左, 50=正中, 100=最右，如居中就是50),
  "v_percent": 垂直位置百分比(0=最顶, 50=正中, 100=最底，如底部就是90),
  "confidence": "high"或"medium"或"low",
  "visual_hint": "该元素周围有什么视觉特征"
}}

例如：屏幕底部居中的按钮 → horizontal:center, vertical:bottom, h_percent:50, v_percent:90

如果找不到，found设为false并解释原因。"""

        response = self._call(b64, prompt, model=GLM4V_MODEL_DEFAULT)
        if isinstance(response, dict) and "error" in response:
            return {"found": False, "error": response["error"]}

        result = self._parse_json_response(response)

        # 如果有百分比 → 用实际屏幕尺寸计算像素坐标
        if result.get("found") and "h_percent" in result and "v_percent" in result:
            # 从 driver 取实际屏幕尺寸
            screen_w, screen_h = self._get_screen_size(driver_or_b64)
            h_pct = float(result.get("h_percent", 50))
            v_pct = float(result.get("v_percent", 50))
            result["x"] = int(screen_w * h_pct / 100)
            result["y"] = int(screen_h * v_pct / 100)
            result["method"] = "relative_to_pixel"
            result["screen_resolution"] = f"{screen_w}x{screen_h}"

        return result

    def _get_screen_size(self, driver_or_b64) -> tuple[int, int]:
        """获取实际设备屏幕分辨率"""
        try:
            if not isinstance(driver_or_b64, str):
                size = driver_or_b64.get_window_size()
                return size.get("width", 1080), size.get("height", 1920)
        except Exception:
            pass
        # 降级：从截图 PNG header 解析尺寸
        try:
            b64 = self._get_screenshot(driver_or_b64)
            if b64:
                import struct
                data = base64.b64decode(b64)
                # PNG IHDR chunk: width at byte 16, height at byte 20 (4 bytes each, big-endian)
                if data[:8] == b'\x89PNG\r\n\x1a\n':
                    w = struct.unpack('>I', data[16:20])[0]
                    h = struct.unpack('>I', data[20:24])[0]
                    return w, h
        except Exception:
            pass
        return 1080, 1920  # 最终降级

    def read_text(self, driver_or_b64, region_hint: str = "") -> dict:
        """
        读取屏幕上的文字（适合读取 WebView 中 Appium 无法访问的文本）。

        Args:
            region_hint: 区域描述，如"顶部金额显示区域"、"底部导航栏"

        Returns:
            {"texts": ["读取到的文字1", ...], "error": str|None}
        """
        b64 = self._get_screenshot(driver_or_b64)
        if b64 is None:
            return {"texts": [], "error": "无法获取截图"}

        region_clause = f"只关注{region_hint}区域。" if region_hint else ""
        prompt = f"""读取这张手机截图上的文字内容。{region_clause}
请用JSON格式列出所有可见的文字：

{{
  "texts": [
    {{"content": "文字内容", "element_type": "按钮/标签/输入框/标题", "position_hint": "大致位置"}}
  ],
  "summary": "页面内容一句话概述"
}}"""

        response = self._call(b64, prompt, model=GLM4V_MODEL_DEFAULT)
        if isinstance(response, dict) and "error" in response:
            return {"texts": [], "error": response["error"]}

        return self._parse_json_response(response)

    def compare_screens(self, before_b64: str, after_b64: str, question: str = "") -> dict:
        """
        对比两张截图（操作前/后），判断是否发生了变化。
        用于验证操作是否生效。

        Returns:
            {"changed": bool, "what_changed": "描述", "error": str|None}
        """
        # GLM-4.6V 多图能力 — 两张图放一个请求里
        prompt = f"""下面是两张手机截图：第一张是操作前，第二张是操作后。
{question if question else '请判断操作后页面是否发生了变化。'}

用JSON回答：
{{
  "changed": true或false,
  "what_changed": "具体描述什么变了",
  "confidence": "high/medium/low"
}}"""

        # 多图请求
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        messages = [{
            "role": "user",
            "content": [
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{before_b64}"}},
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{after_b64}"}},
                {"type": "text", "text": prompt},
            ],
        }]
        body = {
            "model": GLM4V_MODEL_DEFAULT,
            "messages": messages,
            "max_tokens": 512,
            "temperature": 0.1,
        }

        try:
            resp = requests.post(
                self.endpoint, headers=headers, json=body, timeout=DEFAULT_TIMEOUT
            )
            if resp.status_code == 200:
                data = resp.json()
                content = data["choices"][0]["message"]["content"]
                return self._parse_json_response(content)
            return {"changed": False, "error": f"API {resp.status_code}"}
        except Exception as e:
            return {"changed": False, "error": str(e)}

    def tap_element_by_vision(self, driver, description: str) -> bool:
        """
        一站式操作：描述要找的元素 → 视觉定位坐标 → 点击 → 验证变化。

        Args:
            driver: Appium WebDriver
            description: 自然语言描述，如"弹窗上的同意按钮"

        Returns:
            True — 找到并点击成功
            False — 找不到或点击失败
        """
        # 1. 截图前
        before = driver.get_screenshot_as_base64()

        # 2. 视觉定位
        pos = self.find_element_position(before, description)
        if not pos.get("found"):
            print(f"  👁️ 视觉定位失败: {description} — {pos.get('error', pos.get('reason', '未找到'))}")
            return False

        x, y = pos.get("x"), pos.get("y")
        conf = pos.get("confidence", "unknown")
        if x is None or y is None:
            print(f"  👁️ 坐标缺失: {pos}")
            return False

        # 3. 点击
        print(f"  👁️ 视觉定位点击: '{description}' @ ({x}, {y}) 置信度={conf}")
        driver.tap([(x, y)])
        time.sleep(0.8)  # 等 UI 反应

        # 4. 截图后 → 对比验证
        after = driver.get_screenshot_as_base64()
        compare = self.compare_screens(before, after, question=f"点击'{description}'后页面变了吗？")
        if compare.get("changed"):
            print(f"  ✅ 视觉验证: {compare.get('what_changed', '页面已变化')}")
        else:
            print(f"  ⚠️ 视觉验证: 未检测到明显变化，点击可能未生效")

        return True

    # ── 工具方法 ──────────────────────────

    def _get_screenshot(self, driver_or_b64) -> str | None:
        """统一获取 base64 截图"""
        if isinstance(driver_or_b64, str):
            return driver_or_b64  # 已经是 base64
        try:
            return driver_or_b64.get_screenshot_as_base64()
        except Exception as e:
            print(f"  ❌ 截图失败: {e}")
            return None

    def _parse_json_response(self, response: str) -> dict:
        """从模型回复中提取 JSON，容错处理"""
        if not isinstance(response, str):
            return {"error": "response不是字符串", "raw": str(response)}

        text = response.strip()

        # 尝试直接解析
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            pass

        # 尝试从 markdown 代码块中提取
        import re
        match = re.search(r'```(?:json)?\s*([\s\S]*?)```', text)
        if match:
            try:
                return json.loads(match.group(1).strip())
            except json.JSONDecodeError:
                pass

        # 尝试从文本中找第一个 { 到最后一个 }
        start = text.find('{')
        end = text.rfind('}')
        if start >= 0 and end > start:
            try:
                return json.loads(text[start:end+1])
            except json.JSONDecodeError:
                pass

        # 无法解析 → 返回原始文本
        return {"error": "无法解析JSON", "raw_response": text}


# ════════════════════════════════════════════════════════════════
# 快捷函数（不需要创建 VisionLocator 实例）
# ════════════════════════════════════════════════════════════════

# 模块级默认实例（需要先 set_api_key）
_default_instance: VisionLocator | None = None


def set_api_key(key: str):
    """设置全局 API key"""
    global _default_instance
    _default_instance = VisionLocator(key)


def get_locator() -> VisionLocator | None:
    """获取默认实例"""
    return _default_instance


# 初始化
API_KEY = os.environ.get("VISION_API_KEY", "")
if API_KEY:
    set_api_key(API_KEY)
