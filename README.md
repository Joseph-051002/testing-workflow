# 测试工作流（Testing Workflow for AI Agents）

<p align="left">
  <a href="https://github.com/Joseph-051002/testing-workflow/actions/workflows/ci.yml"><img src="https://github.com/Joseph-051002/testing-workflow/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-blue.svg" alt="License: MIT"></a>
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB.svg" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/Agent_Skills-10-10B981.svg" alt="10 Agent Skills">
</p>

中文 | [English](README_EN.md)

一套**给 AI 编程助手用的软件测试工程工作流**：把「怎么测、怎么验、怎么出报告」写成 AI 可执行的章程、技能包（Skills）和**代码级硬证据闸**。

覆盖 **API / Web / 移动端（Appium & Midscene）/ 性能** 四类测试，从需求收集到报告归档共 **10 步 + 3 个必须与人对齐的检查点**。

> **给 AI 用** → 把仓库交给 AI，让它先读 [`AGENTS.md`](AGENTS.md)（或安装为 Agent Skills）  
> **给人用** → 本文件 + [`方法论/01-测试工作章程.md`](方法论/01-测试工作章程.md) 即可上手

---

## 它解决什么问题

让 AI 做测试，最怕三件事：**悄悄跳步、假装通过、口头瞎编通过率**。本仓库用硬约束把漏洞堵死：

| 机制 | 治什么 |
|---|---|
| **10 步固定流程** | AI 不会自创捷径，不会漏掉环境确认、结果记录和回归验证 |
| **3 个检查点（CP）** | 用例设计后 / 缺陷追踪后 / 报告生成后**必须停下来跟人确认**，不许一路跑到黑 |
| **代码级硬证据闸** | 统计只认 `02-测试用例.csv`；缺字段或填假证据路径直接**退出码 `3` 拒绝出报告** |

### 10 秒看懂「硬证据闸」怎么拦住 AI 造假

只要「通过 / 失败」用例缺少实际结果、证据路径，或者开启 `--check-files` 后本地文件根本不存在，统计和出报告会直接报错拦截：

```text
$ python workflow.py summary work/my-app --strict --check-files
项目：my-app
用例表：work/my-app/02-测试用例.csv

统计项        数量/比例
-----------------------
计划          2
已执行        2
通过          2
...
执行通过率    100.0%

⚠️ 缺口 2 处（通过/失败缺证据或文件缺失，阻塞/跳过缺原因）：
  - TC-001（通过）缺：实际结果、证据路径
  - TC-002（通过）证据文件不存在：evidence/fake.png
strict 模式：存在缺口，判定不通过。  # exit code 1

$ python workflow.py report work/my-app --check-files
证据闸拦截：证据缺口 2 处，拒绝生成报告：
...
请先按缺口清单补齐对应字段；确需放行请加 --allow-missing-evidence（报告将标注证据不全）。  # exit code 3
```

而证据齐备的真实交付物（见 [`examples/demo-run/`](examples/demo-run/)），会复算出可追溯的结果：

```text
$ python workflow.py summary examples/demo-run --strict --check-files
项目：demo-run
用例表：.../examples/demo-run/02-测试用例.csv

统计项        数量/比例
-----------------------
计划          5
已执行        4
通过          3
失败          1
阻塞          1
跳过          0
未执行        0
执行通过率    75.0%

✅ 未发现必填证据字段缺口。
```

---

## 快速开始

### 1. 安装基础依赖

```bash
pip install -r 工具/可运行示例/requirements.txt
```

<details>
<summary>国内环境可使用清华镜像源</summary>

```bash
pip install -r 工具/可运行示例/requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

</details>

### 2. 立即体验完整交付样例（10 秒）

```bash
# 复算样例统计并校验本地证据文件
python workflow.py summary examples/demo-run --strict --check-files

