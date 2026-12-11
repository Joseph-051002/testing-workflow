"""用例表证据与统计的唯一口径。

本模块只做一件事：读用例表、校验状态值合法性、算出五态统计与通过率、
列出证据缺口。`workflow.py` 与 `report_docx.py` 都从这里导入，
任何一方都不得再自行实现 `executed = 通过 + 失败`。

数据口径（与 `方法论/01-测试工作章程.md` 一致）：
  计划        = 用例表全部行
  已执行      = 通过 + 失败
  执行通过率  = 通过 ÷（通过 + 失败）；分母为 0 时为「不适用」，不写 100%
  阻塞 / 跳过 / 未执行 单列，不并入已执行
  证据        = 通过/失败 须齐备预期、实际、证据路径
              = 阻塞/跳过 须写明原因（预期、实际），不要求证据路径
              = 未执行    不要求填写

本模块不静默降级：表头缺列、表无数据行、状态值非法一律抛 CaseTableError，
不得退化成「0 条、0%」后继续出报告。

用法：
    from evidence import load_cases, summarize_rows, summarize_file

    rows = load_cases(cases_path)          # 读 + 校验
    summary = summarize_rows(rows)        # 统计 + 证据缺口
    summary.executed                      # 已执行条数
    summary.rate                          # 通过率字符串（分母为 0 时「不适用」）
    summary.gaps                          # 证据缺口描述列表
"""

from __future__ import annotations

import csv
import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

CASES_FILENAME = "02-测试用例.csv"

#: 用例状态只允许这五种，其余一律非法。
STATUSES = ("通过", "失败", "阻塞", "跳过", "未执行")

#: 缺其一即算证据不全。
EVIDENCE_FIELDS = ("预期结果", "实际结果", "证据路径")

#: 只有「通过」「失败」要齐备三项——这两态是你在对结果下断言，必须拿得出依据。
EVIDENCE_REQUIRED = ("通过", "失败")

#: 「阻塞」「跳过」不要求证据路径：没测成的用例本来就拿不出截图和日志。
#: 但必须写明原因（填在「实际结果」列），否则等于没交代就被放过。
#: 「未执行」不要求任何填写——还没轮到测。
REASON_REQUIRED = ("阻塞", "跳过")
REASON_FIELDS = ("预期结果", "实际结果")

#: 未填状态时的兜底值，与章程一致。
DEFAULT_STATUS = "未执行"


class CaseTableError(Exception):
    """用例表缺失、表头不符或状态值非法。"""


@dataclass(frozen=True)
class CaseSummary:
    """一份用例表的复算结果。字段与章程口径一一对应。"""

    planned: int
    executed: int
    counts: Counter[str] = field(default_factory=Counter)
    rate: str = "不适用"
    gaps: list[str] = field(default_factory=list)

    @property
    def has_gaps(self) -> bool:
        return bool(self.gaps)


def load_cases(cases_path: Path) -> list[dict[str, str]]:
    """读取并校验用例表，返回原始行。

    表头缺列、无数据行、状态值非法都会抛 `CaseTableError`。
    校验状态放在这里，保证后续任何统计都在合法输入上进行。
    """
    path = Path(cases_path)
    if not path.is_file():
        raise CaseTableError(f"未找到用例表：{path}")
    required = {"ID", "状态"} | set(EVIDENCE_FIELDS)
    rows = []
    try:
        with path.open(encoding="utf-8-sig", newline="") as source:
            reader = csv.DictReader(source, strict=True)
            header = reader.fieldnames
            if not header:
                raise CaseTableError(f"用例表没有表头：{path}")
            if len(set(header)) != len(header):
                raise CaseTableError(f"用例表存在重复列名：{path}")
            missing = required - set(header)
            if missing:
                raise CaseTableError(f"用例表缺少列：{'、'.join(sorted(missing))}")

            for row in reader:
                if None in row:
                    raise CaseTableError(f"用例表第 {reader.line_num} 行字段数超过表头，请检查逗号与引号")
                if any((value or "").strip() for value in row.values()):
                    rows.append(row)
    except (csv.Error, UnicodeError, OSError) as exc:
        raise CaseTableError(f"无法读取用例表 {path}：{exc}") from exc

    if not rows:
        raise CaseTableError(f"用例表没有数据行：{path}")

    validate_statuses(rows)
    return rows


