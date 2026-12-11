"""Generate an evidence-oriented feature and test-focus report from JSON + cases CSV.

统计口径与证据判定全部来自同目录的 `evidence.py`，本文件不自行实现。
生成前按用例状态检查必填字段。通过/失败须有预期、实际及证据路径，
阻塞/跳过须有预期和实际原因，未执行条目无证据要求。
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from evidence import CaseTableError, CaseSummary, STATUSES, summarize_file  # noqa: E402


class EvidenceGateError(Exception):
    """用例缺少当前状态要求的证据字段。"""


def evidence_note(summary: CaseSummary, *, allow_missing: bool) -> str:
    """根据用例表的证据校验结果决定是否生成报告。

    这是整套工作流的核心约束在出报告路径上的强制落点：
    「PASS 不算通过、没证据不算通过」不能只是文档里的口号。

    无缺口返回空串；显式放行时返回如实标注，不允许悄悄出干净报告。
    """
    if not summary.has_gaps:
        return ""
    detail = "\n".join(f"  - {gap}" for gap in summary.gaps)
    if not allow_missing:
        raise EvidenceGateError(
            f"证据缺口 {len(summary.gaps)} 处，拒绝生成报告：\n{detail}\n"
            "请先按缺口清单补齐对应字段；确需放行请加 "
            "--allow-missing-evidence（报告将标注证据不全）。"
        )
    return f"⚠️ 本报告存在 {len(summary.gaps)} 处证据缺口：" + "；".join(summary.gaps)


def validate_config(config):
    if not isinstance(config, dict):
        raise ValueError("报告配置须为 JSON 对象")
    for key in ("product_name", "version", "report_date", "scope", "environment"):
        value = config.get(key)
        text = str(value).strip() if value is not None else ""
        if not text or text.startswith("待填写") or text == "{{项目名称}}":
            raise ValueError(f"报告配置字段未填写：{key}")
    for key, item_type in (("features", dict), ("focuses", str), ("conclusions", str),
                           ("defects", dict), ("suggestions", str)):
        items = config.get(key)
        optional = key in ("defects", "suggestions")
        if optional and items is None:
            continue
        if not optional and (items is None or items == []):
            raise ValueError(f"报告配置列表不能为空：{key}")
        if not isinstance(items, list) or any(not isinstance(item, item_type) for item in items):
            raise ValueError(f"报告配置列表格式不正确：{key}")


def generate(config_path, cases_path, output_path, *, allow_missing_evidence=False, check_files=False):
    # utf-8-sig 兼容带 BOM 的 JSON 配置。
    config = json.loads(config_path.read_text(encoding="utf-8-sig"))
    validate_config(config)

    summary = summarize_file(cases_path, check_files=check_files)
    note = evidence_note(summary, allow_missing=allow_missing_evidence)

    from docx import Document
    from docx.shared import Inches

    counts = summary.counts
    executed = summary.executed
    rate = summary.rate
    doc = Document()
    doc.add_heading(f"{config['product_name']} 功能特点与测试重点报告", 0)
    for label, value in (("版本", config["version"]), ("日期", config["report_date"]),
                         ("范围", config["scope"]), ("环境", config["environment"])):
        doc.add_paragraph(f"{label}：{value}")
    if note:
        doc.add_paragraph(note)
    doc.add_heading("一、产品功能特点", 1)
    for item in config.get("features", []):
        doc.add_heading(str(item.get("title", "未命名功能")), 2)
        doc.add_paragraph(str(item.get("description", "")))
        image = item.get("image")
        if image:
            if not isinstance(image, str):
                raise ValueError("功能配图路径须为字符串")
            image_path = (config_path.parent / image).resolve()
            if not image_path.is_file():
                raise FileNotFoundError(f"配图不存在：{image_path}")
            doc.add_picture(str(image_path), width=Inches(5.5))
    doc.add_heading("二、测试重点", 1)
    for item in config.get("focuses", []):
        doc.add_paragraph(str(item), style="List Bullet")
    doc.add_heading("三、测试结果摘要", 1)
    table = doc.add_table(rows=1, cols=2)
    table.style = "Table Grid"
    table.rows[0].cells[0].text = "统计项"
    table.rows[0].cells[1].text = "数量/比例"
    stats = [("计划", summary.planned), ("已执行", executed),
             *((name, counts[name]) for name in STATUSES), ("执行通过率", rate)]
    for label, value in stats:
        cells = table.add_row().cells
        cells[0].text = label
        cells[1].text = str(value)
    defects = config.get("defects", [])
    if defects:
        doc.add_heading("缺陷清单", 2)
        for item in defects:
            doc.add_paragraph(f"{item.get('id', '未编号')} [{item.get('level', '待定')}] {item.get('title', '')} — {item.get('status', '待确认')}")
    doc.add_heading("四、测试结论与建议", 1)
    for item in config.get("conclusions", []):
        doc.add_paragraph(str(item))
    if config.get("suggestions"):
        doc.add_heading("建议", 2)
        for item in config["suggestions"]:
            doc.add_paragraph(str(item), style="List Bullet")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(output_path)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(
        description="从报告配置 + 用例表生成《功能特点与测试重点报告》。"
                    "缺少当前状态必填字段的用例会触发证据检查。"
    )
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--cases", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--check-files",
        action="store_true",
        help="同时校验通过/失败用例的证据路径文件是否真实存在",
    )
    parser.add_argument(
        "--allow-missing-evidence",
        action="store_true",
        help="显式放行证据缺口；报告正文会标注证据不全（默认拒绝）",
    )
    args = parser.parse_args()
    if not args.config.is_file() or not args.cases.is_file():
        parser.error("配置文件与用例表必须存在")
    if args.output.suffix.lower() != ".docx":
        parser.error("输出文件须为 .docx")
    try:
        summary = generate(
            args.config,
            args.cases,
            args.output,
            allow_missing_evidence=args.allow_missing_evidence,
            check_files=args.check_files,
        )
    except ImportError as exc:
        parser.error(f"需要 python-docx：{exc}")
    except EvidenceGateError as exc:
        parser.exit(3, f"证据闸拦截：{exc}\n")
    except CaseTableError as exc:
        parser.exit(2, f"用例表不合法：{exc}\n")
    except (ValueError, OSError) as exc:
        parser.exit(2, f"生成失败：{exc}\n")
    print(f"已生成：{args.output}；计划 {summary.planned}；执行通过率 {summary.rate}")
    if summary.has_gaps:
        print(f"注意：带 --allow-missing-evidence 放行了 {len(summary.gaps)} 处证据缺口，"
              f"报告已标注。", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
