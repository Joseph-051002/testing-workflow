# Testing Workflow for AI Agents

<p align="left">
  <a href="https://github.com/Joseph-051002/testing-workflow/actions/workflows/ci.yml"><img src="https://github.com/Joseph-051002/testing-workflow/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-blue.svg" alt="License: MIT"></a>
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB.svg" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/Agent_Skills-10-10B981.svg" alt="10 Agent Skills">
</p>

[中文](README.md) | English

An **engineering-grade software testing workflow built for AI coding agents** (Codex, Claude Code, Cursor, Antigravity, etc.).  
It turns QA discipline into executable charters, 10 standardized Agent Skills, and a **code-enforced Evidence Gate** covering **API, Web, Mobile (Appium & Midscene), and Performance** testing.

---

## Why This Exists

When AI agents run software tests, three failure modes show up constantly: **silently skipping steps, faking `PASS`, and fabricating pass rates**. This repository blocks all three structurally:

| Guardrail | What It Prevents |
|---|---|
| **10-Step Deterministic Flow** | Agents follow a fixed lifecycle from requirements to closure without skipping setup or regression |
| **3 Human Checkpoints (`CP`)** | Agents must pause and align with a human after test case design (`CP-Start`), defect triage (`CP-Execute`), and report generation (`CP-Close`) |
| **Code-Enforced Evidence Gate** | Metrics are recomputed exclusively from `02-测试用例.csv`; missing fields or nonexistent evidence files fail report generation with **exit code `3`** |

### Evidence Gate in Action

```text
$ python workflow.py summary work/my-app --strict --check-files
# If a "通过" (Pass) or "失败" (Fail) row lacks expected/actual/evidence,
# or if the referenced evidence file does not exist on disk:
⚠️ 缺口 2 处（通过/失败缺证据或文件缺失，阻塞/跳过缺原因）：
  - TC-001（通过）缺：实际结果、证据路径
  - TC-002（通过）证据文件不存在：evidence/fake.png
strict 模式：存在缺口，判定不通过。  # exits with 1

$ python workflow.py report work/my-app --check-files
# Refuses to generate the .docx report (exits with 3) unless explicitly overridden
# with --allow-missing-evidence (which stamps the missing gaps into the report body).
```

Verify the included end-to-end sample ([`examples/demo-run/`](examples/demo-run/)):

```text
$ python workflow.py summary examples/demo-run --strict --check-files
计划 5 | 已执行 4 | 通过 3 | 失败 1 | 阻塞 1 | 执行通过率 75.0%
✅ 未发现必填证据字段缺口。
```

---

## Quick Start

### 1. Install Python dependencies

```bash
pip install -r 工具/可运行示例/requirements.txt
```

### 2. Try the End-to-End Sample (10 seconds)

```bash
python workflow.py summary examples/demo-run --strict --check-files
python workflow.py report examples/demo-run --output work/demo-report.docx --check-files
```

### 3. Start a New Test Project

```bash
# Scaffold charter, feature tree, CSV case table, defect template, report config, and evidence/
python workflow.py init work/my-app --name "My App" --test-type "API"

# Hand the workspace to your AI agent (read AGENTS.md / CLAUDE.md / PROMPT.md), then verify & export:
python workflow.py summary work/my-app --strict --check-files
python workflow.py report work/my-app --check-files
```

### 4. Install as AI Agent Skills

All 10 skills live under [`.agents/skills/`](.agents/skills/) and follow the standard `SKILL.md` format:

```bash
npx skills add Joseph-051002/testing-workflow
```

---

## Built-in 10 Agent Skills

| Skill | Purpose | Path |
|---|---|---|
| `api-test` | REST API testing with `pytest` + `requests` & JSON Schema validation | [`.agents/skills/api-test/`](.agents/skills/api-test/SKILL.md) |
| `web-test` | Browser automation with Playwright or Selenium | [`.agents/skills/web-test/`](.agents/skills/web-test/SKILL.md) |
| `webapp-testing` | Full 10-step Web application QA workflow | [`.agents/skills/webapp-testing/`](.agents/skills/webapp-testing/SKILL.md) |
| `app-test` | Native Android/iOS mobile automation via Appium | [`.agents/skills/app-test/`](.agents/skills/app-test/SKILL.md) |
| `midscene-android` | Vision-driven Android testing (for WebView / uni-app elements) | [`.agents/skills/midscene-android/`](.agents/skills/midscene-android/SKILL.md) |
| `systematic-debugging` | Root-cause failure analysis without guessing | [`.agents/skills/systematic-debugging/`](.agents/skills/systematic-debugging/SKILL.md) |
| `test-fixing` | Locator, wait-strategy, and assertion hardening | [`.agents/skills/test-fixing/`](.agents/skills/test-fixing/SKILL.md) |
| `report-gen` | Structured `.docx` feature & test-focus report generation | [`.agents/skills/report-gen/`](.agents/skills/report-gen/SKILL.md) |
| `read-docx` | Convert `.docx` specs into Markdown/text/JSON | [`.agents/skills/read-docx/`](.agents/skills/read-docx/SKILL.md) |
| `read-xlsx` | Convert `.xlsx`/`.xls` spreadsheets into Markdown/CSV/JSON | [`.agents/skills/read-xlsx/`](.agents/skills/read-xlsx/SKILL.md) |

---

## Repository Layout

| Path | Description |
|---|---|
| [`workflow.py`](workflow.py) | Unified CLI: `init`, `summary`, and `report` |
| [`AGENTS.md`](AGENTS.md) / [`CLAUDE.md`](CLAUDE.md) / [`PROMPT.md`](PROMPT.md) | Entry instructions for AI coding agents |
| [`方法论/01-测试工作章程.md`](方法论/01-测试工作章程.md) | Master 10-step charter, 3 checkpoints, and automation redlines |
| `方法论/` | Specialized charters (API, Web, Appium, uni-app, Performance, APK, Reports) |
| `.agents/skills/` | 10 standardized Agent Skills |
| [`工具/可运行示例/`](工具/可运行示例/) | Clean runnable demo server, API/Web/App/perf examples, unit tests, and core utilities |
| [`工具/midscene/`](工具/midscene/) | Vision-driven Android crawl & test scripts |
| `工具/_reference/` | Archived reference implementations |
| `模板/` | Blank deliverable templates |
| [`examples/demo-run/`](examples/demo-run/) | Complete runnable sample deliverable against `demo_server.py` |
| [`.github/workflows/ci.yml`](.github/workflows/ci.yml) | GitHub Actions CI (unit tests, API smoke tests, evidence gate, link checks) |

---

## Run the Test Suite Locally

```bash
python -m pytest 工具/可运行示例/tests/unit -v
python 工具/可运行示例/utils/check_links.py
```

## License

[MIT](LICENSE) © 2026 Joseph-051002
