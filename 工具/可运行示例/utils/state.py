"""外置防失忆状态机（Stage 1~4 + 3 个检查点 + 磁盘实况扫描）。

设计目标：不指望弱模型在长对话里记住自己做到第几步。
每次开局或迷路时运行 `python workflow.py next <项目目录>`，
本模块结合 `state.json` 与磁盘上的实际文件给出唯一明确的下一步动作与红线。
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from evidence import CASES_FILENAME, CaseTableError, load_cases, normalize_status, summarize_file

STATE_FILENAME = "state.json"
GATES = ("start", "execute", "close", "closed")
STAGE_ORDER = ("plan", "execute", "report", "close", "done")

GATE_PREREQ = {
    "start": None,
    "execute": "start",
    "close": "execute",
    "closed": "close",
}

GATE_LABELS = {
    "start": "CP-Start",
    "execute": "CP-Execute",
    "close": "CP-Close",
    "closed": "项目闭环",
}


def default_state() -> dict[str, Any]:
    return {
        "schema_version": 2,
        "checkpoints": {
            "start": {"passed": False, "at": None, "note": ""},
            "execute": {"passed": False, "at": None, "note": ""},
            "close": {"passed": False, "at": None, "note": ""},
        },
        "closed": False,
        "closed_at": None,
    }


def _now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def load_state(project_dir: Path) -> dict[str, Any]:
    state_path = Path(project_dir) / STATE_FILENAME
    if not state_path.is_file():
        return default_state()
    try:
        raw = json.loads(state_path.read_text(encoding="utf-8-sig"))
    except (json.JSONDecodeError, OSError) as exc:
        raise ValueError(f"无法读取状态文件 {state_path}：{exc}") from exc
    if not isinstance(raw, dict):
        raise ValueError(f"状态文件格式错误（须为 JSON 对象）：{state_path}")

    state = default_state()
    raw_cps = raw.get("checkpoints")
    if isinstance(raw_cps, dict):
        for gate in ("start", "execute", "close"):
            entry = raw_cps.get(gate)
            if isinstance(entry, dict):
                state["checkpoints"][gate] = {
                    "passed": bool(entry.get("passed", False)),
                    "at": entry.get("at"),
                    "note": str(entry.get("note") or ""),
                }
    state["closed"] = bool(raw.get("closed", False))
    state["closed_at"] = raw.get("closed_at")
    return state


def save_state(project_dir: Path, state: dict[str, Any]) -> Path:
    target_dir = Path(project_dir)
    target_dir.mkdir(parents=True, exist_ok=True)
    state_path = target_dir / STATE_FILENAME
    state_path.write_text(
        json.dumps(state, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return state_path


def _is_gate_passed(state: dict[str, Any], gate: str) -> bool:
    if gate == "closed":
        return bool(state.get("closed", False))
    return bool(state.get("checkpoints", {}).get(gate, {}).get("passed", False))


def pass_checkpoint(
    project_dir: Path,
    gate: str,
    *,
    note: str = "",
    force: bool = False,
) -> dict[str, Any]:
    if gate not in GATES:
        raise ValueError(f"未知检查点「{gate}」，仅支持：{', '.join(GATES)}")
    state = load_state(project_dir)
    prereq = GATE_PREREQ[gate]
    if prereq and not _is_gate_passed(state, prereq) and not force:
        raise ValueError(
            f"不能跳过前置阶段：必须先通过 {GATE_LABELS[prereq]}（--pass {prereq}），才能标记 {GATE_LABELS[gate]}"
        )

    now = _now_iso()
    if gate == "closed":
        state["closed"] = True
        state["closed_at"] = now
    else:
        state["checkpoints"][gate] = {"passed": True, "at": now, "note": note}
    save_state(project_dir, state)
    return state


def reset_checkpoint(project_dir: Path, gate: str) -> dict[str, Any]:
    if gate not in GATES:
        raise ValueError(f"未知检查点「{gate}」，仅支持：{', '.join(GATES)}")
    state = load_state(project_dir)
    idx = GATES.index(gate)
    for target in GATES[idx:]:
        if target == "closed":
            state["closed"] = False
            state["closed_at"] = None
        else:
            state["checkpoints"][target] = {"passed": False, "at": None, "note": ""}
    save_state(project_dir, state)
    return state


@dataclass(frozen=True)
class ProjectDirective:
    stage_code: str
    stage_num: int
    stage_title: str
    passed_gates: list[str] = field(default_factory=list)
    pending_items: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    next_action: str = ""
    forbidden: str = ""
    ready_for_gate: str | None = None


def _is_placeholder(value: Any) -> bool:
    if value is None:
        return True
    text = str(value).strip()
    return not text or text.startswith("待填写") or text == "{{项目名称}}"


def _load_config_safe(config_path: Path) -> tuple[dict[str, Any] | None, str | None]:
    if not config_path.is_file():
        return None, f"缺少 {config_path.name}"
    try:
        data = json.loads(config_path.read_text(encoding="utf-8-sig"))
    except (json.JSONDecodeError, OSError) as exc:
        return None, f"{config_path.name} 解析失败：{exc}"
    if not isinstance(data, dict):
        return None, f"{config_path.name} 必须为 JSON 对象"
    return data, None


def _find_reports(project_dir: Path) -> list[Path]:
    reports: list[Path] = []
    for ext in ("*.docx", "*.html"):
        reports.extend(sorted(project_dir.glob(ext)))
    return reports


def inspect_project(project_dir: Path, *, check_files: bool = True) -> ProjectDirective:
    root = Path(project_dir).resolve()
    if not root.is_dir():
        raise FileNotFoundError(f"项目目录不存在：{root}")

    state = load_state(root)
    passed_gates = [
        GATE_LABELS[g] for g in ("start", "execute", "close") if _is_gate_passed(state, g)
    ]
    if state.get("closed"):
        passed_gates.append(GATE_LABELS["closed"])

    cases_path = root / CASES_FILENAME
    config_path = root / "report_config.json"
    config, config_err = _load_config_safe(config_path)

    # Done
    if state.get("closed"):
        return ProjectDirective(
            stage_code="done",
            stage_num=4,
            stage_title="已闭环（Done）",
            passed_gates=passed_gates,
            pending_items=[],
            warnings=[],
            next_action="本项目已全部归档闭环，无需继续执行。",
            forbidden="如需开启新一轮回归测试，请运行 checkpoint --reset execute 或新建项目目录。",
            ready_for_gate=None,
        )

    # Stage 1: Plan
    if not _is_gate_passed(state, "start"):
        pending: list[str] = []
        if config_err:
            pending.append(config_err)
        elif config is not None:
            for key in ("product_name", "scope", "environment"):
                if _is_placeholder(config.get(key)):
                    pending.append(f"report_config.json 中 {key} 尚未填写")

        try:
            rows = load_cases(cases_path)
            if not rows:
                pending.append(f"{CASES_FILENAME} 没有用例行")
        except CaseTableError as exc:
            pending.append(str(exc))

        if pending:
            next_act = (
                "补齐需求理解、环境矩阵、report_config.json 基本字段及 02-测试用例.csv 后，"
                f"再运行 python workflow.py next \"{project_dir}\""
            )
            ready = None
        else:
            next_act = (
                "向用户展示范围、环境与用例清单（🔴 CP-Start），获确认后运行：\n"
                f"  python workflow.py checkpoint \"{project_dir}\" --pass start"
            )
            ready = "start"

        return ProjectDirective(
            stage_code="plan",
            stage_num=1,
            stage_title="Stage 1 / 4 — Plan（准备与用例设计）",
            passed_gates=passed_gates,
            pending_items=pending,
            warnings=[],
            next_action=next_act,
            forbidden="不要提前执行测试或生成测试报告（尚未通过 CP-Start）",
            ready_for_gate=ready,
        )

    # Stage 2: Execute
    if not _is_gate_passed(state, "execute"):
        pending = []
        warnings: list[str] = []
        try:
            rows = load_cases(cases_path)
            summary = summarize_file(cases_path, check_files=check_files)
            unexecuted = summary.counts.get("未执行", 0)
            if unexecuted > 0:
                pending.append(f"{CASES_FILENAME} 还有 {unexecuted} 条「未执行」用例")
            pending.extend(summary.gaps)

            missing_defects = [
                (r.get("ID") or "?").strip()
                for r in rows
                if normalize_status(r) == "失败" and not (r.get("缺陷ID") or "").strip()
            ]
            if missing_defects:
                warnings.append(
                    f"以下失败用例尚未关联缺陷ID：{', '.join(missing_defects)}"
                )
        except CaseTableError as exc:
            pending.append(str(exc))

        if pending:
            flag = " --check-files" if check_files else ""
            next_act = (
                "执行剩余用例并把真实证据放入 evidence/，完成后运行：\n"
                f"  python workflow.py summary \"{project_dir}\" --strict{flag}"
            )
            ready = None
        else:
            next_act = (
                "向用户汇报统计与缺陷清单（🔴 CP-Execute），获确认后运行：\n"
                f"  python workflow.py checkpoint \"{project_dir}\" --pass execute"
            )
            ready = "execute"

        return ProjectDirective(
            stage_code="execute",
            stage_num=2,
            stage_title="Stage 2 / 4 — Execute（执行、记录与缺陷追踪）",
            passed_gates=passed_gates,
            pending_items=pending,
            warnings=warnings,
            next_action=next_act,
            forbidden="不要提前生成测试报告（尚未通过 CP-Execute）",
            ready_for_gate=ready,
        )

    # Stage 3: Report
    if not _is_gate_passed(state, "close"):
        pending = []
        warnings = []
        if config_err:
            pending.append(config_err)
        elif config is not None:
            for key in ("product_name", "version", "report_date", "scope", "environment"):
                if _is_placeholder(config.get(key)):
                    pending.append(f"report_config.json 中 {key} 尚未填写")
            for key in ("features", "focuses", "conclusions"):
                if not config.get(key):
                    pending.append(f"report_config.json 中 {key} 列表为空")

        try:
            summary = summarize_file(cases_path, check_files=check_files)
            pending.extend(summary.gaps)
        except CaseTableError as exc:
            pending.append(str(exc))

        reports = _find_reports(root)
        if pending:
            next_act = (
                "先补齐上述 report_config.json 或证据缺口，再运行：\n"
                f"  python workflow.py report \"{project_dir}\" --format both --check-files"
            )
            ready = None
        elif not reports:
            next_act = (
                "运行出报告命令生成 .docx 与 .html 报告：\n"
                f"  python workflow.py report \"{project_dir}\" --format both --check-files"
            )
            ready = None
        else:
            report_names = ", ".join(p.name for p in reports)
            next_act = (
                f"已生成报告（{report_names}），请向用户展示审核要点（🔴 CP-Close），获确认后运行：\n"
                f"  python workflow.py checkpoint \"{project_dir}\" --pass close"
            )
            ready = "close"

        return ProjectDirective(
            stage_code="report",
            stage_num=3,
            stage_title="Stage 3 / 4 — Report（报告生成与验收）",
            passed_gates=passed_gates,
            pending_items=pending,
            warnings=warnings,
            next_action=next_act,
            forbidden="不要未经人工审核直接宣布项目闭环（尚未通过 CP-Close）",
            ready_for_gate=ready,
        )

    # Stage 4: Close
    warnings = []
    if config is not None:
        open_defects = [
            f"{d.get('id', '?')}({d.get('status', '待确认')})"
            for d in config.get("defects", []) or []
            if isinstance(d, dict) and str(d.get("status", "")).strip() not in ("已关闭", "已验证")
        ]
        if open_defects:
            warnings.append(f"仍有未关闭缺陷：{', '.join(open_defects)}（如需回归验证请先复测并更新状态）")

    return ProjectDirective(
        stage_code="close",
        stage_num=4,
        stage_title="Stage 4 / 4 — Close（回归验证与归档闭环）",
        passed_gates=passed_gates,
        pending_items=[],
        warnings=warnings,
        next_action=(
            "完成必要的缺陷复测、更新状态并归档全部交付物后，运行：\n"
            f"  python workflow.py checkpoint \"{project_dir}\" --pass closed"
        ),
        forbidden="回归验证若重跑了用例或改了缺陷状态，需重新生成报告并过 CP-Close",
        ready_for_gate="closed",
    )


def render_next(project_dir: Path, directive: ProjectDirective) -> str:
    lines = [
        f"项目：{Path(project_dir).name}",
        f"📍 当前阶段：{directive.stage_title}",
        f"✅ 已通过检查点：{' → '.join(directive.passed_gates) if directive.passed_gates else '无'}",
    ]
    if directive.pending_items:
        lines.append("📋 当前阻塞/待补齐：")
        lines.extend(f"  - {item}" for item in directive.pending_items)
    if directive.warnings:
        lines.append("⚠️ 提醒：")
        lines.extend(f"  - {item}" for item in directive.warnings)
    lines.append(f"👉 下一步只做：\n  {directive.next_action}")
    lines.append(f"⛔ 禁止：{directive.forbidden}")
    return "\n".join(lines)