def normalize_status(row: dict[str, str]) -> str:
    """取状态值，空值按「未执行」处理。"""
    return (row.get("状态") or "").strip() or DEFAULT_STATUS


def validate_statuses(rows: list[dict[str, str]]) -> None:
    """状态值必须落在 STATUSES 内，非法即报错退出。"""
    for row in rows:
        status = normalize_status(row)
        if status not in STATUSES:
            case_id = (row.get("ID") or "?").strip()
            raise CaseTableError(
                f"未知用例状态「{status}」（ID {case_id}）：只允许 {'、'.join(STATUSES)}"
            )


def tally(rows: list[dict[str, str]]) -> Counter[str]:
    """五态计数。假设调用前已通过 `validate_statuses`。"""
    counts: Counter[str] = Counter({name: 0 for name in STATUSES})
    for row in rows:
        counts[normalize_status(row)] += 1
    return counts


def required_fields(status: str) -> tuple[str, ...]:
    """该状态必须填写的列。

    通过 / 失败 → 预期 + 实际 + 证据路径
    阻塞 / 跳过 → 预期 + 实际（写明原因），不要证据路径
    未执行     → 什么都不要求
    """
    if status in EVIDENCE_REQUIRED:
        return EVIDENCE_FIELDS
    if status in REASON_REQUIRED:
        return REASON_FIELDS
    return ()


def split_evidence_paths(raw: str) -> list[str]:
    """拆分单格多路径（支持中英文分号），忽略空白片段。"""
    return [part.strip() for part in re.split(r"[;；]", raw or "") if part.strip()]


def audit_evidence(rows: list[dict[str, str]]) -> list[str]:
    """返回证据缺口描述。

    阻塞/跳过不因缺证据路径被判为缺口，但缺原因仍要报出来——
    没测成可以接受，不交代为什么不行。
    """
    gaps: list[str] = []
    for row in rows:
        status = normalize_status(row)
        required = required_fields(status)
        if not required:
            continue
        case_id = (row.get("ID") or "?").strip()
        blank = [f for f in required if not (row.get(f) or "").strip()]
        if blank:
            gaps.append(f"{case_id}（{status}）缺：{'、'.join(blank)}")
    return gaps


def audit_evidence_files(rows: list[dict[str, str]], base_dir: Path) -> list[str]:
    """校验通过/失败用例的证据路径对应的本地文件是否真实存在。"""
    gaps: list[str] = []
    root = Path(base_dir)
    for row in rows:
        status = normalize_status(row)
        if status not in EVIDENCE_REQUIRED:
            continue
        raw_paths = (row.get("证据路径") or "").strip()
        if not raw_paths:
            continue
        case_id = (row.get("ID") or "?").strip()
        for rel_or_abs in split_evidence_paths(raw_paths):
            candidate = Path(rel_or_abs)
            target = candidate if candidate.is_absolute() else (root / candidate)
            if not target.is_file():
                gaps.append(f"{case_id}（{status}）证据文件不存在：{rel_or_abs}")
    return gaps


def compute_rate(counts: Counter[str]) -> str:
    """执行通过率 = 通过 ÷（通过 + 失败）；分母为 0 时「不适用」。"""
    executed = counts["通过"] + counts["失败"]
    if executed == 0:
        return "不适用"
    return f"{counts['通过'] / executed * 100:.1f}%"


def summarize_rows(
    rows: list[dict[str, str]],
    *,
    base_dir: Path | None = None,
    check_files: bool = False,
) -> CaseSummary:
    """已校验的行 → 复算结果。"""
    validate_statuses(rows)
    counts = tally(rows)
    gaps = audit_evidence(rows)
    if check_files:
        if base_dir is None:
            raise ValueError("启用 check_files 时必须提供 base_dir")
        gaps.extend(audit_evidence_files(rows, base_dir))
    return CaseSummary(
        planned=len(rows),
        executed=counts["通过"] + counts["失败"],
        counts=counts,
        rate=compute_rate(counts),
        gaps=gaps,
    )


def summarize_file(cases_path: Path, *, check_files: bool = False) -> CaseSummary:
    """用例表文件 → 复算结果。这是调用方最常用的入口。"""
    path = Path(cases_path)
    return summarize_rows(
        load_cases(path),
        base_dir=path.resolve().parent,
        check_files=check_files,
    )
