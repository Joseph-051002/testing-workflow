# APK 功能抓取方法
<!-- 被引用: 01 §4.2, 04 §4, 05 SOP-06, 06, 15, 16, 22 | 改我时同步检查这些文件的拆包引用 -->

> **版本**: 1.0 | **最后更新**: 2026-06-25 | **下次 review**: 新增框架类型或工具变更时

---

## 一、适用场景

当你手上有一个 Android APK，但：
- 没有需求文档
- 没有产品说明
- APK 是 uni-app / wap2app / 原生 等不同框架
- 需要知道它**实际有什么功能**（不是猜，不是看代码推断）

用这套方法可以直接从真机上抓到真实的功能和界面内容。

---

## 二、工具清单

| 工具 | 用途 |
|------|------|
| `adb` | 与 Android 设备通信 |
| `uiautomator dump` | 抓取当前屏幕的 UI 层级树（包含所有可见文字） |
| `adb shell pm list packages` | 查找已安装的包 |
| `adb shell dumpsys package` | 获取包详细信息（版本、安装时间等） |
| `adb shell pm path` | 获取 APK 文件路径 |
| `adb pull` | 拉取 APK 到本地 |
| Python + `zipfile` | 解析 APK 内的配置文件 |

---

## 三、操作流程

### 第 1 步：确认设备连接

```bash
adb devices
# 输出应显示 device（不是 unauthorized）
```

如果显示 `unauthorized`，手机上点「允许 USB 调试」。

> **坑**: Git Bash 下 adb 会把 `/sdcard/xxx` 转成 `<Git Bash转换路径>/sdcard/xxx`，用 `MSYS_NO_PATHCONV=1` 前缀解决。

### 第 2 步：确认 App 包名

**方式 A — 用户正在使用该 App**：
```bash
adb shell dumpsys activity activities | grep "mResumedActivity"
# 输出: mResumedActivity: ActivityRecord{... com.xxx.xxx/...Activity}
```

**方式 B — 搜索已安装的包**：
```bash
adb shell pm list packages | grep "关键词"
```

### 第 3 步：抓取当前界面内容（核心步骤）

```bash
# 等 App 完全加载后执行（uni-app 的 WebView 内容需要 2-5 秒渲染）
sleep 3
MSYS_NO_PATHCONV=1 adb shell uiautomator dump /sdcard/ui.xml
MSYS_NO_PATHCONV=1 adb pull /sdcard/ui.xml "本地路径/ui.xml"
```

> **坑**: 部分手机（小米 MIUI）会报 `theme_compatibility.xml: open failed` 错误，不影响结果，忽略即可。

### 第 4 步：提取可见文字

```bash
python -c "
import re
with open('本地路径/ui.xml', 'rb') as f:
    data = f.read().decode('utf-8', errors='replace')
texts = re.findall(r'text=\"([^\"]+)\"', data)
for t in texts:
    if t.strip():
        print(f'  [{t}]')
"
```

从输出中可以读到：
- 页面标题（如"<产品名>"、"<产品名>"）
- 所有按钮文字（如"换算"、"图表"、"我的"、"添加货币"）
- 数据内容（如"1 CNY = 0.15 USD"、"清朝最后一个皇帝是谁？"）
- 菜单项（如"小数点位数"、"意见反馈"、"隐私政策"）
- 底部导航 tab 名称
- 页面路由（如 `pages/index/index[1]`）

> **关键**: uni-app 的 WebView 内容在 uiautomator dump 中是可以读到的（但需要等页面加载完）。原生 Android 的内容一定能读到。

### 第 5 步：拉取 APK 做静态分析

```bash
# 获取 APK 路径
adb shell pm path com.xxx.xxx
# 输出: package:/data/app/...../base.apk

# 拉取到本地
MSYS_NO_PATHCONV=1 adb pull /data/app/...../base.apk "本地路径/App名_版本.apk"
```

### 第 6 步：解析 APK 配置

```bash
python -c "
import zipfile, json
z = zipfile.ZipFile('APK路径')

# uni-app 应用：查看 manifest.json 获取框架版本
for n in z.namelist():
    if 'manifest.json' in n:
        data = json.loads(z.read(n).decode('utf-8'))
        print(json.dumps(data, ensure_ascii=False, indent=2)[:3000])

# 查找 wap2app 配置（判断是否网页套壳）
for n in z.namelist():
    if 'wap2app' in n:
        print(f'wap2app文件: {n}')

# 查找后端域名
import re
for n in z.namelist():
    if n.endswith('.dex'):
        data = z.read(n)
        urls = set(re.findall(rb'https?://[a-zA-Z0-9._-]+\.[a-zA-Z]{2,}', data))
        for u in urls:
            print(f'域名: {u.decode()}')

# 查看集成的SDK（通过 META-INF 目录）
for n in z.namelist():
    if 'META-INF/' in n and n.endswith('.version'):
        print(f'SDK: {n}')
"
```

