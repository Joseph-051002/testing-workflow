"""测试工作流统一 CLI：建项（init）、统计与证据审计（summary）、出报告（report）。

统计口径与证据闸全部来自 `工具/可运行示例/utils/evidence.py` 和 `report_docx.py`，
本文件不自行实现第二套口径，避免多处口径分叉。

用法：
  python workflow.py init <项目目录> [--name <产品名>] [--test-type <测试类型>] [--force]
  python workflow.py summary <项目目录> [--strict] [--check-files]
  python workflow.py report <项目目录> [--output <报告.docx>] [--check-files] [--allow-missing-evidence]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
UTILS_DIR = ROOT_DIR / "工具" / "可运行示例" / "utils"
TEMPLATES_DIR = ROOT_DIR / "模板"

sys.path.insert(0, str(UTILS_DIR))

from evidence import (  # noqa: E402  需先补 sys.path
    CASES_FILENAME,
    STATUSES,
    CaseSummary,
    CaseTableError,
    summarize_file,
)
from report_docx import EvidenceGateError, generate  # noqa: E402

INIT_TEMPLATE_MAP: tuple[tuple[str, str], ...] = (
    ("00-测试章程.md", "00-测试章程.md"),
    ("01-功能树.md", "01-功能树.md"),
    ("02-测试用例.csv", "02-测试用例.csv"),
    ("03-执行记录.md", "03-执行记录.md"),
    ("04-缺陷记录.md", "04-缺陷记录.md"),
    ("report_config.example.json", "report_config.json"),
)


def configure_console_encoding() -> None:
    """Windows 控制台默认 GBK，直接打印符号与中文容易抛编码异常。"""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")


def render_summary(project_dir: Path, cases_path: Path, summary: CaseSummary) -> str:
    lines = [
        f"项目：{project_dir.name}",
        f"用例表：{cases_path}",
        "",
        "统计项        数量/比例",
        "-----------------------",
        f"计划          {summary.planned}",
        f"已执行        {summary.executed}",
    ]
    lines += [f"{name:<12}  {summary.counts[name]}" for name in STATUSES]
    lines += [f"执行通过率    {summary.rate}", ""]
    if summary.gaps:
        lines.append(f"⚠️ 缺口 {len(summary.gaps)} 处（通过/失败缺证据或文件缺失，阻塞/跳过缺原因）：")
        lines += [f"  - {gap}" for gap in summary.gaps]
    else:
        lines.append("✅ 未发现必填证据字段缺口。")
    return "\n".join(lines)


def init_project(
    project_dir: Path,
    *,
    product_name: str | None = None,
    test_type: str = "待填写",
    force: bool = False,
) -> Path:
    """在指定目录初始化一套空白测试交付骨架。"""
    target_dir = project_dir.resolve()
    name = (product_name or target_dir.name).strip() or target_dir.name

    existing = [
        dst_name
        for _, dst_name in INIT_TEMPLATE_MAP
        if (target_dir / dst_name).exists()
    ]
    if existing and not force:
        raise FileExistsError(
            f"目标目录已存在骨架文件（{', '.join(existing)}），如需覆盖请加 --force"
        )

    target_dir.mkdir(parents=True, exist_ok=True)
    (target_dir / "evidence").mkdir(exist_ok=True)

    for src_name, dst_name in INIT_TEMPLATE_MAP:
        src_path = TEMPLATES_DIR / src_name
        if not src_path.is_file():
            raise FileNotFoundError(f"缺少模板文件：{src_path}")
        content = src_path.read_text(encoding="utf-8")
        content = content.replace("{{项目名称}}", name).replace("{{测试类型}}", test_type)
        (target_dir / dst_name).write_text(content, encoding="utf-8")

    return target_dir


def handle_init(args: argparse.Namespace) -> int:
    try:
        target_dir = init_project(
            args.project_dir,
            product_name=args.name,
            test_type=args.test_type,
            force=args.force,
        )
    except (FileExistsError, FileNotFoundError, OSError) as exc:
        print(f"初始化失败：{exc}", file=sys.stderr)
        return 2

    print(f"✅ 已初始化测试项目：{target_dir}")
    print(f"   下一步：在 {target_dir / CASES_FILENAME} 记录用例，证据放入 {target_dir / 'evidence'}")
    return 0


def handle_summary(args: argparse.Namespace) -> int:
    project_dir = args.project_dir.resolve()
    cases_path = project_dir / CASES_FILENAME
    try:
        summary = summarize_file(cases_path, check_files=args.check_files)
        output = render_summary(project_dir, cases_path, summary)
    except CaseTableError as exc:
        print(f"无法统计：{exc}", file=sys.stderr)
        return 2

    print(output)
    if summary.has_gaps and args.strict:
        print("strict 模式：存在缺口，判定不通过。", file=sys.stderr)
        return 1
    return 0


def handle_report(args: argparse.Namespace) -> int:
    project_dir = args.project_dir.resolve()
    config_path = (args.config or (project_dir / "report_config.json")).resolve()
    cases_path = (args.cases or (project_dir / CASES_FILENAME)).resolve()
    output_path = (args.output or (project_dir / f"{project_dir.name}-测试报告.docx")).resolve()

    if not config_path.is_file() or not cases_path.is_file():
        print(f"配置文件与用例表必须存在：{config_path} / {cases_path}", file=sys.stderr)
        return 2
    if output_path.suffix.lower() != ".docx":
        print(f"输出文件须为 .docx：{output_path}", file=sys.stderr)
        return 2

    try:
        summary = generate(
            config_path,
            cases_path,
            output_path,
            allow_missing_evidence=args.allow_missing_evidence,
            check_files=args.check_files,
        )
    except ImportError as exc:
        print(f"需要 python-docx：{exc}", file=sys.stderr)
        return 2
    except EvidenceGateError as exc:
        print(f"证据闸拦截：{exc}", file=sys.stderr)
        return 3
    except CaseTableError as exc:
        print(f"用例表不合法：{exc}", file=sys.stderr)
        return 2
    except (ValueError, OSError) as exc:
        print(f"生成失败：{exc}", file=sys.stderr)
        return 2

    print(f"已生成：{output_path}；计划 {summary.planned}；执行通过率 {summary.rate}")
    if summary.has_gaps:
        print(
            f"注意：带 --allow-missing-evidence 放行了 {len(summary.gaps)} 处证据缺口，报告已标注。",
            file=sys.stderr,
        )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="测试工作流 CLI：项目初始化、用例统计复算、证据闸校验与 Word 报告生成"
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    init_parser = subparsers.add_parser("init", help="从模板初始化测试项目目录")
    init_parser.add_argument("project_dir", type=Path, help="目标项目目录（建议位于 work/ 下）")
    init_parser.add_argument("--name", help="产品/项目名称（默认取目录名）")
    init_parser.add_argument("--test-type", default="待填写", help="测试类型，如 API / Web / App / 综合")
    init_parser.add_argument("--force", action="store_true", help="允许覆盖已存在的骨架文件")
    init_parser.set_defaults(handler=handle_init)

    summary_parser = subparsers.add_parser("summary", help="从 02-测试用例.csv 复算执行统计与证据缺口")
    summary_parser.add_argument("project_dir", type=Path, help="包含 02-测试用例.csv 的项目目录")
    summary_parser.add_argument(
        "--strict",
        action="store_true",
        help="存在缺口时以退出码 1 退出（可用于把关）",
    )
    summary_parser.add_argument(
        "--check-files",
        action="store_true",
        help="校验通过/失败用例的证据路径对应的本地文件是否存在",
    )
    summary_parser.set_defaults(handler=handle_summary)

    report_parser = subparsers.add_parser("report", help="校验证据闸并生成 Word 测试报告")
    report_parser.add_argument("project_dir", type=Path, help="项目目录")
    report_parser.add_argument("--output", type=Path, help="输出 .docx 路径（默认在项目目录下生成）")
    report_parser.add_argument("--config", type=Path, help="报告配置 JSON（默认 <项目目录>/report_config.json）")
    report_parser.add_argument("--cases", type=Path, help="用例 CSV（默认 <项目目录>/02-测试用例.csv）")
    report_parser.add_argument(
        "--check-files",
        action="store_true",
        help="同时校验通过/失败用例的证据文件是否存在",
    )
    report_parser.add_argument(
        "--allow-missing-evidence",
        action="store_true",
        help="显式放行证据缺口并在正文标注（默认拒绝，退出码 3）",
    )
    report_parser.set_defaults(handler=handle_report)

    return parser


def main(argv: list[str] | None = None) -> int:
    configure_console_encoding()
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.handler(args))


if __name__ == "__main__":
    raise SystemExit(main())