# 校验证据闸并生成标准 Word 测试报告
python workflow.py report examples/demo-run --output work/demo-report.docx --check-files
```

### 3. 开启你自己的新测试项目（3 步闭环）

```bash
# 1）一键生成空白项目骨架（章程、功能树、用例 CSV、缺陷模板、报告配置、evidence/）
python workflow.py init work/my-app --name "我的产品" --test-type "API"

# 2）把指令交给 AI（Codex / Claude Code / Cursor / Antigravity），按工作流推进 ①~⑦
# 3）复算统计 & 生成 Word 测试报告
python workflow.py summary work/my-app --strict --check-files
python workflow.py report work/my-app --check-files
```

### 4. 作为 AI Agent Skills 一键挂载（可选）

本仓库内置 10 个符合标准规范的 Agent Skills（位于 [`.agents/skills/`](.agents/skills/)）：

```bash
npx skills add Joseph-051002/testing-workflow
```

或按 AI 宿主读取对应入口文件：

| 你用哪个 AI | 让它读 | 说明 |
|---|---|---|
| Codex / Cursor / 通用 Agent | [`AGENTS.md`](AGENTS.md) | 主入口与核心约束 |
| Claude Code | [`CLAUDE.md`](CLAUDE.md) | Claude Code 默认项目入口 |
| 其它 / 对话框直接粘贴 | [`PROMPT.md`](PROMPT.md) | 一段可直接复制的启动提示词 |

向 AI 下达任务模板：

```text
按工作流做一轮完整测试。
产品：<产品名>    版本：<x.y.z>
目标：<APK 路径 / 测试环境地址 / 网址>
授权范围：<只读 / 可写测试数据>
```

> **完整测试**走全部 10 步；**局部任务**（只记缺陷 / 只出报告 / 只复验）只做对应部分，AI 必须标明「未执行完整测试」，不许伪造通过率。

---

## 10 个内置 Agent Skills

| Skill | 适用场景 | 路径 |
|---|---|---|
| `api-test` | pytest + requests 接口测试与 JSON Schema 契约校验 | [`.agents/skills/api-test/`](.agents/skills/api-test/SKILL.md) |
| `web-test` | Playwright / Selenium 浏览器端自动化测试 | [`.agents/skills/web-test/`](.agents/skills/web-test/SKILL.md) |
| `webapp-testing` | Web 应用端到端全流程测试（按 10 步章程执行） | [`.agents/skills/webapp-testing/`](.agents/skills/webapp-testing/SKILL.md) |
| `app-test` | Appium Android / iOS 原生移动端自动化 | [`.agents/skills/app-test/`](.agents/skills/app-test/SKILL.md) |
| `midscene-android` | 视觉驱动 Android 测试（专为 uni-app / WebView 难定位场景） | [`.agents/skills/midscene-android/`](.agents/skills/midscene-android/SKILL.md) |
| `systematic-debugging` | 自动化失败根因定位与问题分类 | [`.agents/skills/systematic-debugging/`](.agents/skills/systematic-debugging/SKILL.md) |
| `test-fixing` | 定位器、等待策略与断言健壮性修复 | [`.agents/skills/test-fixing/`](.agents/skills/test-fixing/SKILL.md) |
| `report-gen` | 生成标准《功能特点与测试重点报告》`.docx` | [`.agents/skills/report-gen/`](.agents/skills/report-gen/SKILL.md) |
| `read-docx` | 读取 Word 文档转 Markdown/文本/JSON | [`.agents/skills/read-docx/`](.agents/skills/read-docx/SKILL.md) |
| `read-xlsx` | 读取 Excel 表格转 Markdown/CSV/JSON | [`.agents/skills/read-xlsx/`](.agents/skills/read-xlsx/SKILL.md) |

---

## 10 步流程与核心规则

| 步 | 做什么 | 产出 |
|:--:|---|---|
| ① | 需求与资料收集 | 需求理解清单、待确认项 |
| ② | 环境准备 | 环境矩阵、可测/受阻状态 |
| ③ | 测试计划 | 范围、风险、优先级、入口/退出条件 |
| ④ | 用例设计（建功能树 + 写明确预期） | 功能树、用例清单、覆盖缺口 |
| 🔴 | **CP-Start** —— 提交范围/环境/用例，等人确认 | 用户确认 |
| ⑤ | 测试执行（高风险冒烟 → 功能 → 异常 → 兼容） | 日志、截图、实际结果 |
| ⑥ | 结果记录（逐条通过/失败/阻塞/跳过） | 可追溯的用例状态 |
| ⑦ | 缺陷追踪（隔离复现、留最小步骤） | 缺陷清单、待判定项 |
| 🔴 | **CP-Execute** —— 提交统计与缺陷清单，等人确认 | 用户确认 |
| ⑧ | 测试报告（《功能特点与测试重点报告》） | `.docx` 报告 + 证据索引 |
| 🔴 | **CP-Close** —— 提交报告与审核要点，等人确认 | 用户确认 |
| ⑨ | 回归验证 | 回归记录、更新后的缺陷状态 |
| ⑩ | 项目闭环（归档全部记录） | 可移交的测试记录 |

### 统计口径（防止数字注水）

唯一实现在 [`工具/可运行示例/utils/evidence.py`](工具/可运行示例/utils/evidence.py)：

- **执行通过率** = `通过 ÷（通过 + 失败）`；分母为 `0` 时写「不适用」，**绝不写 100%**
- **阻塞 / 跳过 / 未执行** 单独计数，不并入已执行分母
- **通过 / 失败** 必须填齐「预期结果 + 实际结果 + 证据路径」；**阻塞 / 跳过** 必须写明原因（预期 + 实际），不强求截图路径
- **缺陷关闭率** = 已验证关闭 ÷ 已确认缺陷；「开发说修了」不等于「已验证关闭」

---

## 目录结构

| 目录 / 文件 | 用途 |
|---|---|
| [`workflow.py`](workflow.py) | 统一 CLI：`init` 建项、`summary` 复算与审证据、`report` 出报告 |
| [`方法论/01-测试工作章程.md`](方法论/01-测试工作章程.md) | **主章程**：10 步流程、3 检查点、附录 D 自动化红线 |
| `方法论/06~14, 20~26, 30` | **专项章程**：API / Web / App / uni-app / 性能 / APK 拆包 / 报告 / 截图规范 |
| `.agents/skills/` | **10 个标准 AI 技能包** |
| [`工具/可运行示例/`](工具/可运行示例/) | 干净可运行的演示服务、API/Web/App/性能示例、单元测试与核心工具链 |
| [`工具/midscene/`](工具/midscene/) | Android WebView 视觉巡检与自动遍历脚本 |
| `工具/_reference/` | 历史方法实现存档（供参考，正式出报告请用 `workflow.py` 与 `可运行示例/`） |
| `模板/` | 空白交付模板（测试章程、功能树、用例 CSV、执行/缺陷记录、报告配置等） |
| [`examples/demo-run/`](examples/demo-run/) | 针对本地 `demo_server.py` 跑通的端到端交付样例 |
| [`.github/workflows/ci.yml`](.github/workflows/ci.yml) | GitHub Actions 自动验证（单测 + API 联调 + 证据闸 + 断链检查） |

---

## 本地运行自带验证集

```bash
# 1. 运行证据口径与 CLI 单元测试（32 项，不依赖外部服务）
python -m pytest 工具/可运行示例/tests/unit -v

# 2. 联调本地演示服务 API 测试（需另开终端运行 python 工具/可运行示例/demo_server.py）
python -m pytest 工具/可运行示例/tests/api -v

# 3. 检查全部 Markdown 内部链接
python 工具/可运行示例/utils/check_links.py
```

---

## 许可

[MIT](LICENSE) © 2026 Joseph-051002