---

## 四、不同框架的处理差异

| 框架类型 | 如何识别 | UI 抓取效果 | 补充手段 |
|---------|---------|-----------|---------|
| **原生 Android** | `dumpsys package` 无 `io.dcloud` 相关类；APK 内有大量 `res/layout/*.xml` | ✅ 完美，所有文字可见 | 查看 `res/values/strings.xml` |
| **uni-app** | 入口 Activity 为 `io.dcloud.PandoraEntryActivity`；`assets/data/dcloud_control.xml` 存在 | ⚠️ WebView 内容需要等 2-5 秒加载 | 查看 `assets/apps/__UNI__*/www/manifest.json` |
| **uni-app wap2app** | 同上 + `assets/data/wap2app/` 目录存在 | ⚠️ 同上，且功能完全由服务端控制 | 查看 `dcloud_control.xml` 的 `authority` 字段；后端域名从 dex 中提取 |

---

## 五、已验证项目

> 完整列表见 `模板/项目状态.md` §已验证 App。以下为最近验证记录：

| App | 包名 | 框架 | 验证日期 | 阶段 |
|-----|------|------|---------|------|
| <产品名> | `<包名>` | uni-app (Vue3) | 2026-07-03 | 阶段一✅ 阶段二⏳ |
| <产品名> | `<包名>` | uni-app (Vue3) | 2026-07-16 | 阶段一✅ 阶段二✅ |
| <产品名> | `<包名>` | uni-app (Vue3) | 2026-07-23 | 阶段一✅ 阶段二⏳ |
| <产品名> | `<包名>` | uni-app (Vue3) | 2026-08-06 | 阶段一✅ 阶段二⏳ |
| <产品名> | `<包名>` | uni-app (Vue3) | 2026-08-21 | 阶段一✅ 阶段二⏳ |

---

## 六、输出物

拆包分两阶段，不要混淆：

### 阶段一：纯静态分析（不需要真机）

从 APK 内 `app-service.js` / `manifest.json` / `strings.xml` 提取：

1. **候选功能清单** — 每条标注 `[源码提取，待真机确认]`
2. **页面路由结构** — Tab 结构、页面跳转关系
3. **框架识别** — 原生/uni-app/wap2app
4. **后端域名** — 从 dex/apk 中提取
5. **APK 安装包** — 存档备用

> **注意**：uni-app 的 `app-service.js` 包含全部前端代码，但部分功能可能由服务端开关控制未激活。阶段一不区分，统一标 `待真机确认`。

### 阶段二：真机验证（用户准备好真机后）

逐页 `uiautomator dump` → 与候选清单交叉比对 → 更新标注：
- `[已确认]` — 真机可见
- `[未渲染]` — 源码存在但真机不可见
- `[需条件触发]` — 需登录/特定操作后才显示

> **节奏由用户控制**：阶段一做完就交付，不要催真机。

---

## 七、拆包结果进入测试流程

拆包分析完成后，按以下路径进入正式测试：

1. **功能列表** → 填入 `模板/01-功能树.md`，作为测试范围骨架（后续用例按此展开到 `02-测试用例.csv`）
2. **后端域名** → 写入 API 测试的 `conftest.py` 或测试脚本，用于接口测试
3. **框架识别** → 决定自动化方案：
   - uni-app → 先读 `11-UniApp自动化方案.md` 选方案
   - 原生 Android → 直接用 `09-App测试-入局指示.md` 的 Appium 方案
   - wap2app → WebView 内容由服务端控制，优先 Web 端测试

---

## 八、常见坑

1. **Git Bash 路径转换**：`/sdcard/xxx` 会被自动转成 `<Git Bash转换路径>/sdcard/xxx` → 用 `MSYS_NO_PATHCONV=1` 前缀
2. **uni-app 内容未加载**：刚启动就 dump 可能只有空 WebView → `sleep 3` 后再 dump
3. **ADB 授权丢失**：换设备或重插 USB 后可能变 `unauthorized` → `adb kill-server && adb start-server`
4. **部分手机 uiautomator 报错**：小米 MIUI 的 theme_compatibility.xml 报错可忽略，不影响 dump 结果
5. **不截图**：uiautomator dump 直接拿 UI 层级文本，比 OCR 识别截图准确得多，且能拿到不可见元素
