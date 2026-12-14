<div align="center">

![Testing Workflow Hero Banner](assets/banner.jpg)

# Testing Workflow

**面向 AI 编程助手的软件测试工作流与工具集**

四阶段受控流转 · 人工检查点 · 外置状态导航 · 代码级证据校验 · 双格式交付报告

<p>
  <a href="https://github.com/Joseph-051002/testing-workflow/actions/workflows/ci.yml"><img src="https://github.com/Joseph-051002/testing-workflow/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-blue.svg" alt="License: MIT"></a>
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB.svg" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/Stages-4_%2B_3_Checkpoints-0EA5E9.svg" alt="4 Stages + 3 Checkpoints">
  <img src="https://img.shields.io/badge/Agent_Skills-10-10B981.svg" alt="10 Agent Skills">
</p>

[工作流架构](#01--工作流架构与四阶段交付) · [运行示例](#02--运行效果与报告示例) · [四端能力](#03--四端测试能力与工具链) · [工程规范](#04--工程规范与-cli-契约) · [快速开始](#05--快速开始) · [内置技能](#06--内置-agent-skills) · [English](README_EN.md)

</div>

<br/>

| `4` 个受控阶段 | `3` 处人工检查点 | `10` 项 Agent Skills | `2` 种交付报告格式 |
| :---: | :---: | :---: | :---: |
| `Plan → Execute → Report → Close` | `CP-Start` · `CP-Execute` · `CP-Close` | 覆盖 API / Web / Mobile / 调试 / 报告 | `.docx` 归档文档 + 单文件 `.html` |

<br/>

<table>
  <tr>
    <td width="50%">
      <strong>📋 四阶段受控流转</strong><br/>
      以 <code>Plan → Execute → Report → Close</code> 串联测试全周期，在关键节点停下与人对齐范围、定级与发布结论。
    </td>
    <td width="50%">
      <strong>🧭 外置状态管理（<code>workflow.py next</code>）</strong><br/>
      结合项目目录中的 <code>state.json</code> 与磁盘实际产物推断进度，输出当前阶段、待补齐项与下一条可执行命令。
    </td>
  </tr>
  <tr>
    <td width="50%">
      <strong>🛡️ 代码级证据校验（<code>--check-files</code>）</strong><br/>
      执行统计统一从 <code>02-测试用例.csv</code> 复算，逐条核验本地证据文件存在性；存在缺口时报告生成器以退出码 <code>3</code> 拦截。
    </td>
    <td width="50%">
      <strong>📊 双格式报告与多端工具链</strong><br/>
      同步产出 Word 文档与零依赖交互式 HTML 报告，并配套 API、Playwright、Appium、Midscene 视觉巡检与 Locust 压测工具。
    </td>
  </tr>
</table>

> **入口导航**：AI 编程助手请先读取 [`AGENTS.md`](AGENTS.md) 或安装为 Agent Skills；人工查阅测试规范请见 [`方法论/01-测试工作章程.md`](方法论/01-测试工作章程.md) 与 [`方法论/01B-测试执行细则参考.md`](方法论/01B-测试执行细则参考.md)。

---

### 01 / 工作流架构与四阶段交付

```mermaid
flowchart LR
    S1["Stage 1: Plan\n(需求 · 环境 · 计划 · 用例)"] --> CP1{"CP-Start\n范围与用例确认"}
    CP1 -->|checkpoint --pass start| S2["Stage 2: Execute\n(执行 · 记录 · 缺陷追踪)"]
    S2 --> CP2{"CP-Execute\n证据校验与缺陷定级"}
    CP2 -->|checkpoint --pass execute| S3["Stage 3: Report\n(生成 .docx / .html 报告)"]
    S3 --> CP3{"CP-Close\n报告审核与发布评估"}
    CP3 -->|checkpoint --pass close| S4["Stage 4: Close\n(回归验证 · 归档闭环)"]
    NEXT["workflow.py next\n(磁盘状态推导)"] -.-> S1 & S2 & S3 & S4
```

每个阶段均有明确的输入要求、交付文件与放行门槛：

| 阶段 | 核心活动 | 阶段产出文件 | 推进门槛 / 检查点 |
|---|---|---|---|
| **Stage 1 · Plan** | 需求文档解析、服务连通性与设备检查、测试范围与风险评估、功能树与用例设计 | `00-测试章程.md`、`01-功能树.md`、`02-测试用例.csv`、`report_config.json`、`state.json` | **`CP-Start`**：`report_config.json` 基础字段非占位且用例表非空，经人确认后执行 `checkpoint --pass start` |
| **Stage 2 · Execute** | 按「正常 → 异常 → 边界 → 兼容 → 安全」顺序执行，留存截图与日志，按 L1–L5 分级记录缺陷 | 完整更新的 `02-测试用例.csv`、`04-缺陷记录.md`、`evidence/` 附件 | **`CP-Execute`**：无「未执行」用例、`--check-files` 缺口为 0，发现 L1/L2 即时上报；确认后执行 `checkpoint --pass execute` |
| **Stage 3 · Report** | 复算执行通过率与五态分布，校验证据闸，生成标准文档与交互式审阅页 | `<产品名>-测试报告.docx` / `.html` | **`CP-Close`**：确认报告内容与发布建议，执行 `checkpoint --pass close` |
| **Stage 4 · Close** | 对已修复缺陷执行回归验证、更新缺陷状态、必要时重出报告并归档记录 | 最终报告、配置文件、工作日志与操作手册（按需） | 确认归档后执行 `checkpoint --pass closed` 完成闭环 |

---

### 02 / 运行效果与报告示例

#### 🧭 外置状态导航与证据闸拦截

执行 `workflow.py next` 可基于 `state.json` 与磁盘文件实时给出阶段指引；若在缺少证据文件时尝试导出报告，`workflow.py report --check-files` 将以退出码 `3` 拒绝生成：

<div align="center">
  <img src="assets/cli-preview.png" alt="workflow.py 状态导航与证据闸输出示例" width="880"/>
</div>

#### 📊 单文件交互式 HTML 测试报告

仓库内置 [`examples/demo-run/`](examples/demo-run/) 演示项目，其中 [`examples/demo-run/demo-report.html`](examples/demo-run/demo-report.html) 为零外部依赖的单文件报告，包含六项 KPI 汇总卡片、五态分布条、缺陷清单以及支持按状态与关键词实时筛选的测试用例明细表：

<div align="center">
  <img src="assets/report-preview.png" alt="交互式单文件 HTML 测试报告实拍预览" width="880"/>
</div>

---

### 03 / 四端测试能力与工具链

| 测试维度 | 核心技术栈 | 内置工具与规范要点 |
|---|---|---|
| 🔌 **API 接口与契约** | `pytest` · `requests` · `jsonschema` | 内置零依赖演示服务 [`demo_server.py`](工具/可运行示例/demo_server.py)、接口冒烟用例 [`test_demo_api.py`](工具/可运行示例/tests/api/test_demo_api.py)、Postman 集合模板及慢网络/异常模拟 Mock 参考（[`工具/_reference/05-mock-server/`](工具/_reference/05-mock-server/)）。 |
| 🌐 **Web 浏览器端** | `Playwright` · `Selenium` | 规定定位器优先级（`getByRole` > `getByLabel` > `getByTestId` > `getByText` > `CSS`），禁用脆弱 class 链；[`playwright.config.js`](工具/可运行示例/web/playwright.config.js) 默认配置失败截图、录像与 trace 留证。 |
| 📱 **移动端与跨端界面** | `Appium` · `Midscene Android` · `ADB` | 原生层提供 [`env_check.py`](工具/_reference/03-mobile-testing/appium/env_check.py)、[`adb_probe.py`](工具/可运行示例/mobile/adb_probe.py) 与 [`23-Appium脚本编写规范.md`](方法论/23-Appium脚本编写规范.md)；针对 WebView / uni-app 控件树难定位场景，内置 [`工具/midscene/`](工具/midscene/) 视觉驱动四件套（单页巡检 `inspect.js`、自动遍历 `crawl.js`、YAML 用例执行 `run-case.js`、页面提取与覆盖率对比 `extract-pages.js` / `diff-unpack.js`）；静态分析提供 [`apk_inspect.py`](工具/可运行示例/utils/apk_inspect.py) 与 [`14-APK拆包分析方法.md`](方法论/14-APK拆包分析方法.md)。 |
| ⚡ **性能与通用工具** | `Locust` · `JMeter` · `python-docx` | 提供 [`locustfile.py`](工具/可运行示例/performance/locustfile.py) 与 JMeter 模板；[`工具/可运行示例/utils/`](工具/可运行示例/utils/) 内置文档解析（`read_artifact.py`）、日志摘要（`log_summary.py`）、截图 OCR（`ocr_image.py`）、边界图片生成（`image_factory.py`）与 Markdown 断链检查（`check_links.py`）。 |

---

### 04 / 工程规范与 CLI 契约

#### 🚨 自动化测试四条红线

| 编号 | 规则 | 约束说明 |
|:--:|---|---|
| **01** | **禁止吞异常** | 动作方法失败必须抛出异常或调用 `pytest.fail()`，禁止 `try...except` 仅打印日志后继续执行。 |
| **02** | **区分指令发出与操作生效** | 调用 `click()` 等操作后须校验页面跳转、文本更新或状态变更，不能仅凭指令返回判断成功。 |
| **03** | **截图不替代断言** | 截图与日志仅作为辅助证据，结果判定必须由代码中的 `assert` 完成。 |
| **04** | **框架异常须触发失败** | Appium session 失效、WebView 上下文切换失败等底层异常必须直接导致用例失败。 |

#### 📄 唯一事实源与五态口径

全部统计逻辑收敛于 [`工具/可运行示例/utils/evidence.py`](工具/可运行示例/utils/evidence.py)，用例记录以 `<项目目录>/02-测试用例.csv` 为唯一事实源：

```csv
ID,模块,功能点,优先级,前置条件,步骤,预期结果,测试数据,自动化方式,状态,实际结果,证据路径,缺陷ID
TC-001,服务基础接口,健康检查,P0,demo_server 已启动,请求 GET /health,"返回 200 且响应体为 {""status"": ""ok""}",GET /health,pytest,通过,"返回 200 且响应体为 {""status"": ""ok""}",evidence/TC-001-health.json,
TC-004,服务基础接口,POST 请求处理,P2,demo_server 已启动,发送 POST 请求,返回 405 JSON 错误,POST /items,curl,失败,返回 501 HTML 错误页,evidence/TC-004-post-error.txt,BUG-001
TC-005,安全与传输,HTTPS 访问,P2,配置 TLS 证书,使用 HTTPS 访问,建立 TLS 连接,https://127.0.0.1:8765/health,手工,阻塞,本地演示服务未启用 TLS（不在本轮范围）,,
```

- **五种合法状态**：`通过`、`失败`、`阻塞`、`跳过`、`未执行`（出现其他状态值时读表阶段直接报错）。
- **通过率计算**：`执行通过率 = 通过 ÷（通过 + 失败）`；当已执行数为 `0` 时记为「不适用」，`阻塞`、`跳过`、`未执行` 单列统计。
- **证据要求**：`通过` / `失败` 须填写预期结果、实际结果与证据路径；`阻塞` / `跳过` 须填写预期结果与实际原因，不强制要求证据路径。
- **缺陷等级（L1–L5）**：`L1 致命`（崩溃/数据丢失/核心流程不可用，立即修复）、`L2 严重`（主功能异常/计算错误/安全漏洞，24h 内修复）、`L3 一般`（非核心异常/兼容问题）、`L4 轻微`（文案/排版）、`L5 建议`（体验优化）。

#### ⌨️ `workflow.py` 命令与退出码契约

| 命令 | 核心参数 | 作用 |
|---|---|---|
| `workflow.py init <目录>` | `--name`、`--test-type`、`--force` | 生成空白交付骨架、`evidence/` 与初始 `state.json` |
| `workflow.py next <目录>` | `--no-check-files` | 基于 `state.json` 与磁盘文件输出当前阶段、缺口与下一步指令 |
| `workflow.py checkpoint <目录>` | `--pass {start\|execute\|close\|closed}` / `--reset`、`--note` | 顺序推进或回退检查点状态 |
| `workflow.py summary <目录>` | `--strict`、`--check-files` | 复算五态统计与通过率，列出字段缺口及缺失证据文件 |
| `workflow.py report <目录>` | `--format {docx\|html\|both}`、`--output`、`--check-files`、`--allow-missing-evidence` | 校验证据闸并生成 `.docx` / `.html` 测试报告 |

> **退出码定义**：`0` 正常通过 ｜ `1` `summary --strict` 存在缺口 ｜ `2` 参数错误、状态乱序、配置未填或 CSV 结构非法 ｜ `3` 证据闸拦截（缺字段或证据文件不存在）。

---

### 05 / 快速开始

#### 1. 安装基础依赖

```bash
pip install -r 工具/可运行示例/requirements.txt
```

<details>
<summary>使用国内镜像源安装</summary>

```bash
pip install -r 工具/可运行示例/requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

</details>

#### 2. 运行内置演示样例

```bash
# 查看样例状态机进度
python workflow.py next examples/demo-run

# 复算统计并校验证据文件（计划 5 / 已执行 4 / 通过 3 / 失败 1 / 阻塞 1 / 执行通过率 75.0%）
python workflow.py summary examples/demo-run --strict --check-files

# 导出 Word (.docx) 与单文件交互式 HTML (.html) 双格式报告
python workflow.py report examples/demo-run --format both --output work/demo-report --check-files
```

#### 3. 初始化新项目

```bash
python workflow.py init work/my-app --name "示例产品" --test-type "API"
python workflow.py next work/my-app
python workflow.py checkpoint work/my-app --pass start
python workflow.py summary work/my-app --strict --check-files
python workflow.py report work/my-app --format both --check-files
```

#### 4. 接入 AI 编程助手

通过 Skills CLI 一键安装 [`.agents/skills/`](.agents/skills/) 下的 10 项技能：

```bash
npx skills add Joseph-051002/testing-workflow
```

或让 Codex / Cursor 读取 [`AGENTS.md`](AGENTS.md)、Claude Code 读取 [`CLAUDE.md`](CLAUDE.md)、其它对话工具使用 [`PROMPT.md`](PROMPT.md)。

<details>
<summary>常用 AI 协作指令模板</summary>

- **启动新项目**：*「参照 `AGENTS.md` 为目标地址 `http://127.0.0.1:8765` 初始化测试项目 `work/my-api`，完成 Stage 1 需求梳理与用例设计后运行 `workflow.py next` 提交 `CP-Start` 确认。」*
- **断点恢复执行**：*「运行 `python workflow.py next work/my-api`，严格按照输出中的当前阶段与下一步指令推进，未通过对应检查点前不提前生成报告。」*
- **移动端视觉巡检**：*「使用 `midscene-android` 技能对当前连接设备上的目标应用首页及登录流程执行巡检，将截图证据保存至 `evidence/` 并回填 `02-测试用例.csv`。」*

</details>

---

### 06 / 内置 Agent Skills

| 技能 | 适用范围 | 路径 |
|---|---|---|
| `api-test` | 基于 `pytest` 与 `requests` 的接口测试及 JSON Schema 契约校验 | [`.agents/skills/api-test/`](.agents/skills/api-test/SKILL.md) |
| `web-test` | 基于 Playwright 或 Selenium 的浏览器端自动化测试 | [`.agents/skills/web-test/`](.agents/skills/web-test/SKILL.md) |
| `webapp-testing` | 依据四阶段章程执行的 Web 应用端到端测试 | [`.agents/skills/webapp-testing/`](.agents/skills/webapp-testing/SKILL.md) |
| `app-test` | 基于 Appium 的 Android / iOS 原生移动端自动化测试 | [`.agents/skills/app-test/`](.agents/skills/app-test/SKILL.md) |
| `midscene-android` | 面向 WebView 及跨端自绘界面的视觉驱动 Android 测试 | [`.agents/skills/midscene-android/`](.agents/skills/midscene-android/SKILL.md) |
| `systematic-debugging` | 自动化测试失败的根因定位与问题归类流程 | [`.agents/skills/systematic-debugging/`](.agents/skills/systematic-debugging/SKILL.md) |
| `test-fixing` | 自动化测试定位器更新、等待策略优化与断言修正 | [`.agents/skills/test-fixing/`](.agents/skills/test-fixing/SKILL.md) |
| `report-gen` | 标准《功能特点与测试重点报告》`.docx` 生成流程 | [`.agents/skills/report-gen/`](.agents/skills/report-gen/SKILL.md) |
| `read-docx` | 读取 `.docx` 文档并转换为 Markdown、纯文本或 JSON | [`.agents/skills/read-docx/`](.agents/skills/read-docx/SKILL.md) |
| `read-xlsx` | 读取 Excel 表格并导出为 Markdown、CSV 或 JSON | [`.agents/skills/read-xlsx/`](.agents/skills/read-xlsx/SKILL.md) |

---

### 07 / 目录结构与本地验证

| 路径 | 说明 |
|---|---|
| [`workflow.py`](workflow.py) | 统一命令行入口：`init` / `next` / `checkpoint` / `summary` / `report` |
| [`方法论/01-测试工作章程.md`](方法论/01-测试工作章程.md) | 核心章程：四阶段定义、检查点规范、数据口径与自动化红线 |
| [`方法论/01B-测试执行细则参考.md`](方法论/01B-测试执行细则参考.md) | 执行细则：各端测试命令、字段说明、模板与自检清单 |
| `方法论/06~14, 20~26, 30` | 专项章程：API、Web、App、uni-app、性能、APK 分析、报告与截图规范 |
| `.agents/skills/` | 10 个标准 AI Agent Skills |
| [`工具/可运行示例/`](工具/可运行示例/) | 演示服务、状态机（`state.py`）、双格式报告生成器（`report_docx.py` / `report_html.py`）与单元测试 |
| [`工具/midscene/`](工具/midscene/) | Android WebView 视觉巡检与遍历脚本 |
| `工具/_reference/` | 历史参考实现存档 |
| `模板/` | 空白项目交付模板 |
| [`examples/demo-run/`](examples/demo-run/) | 端到端演示项目（含 [`demo-report.html`](examples/demo-run/demo-report.html) 与 [`state.json`](examples/demo-run/state.json)） |
| [`.github/workflows/ci.yml`](.github/workflows/ci.yml) | GitHub Actions 持续集成配置 |

```bash
# 运行状态机、统计口径、双格式报告与 CLI 单元测试（39 项）
python -m pytest 工具/可运行示例/tests/unit -v

# 运行本地演示服务 API 测试（需在另一终端启动 python 工具/可运行示例/demo_server.py）
python -m pytest 工具/可运行示例/tests/api -v

# 校验仓库内全部 Markdown 相对路径链接
python 工具/可运行示例/utils/check_links.py
```

---

<div align="center">

[MIT](LICENSE) © 2026 Joseph-051002

</div>
