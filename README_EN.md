<div align="center">

![Testing Workflow Hero Banner](assets/banner.jpg)

# Testing Workflow

**An Engineering-Grade Software Testing Workflow & Toolkit for AI Agents**

Four-Stage Flow · Human Checkpoints · External State Navigator · Code-Enforced Evidence Gate · Dual-Format Reports

<p>
  <a href="https://github.com/Joseph-051002/testing-workflow/actions/workflows/ci.yml"><img src="https://github.com/Joseph-051002/testing-workflow/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-blue.svg" alt="License: MIT"></a>
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB.svg" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/Stages-4_%2B_3_Checkpoints-0EA5E9.svg" alt="4 Stages + 3 Checkpoints">
  <img src="https://img.shields.io/badge/Agent_Skills-10-10B981.svg" alt="10 Agent Skills">
</p>

[Architecture](#01--workflow-architecture--deliverables) · [Live Previews](#02--cli--report-previews) · [Capabilities](#03--testing-capabilities--toolchain) · [Engineering Contract](#04--engineering-rules--cli-contract) · [Quick Start](#05--quick-start) · [Skills](#06--built-in-agent-skills) · [中文](README.md)

</div>

<br/>

| `4` Controlled Stages | `3` Human Checkpoints | `10` Agent Skills | `2` Report Formats |
| :---: | :---: | :---: | :---: |
| `Plan → Execute → Report → Close` | `CP-Start` · `CP-Execute` · `CP-Close` | API / Web / Mobile / Debug / Reports | Archived `.docx` + Single-File `.html` |

<br/>

<table>
  <tr>
    <td width="50%">
      <strong>📋 Four-Stage Controlled Flow</strong><br/>
      Structures the QA lifecycle into <code>Plan → Execute → Report → Close</code> with three mandatory human checkpoints for scope, defect triage, and release sign-off.
    </td>
    <td width="50%">
      <strong>🧭 External State Management (<code>workflow.py next</code>)</strong><br/>
      Derives project progress from <code>state.json</code> and workspace files on disk, outputting current stage, missing items, and the exact next command.
    </td>
  </tr>
  <tr>
    <td width="50%">
      <strong>🛡️ Code-Enforced Evidence Gate (<code>--check-files</code>)</strong><br/>
      Recomputes all metrics exclusively from <code>02-测试用例.csv</code> and verifies evidence files on disk; missing fields or files fail report generation with exit code <code>3</code>.
    </td>
    <td width="50%">
      <strong>📊 Dual-Format Reports &amp; Multi-Stack Tools</strong><br/>
      Generates both formal <code>.docx</code> documents and zero-dependency interactive <code>.html</code> reports alongside API, Playwright, Appium, Midscene, and Locust tools.
    </td>
  </tr>
</table>

> **Entry Points**: Point AI coding agents to [`AGENTS.md`](AGENTS.md) or install via Agent Skills. For full methodology details, see [`方法论/01-测试工作章程.md`](方法论/01-测试工作章程.md) and [`方法论/01B-测试执行细则参考.md`](方法论/01B-测试执行细则参考.md).

---

### 01 / Workflow Architecture & Deliverables

```mermaid
flowchart LR
    S1["Stage 1: Plan\n(Scope · Env · Cases)"] --> CP1{"CP-Start\nScope & Case Review"}
    CP1 -->|checkpoint --pass start| S2["Stage 2: Execute\n(Run · Log · Defects)"]
    S2 --> CP2{"CP-Execute\nEvidence Gate & Triage"}
    CP2 -->|checkpoint --pass execute| S3["Stage 3: Report\n(Export .docx & .html)"]
    S3 --> CP3{"CP-Close\nRelease Sign-off"}
    CP3 -->|checkpoint --pass close| S4["Stage 4: Close\n(Verify Fixes & Archive)"]
    NEXT["workflow.py next\n(Disk State Inspector)"] -.-> S1 & S2 & S3 & S4
```

Each stage enforces concrete deliverables and progression gates:

| Stage | Core Activities | Generated Artifacts | Gate / Exit Criteria |
|---|---|---|---|
| **Stage 1 · Plan** | Spec parsing, environment & device checks, scope & risk definition, feature tree & case design | `00-测试章程.md`, `01-功能树.md`, `02-测试用例.csv`, `report_config.json`, `state.json` | **`CP-Start`**: Non-placeholder `report_config.json` & non-empty CSV; approved via `checkpoint --pass start` |
| **Stage 2 · Execute** | Run normal, negative, boundary, compatibility & security tests; capture logs/screenshots; triage L1–L5 defects | Updated `02-测试用例.csv`, `04-缺陷记录.md`, files in `evidence/` | **`CP-Execute`**: Zero `未执行` rows, zero `--check-files` gaps, L1/L2 escalated immediately; approved via `checkpoint --pass execute` |
| **Stage 3 · Report** | Recompute pass rate and status counts, enforce the Evidence Gate, export reports | `<product>-测试报告.docx` / `.html` | **`CP-Close`**: Report & release recommendation reviewed; approved via `checkpoint --pass close` |
| **Stage 4 · Close** | Re-test fixed defects, update defect statuses, regenerate report if needed, archive records | Final reports, configs, work logs, user manual (if requested) | Archive verified and closed via `checkpoint --pass closed` |

---

### 02 / CLI & Report Previews

#### 🧭 External State Navigator & Evidence Gate

`workflow.py next` inspects `state.json` and disk files to surface pending work and stage restrictions; `workflow.py report --check-files` exits with code `3` whenever required fields or evidence files are missing:

<div align="center">
  <img src="assets/cli-preview.png" alt="workflow.py State Navigator and Evidence Gate CLI output" width="880"/>
</div>

#### 📊 Single-File Interactive HTML Report

[`examples/demo-run/demo-report.html`](examples/demo-run/demo-report.html) is a zero-dependency report generated from [`examples/demo-run/`](examples/demo-run/), featuring KPI summary cards, a segmented status bar, defect badges, and an interactive filterable/searchable test case table:

<div align="center">
  <img src="assets/report-preview.png" alt="Interactive single-file HTML test report preview" width="880"/>
</div>

---

### 03 / Testing Capabilities & Toolchain

| Track | Primary Stack | Included Tools & Standards |
|---|---|---|
| 🔌 **API & Contract** | `pytest` · `requests` · `jsonschema` | Dependency-free [`demo_server.py`](工具/可运行示例/demo_server.py), smoke & schema tests ([`test_demo_api.py`](工具/可运行示例/tests/api/test_demo_api.py)), Postman collection template, and mock latency/failure reference servers ([`工具/_reference/05-mock-server/`](工具/_reference/05-mock-server/)). |
| 🌐 **Web Automation** | `Playwright` · `Selenium` | Enforces locator priority (`getByRole` > `getByLabel` > `getByTestId` > `getByText` > `CSS`) and forbids brittle class chains; [`playwright.config.js`](工具/可运行示例/web/playwright.config.js) captures screenshots, video, and traces on failure. |
| 📱 **Mobile & WebView** | `Appium` · `Midscene Android` · `ADB` | Native tooling includes [`env_check.py`](工具/_reference/03-mobile-testing/appium/env_check.py), [`adb_probe.py`](工具/可运行示例/mobile/adb_probe.py), and [`23-Appium脚本编写规范.md`](方法论/23-Appium脚本编写规范.md); for WebView / custom-rendered UIs, [`工具/midscene/`](工具/midscene/) provides vision-driven inspection (`inspect.js`), crawling (`crawl.js`), YAML case runner (`run-case.js`), and page coverage diffing (`extract-pages.js` / `diff-unpack.js`); static APK inspection via [`apk_inspect.py`](工具/可运行示例/utils/apk_inspect.py). |
| ⚡ **Performance & Utilities** | `Locust` · `JMeter` · `python-docx` | Load-test templates ([`locustfile.py`](工具/可运行示例/performance/locustfile.py), `.jmx`) plus [`工具/可运行示例/utils/`](工具/可运行示例/utils/) for document parsing (`read_artifact.py`), log summaries (`log_summary.py`), OCR (`ocr_image.py`), boundary image generation (`image_factory.py`), and link checking (`check_links.py`). |

---

### 04 / Engineering Rules & CLI Contract

#### 🚨 Four Automation Redlines

| # | Rule | Requirement |
|:--:|---|---|
| **01** | **Never Swallow Exceptions** | Failed actions must raise or call `pytest.fail()`; catching errors only to print logs is prohibited. |
| **02** | **Verify Action Side Effects** | Issuing `click()` does not prove success; verify navigation, text updates, or state changes afterward. |
| **03** | **Screenshots Are Not Assertions** | Screenshots and logs serve as supporting evidence; pass/fail decisions must be asserted in code. |
| **04** | **Surface Framework Errors** | Appium session drops or WebView context-switch failures must fail the test run immediately. |

#### 📄 Single Source of Truth & Metrics

All metric calculations live exclusively in [`工具/可运行示例/utils/evidence.py`](工具/可运行示例/utils/evidence.py), reading from `<project>/02-测试用例.csv`:

```csv
ID,模块,功能点,优先级,前置条件,步骤,预期结果,测试数据,自动化方式,状态,实际结果,证据路径,缺陷ID
TC-001,服务基础接口,健康检查,P0,demo_server 已启动,请求 GET /health,"返回 200 且响应体为 {""status"": ""ok""}",GET /health,pytest,通过,"返回 200 且响应体为 {""status"": ""ok""}",evidence/TC-001-health.json,
TC-004,服务基础接口,POST 请求处理,P2,demo_server 已启动,发送 POST 请求,返回 405 JSON 错误,POST /items,curl,失败,返回 501 HTML 错误页,evidence/TC-004-post-error.txt,BUG-001
TC-005,安全与传输,HTTPS 访问,P2,配置 TLS 证书,使用 HTTPS 访问,建立 TLS 连接,https://127.0.0.1:8765/health,手工,阻塞,本地演示服务未启用 TLS（不在本轮范围）,,
```

- **Allowed Statuses**: `通过` (Passed), `失败` (Failed), `阻塞` (Blocked), `跳过` (Skipped), `未执行` (Not Executed); any other value raises `CaseTableError`.
- **Execution Pass Rate**: `Passed / (Passed + Failed)`; outputs `"不适用"` (N/A) when the denominator is `0`. `Blocked`, `Skipped`, and `Not Executed` are excluded from the denominator.
- **Evidence Rules**: `Passed` and `Failed` rows require expected result, actual result, and evidence path; `Blocked` and `Skipped` rows require expected result and reason without requiring screenshot paths.
- **Defect Severity (L1–L5)**: `L1` Critical (crash/data loss/core flow broken), `L2` Major (primary feature defect/calculation error/security issue), `L3` Normal (non-core/compatibility issue), `L4` Minor (copy/layout), `L5` Suggestion (UX improvement).

#### ⌨️ `workflow.py` CLI & Exit-Code Contract

| Command | Key Options | Behavior |
|---|---|---|
| `workflow.py init <dir>` | `--name`, `--test-type`, `--force` | Scaffolds deliverable templates, `evidence/`, and `state.json` |
| `workflow.py next <dir>` | `--no-check-files` | Reads `state.json` and workspace files to print stage, gaps, and next command |
| `workflow.py checkpoint <dir>` | `--pass {start\|execute\|close\|closed}` / `--reset`, `--note` | Advances or resets checkpoint state sequentially |
| `workflow.py summary <dir>` | `--strict`, `--check-files` | Recomputes metrics and reports missing fields or missing evidence files |
| `workflow.py report <dir>` | `--format {docx\|html\|both}`, `--output`, `--check-files`, `--allow-missing-evidence` | Enforces the Evidence Gate and exports `.docx` / `.html` reports |

> **Exit Codes**: `0` Success ｜ `1` `summary --strict` gaps detected ｜ `2` Invalid arguments, out-of-order checkpoint, incomplete config, or malformed CSV ｜ `3` Blocked by Evidence Gate.

---

### 05 / Quick Start

#### 1. Install Dependencies

```bash
pip install -r 工具/可运行示例/requirements.txt
```

#### 2. Run the End-to-End Sample

```bash
python workflow.py next examples/demo-run
python workflow.py summary examples/demo-run --strict --check-files
python workflow.py report examples/demo-run --format both --output work/demo-report --check-files
```

#### 3. Start a New Project

```bash
python workflow.py init work/my-app --name "Example App" --test-type "API"
python workflow.py next work/my-app
python workflow.py checkpoint work/my-app --pass start
python workflow.py summary work/my-app --strict --check-files
python workflow.py report work/my-app --format both --check-files
```

#### 4. Install as AI Agent Skills

```bash
npx skills add Joseph-051002/testing-workflow
```

Or direct your agent to [`AGENTS.md`](AGENTS.md), [`CLAUDE.md`](CLAUDE.md), or [`PROMPT.md`](PROMPT.md).

<details>
<summary>Example Agent Prompts</summary>

- **Start a cycle**: *"Initialize a test workspace at `work/my-api` per `AGENTS.md`, finish Stage 1 requirements and case design, and run `workflow.py next` to present `CP-Start`."*
- **Resume safely**: *"Run `python workflow.py next work/my-api` and follow only the reported next action without generating reports prior to `CP-Execute`."*
- **Visual mobile inspection**: *"Use the `midscene-android` skill to verify the home and login flows on the connected device, store screenshots under `evidence/`, and update `02-测试用例.csv`."*

</details>

---

### 06 / Built-in Agent Skills

| Skill | Scope | Path |
|---|---|---|
| `api-test` | REST API testing with `pytest`, `requests`, and JSON Schema validation | [`.agents/skills/api-test/`](.agents/skills/api-test/SKILL.md) |
| `web-test` | Browser automation using Playwright or Selenium | [`.agents/skills/web-test/`](.agents/skills/web-test/SKILL.md) |
| `webapp-testing` | End-to-end Web application testing following the four-stage charter | [`.agents/skills/webapp-testing/`](.agents/skills/webapp-testing/SKILL.md) |
| `app-test` | Native Android/iOS mobile automation via Appium | [`.agents/skills/app-test/`](.agents/skills/app-test/SKILL.md) |
| `midscene-android` | Vision-driven Android testing for WebView and custom-rendered UIs | [`.agents/skills/midscene-android/`](.agents/skills/midscene-android/SKILL.md) |
| `systematic-debugging` | Structured failure root-cause analysis and issue classification | [`.agents/skills/systematic-debugging/`](.agents/skills/systematic-debugging/SKILL.md) |
| `test-fixing` | Locator updates, wait-strategy tuning, and assertion stabilization | [`.agents/skills/test-fixing/`](.agents/skills/test-fixing/SKILL.md) |
| `report-gen` | Structured `.docx` feature and test-focus report generation | [`.agents/skills/report-gen/`](.agents/skills/report-gen/SKILL.md) |
| `read-docx` | Convert `.docx` documents into Markdown, plain text, or JSON | [`.agents/skills/read-docx/`](.agents/skills/read-docx/SKILL.md) |
| `read-xlsx` | Export `.xlsx`/`.xls` workbooks to Markdown, CSV, or JSON | [`.agents/skills/read-xlsx/`](.agents/skills/read-xlsx/SKILL.md) |

---

### 07 / Repository Structure & Local Verification

| Path | Description |
|---|---|
| [`workflow.py`](workflow.py) | Unified CLI: `init`, `next`, `checkpoint`, `summary`, `report` |
| [`AGENTS.md`](AGENTS.md) / [`CLAUDE.md`](CLAUDE.md) / [`PROMPT.md`](PROMPT.md) | Entry instructions for AI coding agents |
| [`方法论/01-测试工作章程.md`](方法论/01-测试工作章程.md) | Core four-stage charter, checkpoints, metrics specification, and automation redlines |
| [`方法论/01B-测试执行细则参考.md`](方法论/01B-测试执行细则参考.md) | Detailed commands, CSV schema, templates, and checklists |
| `.agents/skills/` | 10 standardized Agent Skills |
| [`工具/可运行示例/`](工具/可运行示例/) | Demo server, state machine (`state.py`), `.docx`/`.html` reporters, and unit tests |
| [`工具/midscene/`](工具/midscene/) | Vision-driven Android inspection and crawl scripts |
| `工具/_reference/` | Archived reference implementations |
| `模板/` | Blank deliverable templates |
| [`examples/demo-run/`](examples/demo-run/) | Complete runnable sample deliverable (includes [`demo-report.html`](examples/demo-run/demo-report.html) & [`state.json`](examples/demo-run/state.json)) |
| [`.github/workflows/ci.yml`](.github/workflows/ci.yml) | GitHub Actions CI configuration |

```bash
# Run unit tests for state machine, metrics, dual-format reports, and CLI (39 tests)
python -m pytest 工具/可运行示例/tests/unit -v

# Run API smoke tests (start python 工具/可运行示例/demo_server.py in another terminal)
python -m pytest 工具/可运行示例/tests/api -v

# Check all Markdown relative links
python 工具/可运行示例/utils/check_links.py
```

---

<div align="center">

[MIT](LICENSE) © 2026 Joseph-051002

</div>
