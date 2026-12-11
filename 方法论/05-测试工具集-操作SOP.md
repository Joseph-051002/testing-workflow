# 📋 软件测试 SOP 标准操作手册
<!-- 被引用: 06(SOP-07), 12(SOP-08), 00(镜像加速) | 改我时同步检查这些文件的SOP引用 -->

> 每一步都能照着做。拿不准的时候翻到对应章节，按序号执行。
>
> ⚠️ **本文件定位**: 人工测试的**日常操作清单**（含入职、提 Bug、压测等），面向人操作。
> AI 执行测试以 `方法论/01-测试工作章程.md` 的 10 步 + 3 检查点为准；
> 其中 SOP-04（提 Bug）、SOP-06（App 必测项）、SOP-08（压测停止条件）仍是**通用实践，可直接引用**。

---

## 目录

- [SOP-01: 入职第一天 — 环境搭建](#sop-01-入职第一天--环境搭建)
- [SOP-02: 接到新任务 — 从需求到用例](#sop-02-接到新任务--从需求到用例)
- [SOP-03: 执行测试 — 日常测试动作](#sop-03-执行测试--日常测试动作)
- [SOP-04: 发现 Bug — 提交规范](#sop-04-发现-bug--提交规范)
- [SOP-05: 测试完成 — 出具报告](#sop-05-测试完成--出具报告)
- [SOP-06: App 专项测试](#sop-06-app-专项测试)
- [SOP-07: 接口专项测试](#sop-07-接口专项测试)
- [SOP-08: 压力测试](#sop-08-压力测试)
- [附录: 常用命令速查](#附录-常用命令速查)

---

## SOP-01: 入职第一天 — 环境搭建

**目标**：把电脑变成可干活的状态，预计 1 小时。

### 步骤

```
□ 1. 领取公司电脑，确认系统账号可登录

□ 2. 检查基础环境（打开终端逐条跑）：
   python --version          ← 期望 3.9+
   node --version            ← 期望 18+
   git --version             ← 有没有都行
   java -version             ← 如果要做 JMeter 必须 11+

□ 3. 在**工作区根目录**（本包所在目录）安装测试工具：
   pip install -r 工具/可运行示例/requirements.txt
   pip install -r 工具/可运行示例/requirements-optional.txt   ← 可选能力
   
   （如果公司有网络代理，加参数：
    pip install -r 工具/可运行示例/requirements.txt --proxy=http://代理地址:端口）

□ 4. 安装 Node 测试工具：
   cd 工具/可运行示例/web && npm install
   npx playwright install chromium

□ 5. 安装 AI 编程助手：
   npm install -g @anthropic-ai/claude-code
   
   验证: 终端输入对应命令，看是否进入对话

□ 6. 跑一遍 demo 确认环境 OK：
   python 工具/可运行示例/demo_server.py     ← 终端 A：启动演示服务
   python -m pytest 工具/可运行示例/tests/api -v    ← 终端 B
   预期: 全部 PASSED

□ 7. 安装必要桌面软件：
   - Postman (https://www.postman.com/downloads/)
   - JMeter（从官网下载）
   - VS Code 或你顺手的编辑器

□ 8. 问领导/导师要以下信息：
   - 被测系统地址（测试环境 URL）
   - 测试管理工具地址（禅道/Jira/TAPD）
   - 公司代码仓库地址（GitLab/GitHub）
   - 团队 Wiki/文档地址
```

**完成标准**：`pytest` 能跑通 demo，Postman 能发请求，浏览器能打开公司测试环境。

---

## SOP-02: 接到新任务 — 从需求到用例

**目标**：拿到需求后不慌，有章法地拆解成测试用例。

### 步骤

```
□ 1. 阅读需求文档/PRD，标出你不太明白的地方

□ 2. 问清楚以下信息（找不到就主动问产品/开发）：
   - 这个功能给谁用？
   - 正常流程是什么样的？
   - 有哪些异常情况需要考虑？
   - 有没有改动老功能（回归范围）？
   - 有没有涉及接口改动？

□ 3. 画一个简单的测试思路图（纸上或脑图都行）：
   正常流程: 1 → 2 → 3 → 成功
   异常分支: 输入为空 → 提示错误
            网络断开 → 提示重试
            重复提交 → 去重处理

□ 4. 写测试用例（至少覆盖 4 类）：
   ┌─────────────────────────────────────────┐
   │ ① 功能用例: 正常输入 → 期望正确输出      │
   │ ② 边界用例: 空值/超长值/特殊字符/0/负数  │
   │ ③ 异常用例: 网络断开/超时/服务器500      │
   │ ④ 联动用例: 改了 A，B 有没有受影响       │
   └─────────────────────────────────────────┘

□ 5. 用例写好后，用一句话描述每条用例测什么：
   "输入正确账号密码，点击登录，期望跳转到首页"
   → 命名: test_login_success_redirects_to_home

□ 6. 把用例发给导师/组长看一眼，确认方向对
```

**完成标准**：你手里有一份用例列表，每一条都知道怎么执行。

---

## SOP-03: 执行测试 — 日常测试动作

**目标**：拿到测试环境后高效执行，不遗漏不重复。

### 步骤

```
□ 1. 执行前确认：
   - 测试环境是否部署了最新版本？（问开发）
   - 数据库是否已刷新？（问开发）
   - 有没有开关/配置需要打开？（看需求）

□ 2. 先跑一遍冒烟测试（核心流程是否通）：
   如果核心流程都不通 → 直接打回，不要继续测细节
   
   pytest -m smoke -v

□ 3. 按优先级执行用例：
   高优（核心功能）→ 中优（辅助功能）→ 低优（UI/文案）

□ 4. 执行时做记录：
   每跑完一条，标记 P/F（Pass/Fail）
   Fail 的立即截图 + 记下复现步骤

□ 5. 发现一个 Bug 后：
   不要马上去深挖原因 → 先记录 → 继续按计划执行
   （先完成测试覆盖，再回头排查）

□ 6. 每天收工前：
   - 更新当天的测试进度（在团队工具上）
   - 把 Block（阻塞）的问题发给相关人
   - 简单总结：测了多少/发现几个 Bug/有没有阻塞
```

**完成标准**：用例都执行完，每条有明确结果，Bug 已提交。

---

## SOP-04: 发现 Bug — 提交规范

**目标**：提交的 Bug 开发一看就能复现，不来回拉扯。

### Bug 单模板

```
标题: 【模块名】在什么操作下，发生了什么异常现象

环境:
  设备型号: (手机型号 或 Web浏览 器版本)
  系统版本: (Android 14 / iOS 17 / Windows 11)
  测试环境: (测试服地址)
  App版本: (1.2.3)

前置条件:
  1. 已登录账号 xxx
  2. 购物车有商品

复现步骤:
  1. 进入【xx页面】
  2. 点击【xx按钮】
  3. 输入【xx内容】
  4. 观察结果

实际结果:
  (截图 + 描述) 点击后页面白屏，无任何提示

预期结果:
  点击后弹出确认对话框，提示"操作成功"

复现概率:
  5次中4次复现 / 必现

严重程度:
  □ 致命-系统崩溃    □ 严重-核心功能不可用
  □ 一般-功能异常    □ 轻微-UI/文案

附件:
  - 截图/录屏
  - 抓包日志 (Charles/Fiddler)
  - 崩溃日志 (logcat)
```

### 提 Bug 注意事项

```
□ 截图要带时间戳或标记关键区域（红框圈出异常）
□ 一个 Bug 只描述一个问题，不要多个混在一起
□ 复现步骤按序号写，开发照着点就能复现
□ 如果是偶发 Bug，标注复现概率
□ App 端 Bug 附上设备型号和系统版本（不同手机表现可能不同）
```

**完成标准**：开发按照 Bug 单操作一遍就能看到问题。

---

## SOP-05: 测试完成 — 出具报告

**目标**：测试结束给出一份清晰结论，领导和开发都能看懂。

### 报告模板

```markdown
# 测试报告 — 【功能名称】V1.2.3

## 基本信息
- 测试时间: 2026-06-21 ~ 2026-06-25
- 测试人员: 你的名字
- 测试环境: http://test.example.com
- 代码版本: commit abc1234

## 测试范围
- 本次测试的功能点:
  - [x] 用户登录
  - [x] 订单列表
  - [ ] 支付流程 (因环境问题未测试)

## 测试结果摘要
| 指标 | 数据 |
|------|------|
| 用例总数 | 45 |
| 已执行 | 42 |
| 通过 | 38 |
| 失败 (Bug) | 4 |
| 阻塞 (未执行) | 3 |

## Bug 列表
| 编号 | 标题 | 严重程度 | 状态 |
|------|------|---------|------|
| BUG-001 | 登录页密码明文显示 | 严重 | 待修复 |
| BUG-002 | 订单列表为空时白屏 | 一般 | 待修复 |
| BUG-003 | 头像上传失败 | 一般 | 修复中 |
| BUG-004 | 修改昵称后未刷新 | 轻微 | 待确认 |

## 风险 & 遗留问题
- 支付流程因第三方沙箱未开通，本次未测试
- 弱网环境测试未覆盖（无工具支持）

## 结论
□ 建议上线（无严重以上 Bug）
□ 修复后上线（有 Bug，不影响核心）
□ 不建议上线（有阻塞性问题）
```

### 生成自动化测试报告

```bash
# pytest-html 一键出报告
pytest --html=report.html --self-contained-html

# allure 出更专业的报告
pytest --alluredir=allure-results
allure serve allure-results
```

**完成标准**：报告发给组长/开发，每个人都能看懂测试结论。

---

## SOP-06: App 专项测试

**目标**：App 特有的测试项（除了功能，这些要特别注意）。

### App 必测清单

```
□ 安装/卸载测试:
   - 首次安装是否正常
   - 覆盖安装（旧版升新版）是否正常
   - 卸载后残留文件检查
   - 卸载后重新安装，数据是否正确

□ 权限测试:
   - 拒绝相机权限后，相关功能是否给出合理提示
   - 权限弹窗的文案是否清晰
   - 去系统设置关了权限后，App 是否崩溃

□ 中断测试:
   - 测试过程中来电话
   - 测试过程中切换 App（切后台再回来）
   - 测试过程中锁屏再解锁
   - 测试过程中收到通知栏消息
   - 测试过程中网络从 WiFi 切 4G

□ 网络测试:
   - 飞行模式下 App 是否崩溃
   - 弱网（2G/3G 模拟）是否超时崩溃
   - 网络恢复后是否能自动重连

□ 兼容测试:
   - 至少 3 个不同品牌/型号
   - 至少 2 个系统版本
   - 屏幕旋转（竖屏 ↔ 横屏）
   - 全面屏手势/刘海屏适配
```

**操作方法**：
- 中断测试：拿真机手动操作
- 弱网测试：设置 → 开发者选项 → 网络限制
- 或者用 Charles/Fiddler 的限速功能

---

## SOP-07: 接口专项测试

**目标**：用代码测接口，执行快、可重复。

### 步骤

```bash
□ 1. 确认接口文档:
   拿到 Swagger / YApi / Apifox 地址
   或直接问开发要接口文档

□ 2. 从 demo 复制一个模板文件:
   cp "工具/可运行示例/tests/api/test_demo_api.py" "<项目目录>/test_我的接口.py"

□ 3. 将 API_BASE_URL 设置成当前项目已授权的测试地址

□ 4. 写测试用例（参照 demo 格式）:
   - 每个接口至少测: 正常请求 + 参数缺失 + Token过期 + 超长参数
   - 用 @pytest.mark.parametrize 批量测多种情况

□ 5. 执行:
   pytest -v -m api
   或者指定文件:
   python -m pytest "<项目目录>/test_我的接口.py" -v

□ 6. 生成报告:
   pytest --html=api_report.html
```

### 接口测试检查点速查

```
对每个接口，至少确认这几点：
□ 正常参数 → 返回 200，数据结构正确
□ 缺少必填参数 → 返回 400，提示明确
□ 参数类型错误 → 返回 400（不是 500）
□ 不带 Token → 返回 401
□ Token 过期 → 返回 401，前端提示重新登录
□ 请求超长字符串 → 返回 400（不是 500）
□ 并发请求 → 数据不串用户
□ SQL 注入字符 → 不被注入（' OR '1'='1 这类）
```

---

## SOP-08: 压力测试

**目标**：知道系统能扛多少人，瓶颈在哪。

### 步骤

```
□ 1. 确认压测目标:
   - QPS 目标: (问开发，比如 1000/s)
   - 响应时间上限: (比如 P99 < 200ms)
   - 压测环境: (绝对不要在线上环境压！)

□ 2. 准备测试数据:
   - 压测用的账号（提前批量注册好）
   - 压测用的 token（提前批量登录获取）

□ 3. 选择工具:
   简单场景 → JMeter GUI 拖拽
   复杂场景 → Locust 写 Python

□ 4. 设置阶梯加压（不要一步到最大）:
   10用户 → 50用户 → 100用户 → 200用户 → ...
   每个阶梯稳定跑 2 分钟再看数据

□ 5. 观察指标:
   - 响应时间（P50/P90/P99）
   - 吞吐量（QPS/TPS）
   - 错误率
   - CPU/内存使用率（找开发要监控面板）

□ 6. 停止条件（满足任一就停止加压）:
   - 错误率 > 1%
   - 响应时间超过预期的 2 倍
   - 服务器 CPU > 90%

□ 7. 输出报告:
   - 最大承载并发数
   - 瓶颈在哪个接口
   - 建议优化方向
```

先按 [性能测试入局指示](12-性能测试-入局指示.md) 启动本地演示服务。

### JMeter 速操

```bash
# GUI: 打开 basic_load_test.jmx，默认验证本地演示服务
jmeter.bat

# CLI: 无界面压测（节省本机资源）
jmeter -n -t "工具/可运行示例/performance/basic_load_test.jmx" -l result.jtl -e -o report/
# -n 无界面  -t 测试计划  -l 结果文件  -e -o 生成HTML报告
```

### Locust 速操

```bash
locust -f "工具/可运行示例/performance/locustfile.py" --host=http://127.0.0.1:8765

# 浏览器打开 http://localhost:8089
# 输入并发数 → Start → 实时看曲线
```

---

## 附录: 常用命令速查

### pytest 常用

```bash
pytest -v                              # 详细输出
pytest -m smoke                        # 只跑冒烟测试
pytest -m "api and not slow"           # 跑 API 但不跑慢的
pytest --lf                            # 只跑上次失败的 (last-failed)
pytest --ff                            # 先跑上次失败的 (failed-first)
pytest -x                              # 遇到第一个失败就停
pytest -n auto                         # 并行跑（快很多）
pytest --html=report.html              # 生成 HTML 报告
pytest --alluredir=allure-results      # 生成 Allure 数据
pytest -k "login"                      # 只跑名字含 login 的用例
pytest --timeout=30                    # 每个用例超时 30 秒
```

### pip 常用

```bash
pip install -r 工具/可运行示例/requirements.txt   # 批量安装
pip list                               # 查看已安装的包
pip freeze > requirements.txt          # 导出当前环境（输出到当前目录）
pip install --upgrade 包名             # 升级某个包
```

### 🔧 国内镜像加速（下载慢/超时必用）

> Playwright、npm 包默认从国外源下载，国内经常超时卡死。**一律走镜像**。

**pip 走清华源**（临时，单条命令加 `-i`）：
```bash
pip install -i https://pypi.tuna.tsinghua.edu.cn/simple playwright
pip install -i https://pypi.tuna.tsinghua.edu.cn/simple -r 工具/可运行示例/requirements.txt
```
永久生效（写进 pip 配置，以后不用每次加 `-i`）：
```bash
pip config set global.index-url https://pypi.tuna.tsinghua.edu.cn/simple
```

**Playwright 浏览器走 npmmirror 镜像**（关键：浏览器二进制几百 MB，默认源基本下不动）：
```bash
# 方式一：单次设置环境变量
set PLAYWRIGHT_DOWNLOAD_HOST=https://cdn.npmmirror.com/binaries/playwright
python -m playwright install chromium

# 方式二：永久写进用户环境变量（推荐）
setx PLAYWRIGHT_DOWNLOAD_HOST "https://cdn.npmmirror.com/binaries/playwright"
# 重开终端后：
python -m playwright install chromium
```

**npm 走淘宝镜像**：
```bash
npm config set registry https://registry.npmmirror.com
npm install
npx playwright install chromium   # 配合上面的 PLAYWRIGHT_DOWNLOAD_HOST
```

> ⚠️ Playwright Python 包和浏览器二进制是两回事：`pip install playwright` 只装 Python 库，`python -m playwright install chromium` 才下浏览器。两个都要走镜像。

### Appium 常用

```bash
appium                                 # 启动 Appium Server
adb devices                            # 查看已连设备
adb logcat                             # 看设备日志（调试用）
adb install app.apk                    # 安装 App 到设备
adb uninstall com.example.app          # 卸载 App
adb shell input text "测试文字"         # 向设备输入文字
```

### Git 常用（入职后大概率用到）

```bash
git clone <仓库地址>                    # 克隆代码
git pull                               # 拉取最新代码
git status                             # 查看改动
git log --oneline -10                  # 看最近 10 条提交
```

### Postman / Newman

```bash
# Newman: 命令行跑 Postman 集合（不装 Postman 也能测）
newman run demo.postman_collection.json

# 导出环境变量文件后：
newman run collection.json -e environment.json

# 生成报告：
newman run collection.json --reporters cli,html
```

---

## 第一天速查卡片

打印或截图存手机，入职第一天照着来：

```
□ 装环境 → pip install -r 工具/可运行示例/requirements.txt
□ 装 Node → cd 工具/可运行示例/web && npm install
□ 跑 demo → python 工具/可运行示例/demo_server.py + python -m pytest 工具/可运行示例/tests/api -v
□ 复算统计 → python workflow.py summary <项目目录>
□ 问信息 → 测试环境URL / 仓库地址 / 测试管理工具
□ 看文档 → 团队 Wiki / 接口文档 / 需求列表
```

---

> 💡 这本 SOP 的用法：不确定下一步该干嘛时，翻到对应章节，从 □ 1 开始照着做。
