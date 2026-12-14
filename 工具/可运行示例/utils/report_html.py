"""Generate a self-contained, interactive single-file HTML test report.

统计口径与证据闸全部来自同目录的 `evidence.py` 和 `report_docx.py`，
不自行实现第二套逻辑。零第三方依赖，可在任意现代浏览器直接打开预览。
"""

from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

from evidence import (  # noqa: E402
    CaseSummary,
    CaseTableError,
    STATUSES,
    load_cases,
    normalize_status,
    summarize_file,
)
from report_docx import EvidenceGateError, evidence_note, validate_config  # noqa: E402

STATUS_BADGE = {
    "通过": "status-pass",
    "失败": "status-fail",
    "阻塞": "status-block",
    "跳过": "status-skip",
    "未执行": "status-todo",
}

LEVEL_BADGE = {
    "L1": "lvl-l1",
    "L2": "lvl-l2",
    "L3": "lvl-l3",
    "L4": "lvl-l4",
    "L5": "lvl-l5",
}


def _esc(value: Any) -> str:
    return html.escape(str(value if value is not None else ""), quote=True)


def _render_list_items(items: list[Any], empty_text: str) -> str:
    if not items:
        return f"<li class='muted'>{_esc(empty_text)}</li>"
    return "".join(f"<li>{_esc(item)}</li>" for item in items)


def _render_features(features: list[dict[str, Any]]) -> str:
    if not features:
        return "<p class='muted'>暂无已登记的功能特点。</p>"
    cards = []
    for item in features:
        title = _esc(item.get("title", "未命名功能"))
        desc = _esc(item.get("description", ""))
        cards.append(
            f"<div class='feature-card'><h4>{title}</h4><p>{desc}</p></div>"
        )
    return "".join(cards)


def _render_defects(defects: list[dict[str, Any]]) -> str:
    if not defects:
        return "<p class='muted'>本轮未记录缺陷。</p>"
    rows = []
    for item in defects:
        level = str(item.get("level", "待定")).strip()
        lvl_cls = LEVEL_BADGE.get(level, "lvl-l3")
        rows.append(
            "<tr>"
            f"<td><code>{_esc(item.get('id', '未编号'))}</code></td>"
            f"<td><span class='badge {lvl_cls}'>{_esc(level)}</span></td>"
            f"<td>{_esc(item.get('title', ''))}</td>"
            f"<td>{_esc(item.get('status', '待确认'))}</td>"
            "</tr>"
        )
    return (
        "<table class='data-table'><thead><tr>"
        "<th>缺陷编号</th><th>等级</th><th>问题描述</th><th>状态</th>"
        "</tr></thead><tbody>" + "".join(rows) + "</tbody></table>"
    )


def _render_cases(rows: list[dict[str, str]]) -> str:
    tr_list = []
    for row in rows:
        status = normalize_status(row)
        cls = STATUS_BADGE.get(status, "status-todo")
        case_id = _esc(row.get("ID", ""))
        module = _esc(row.get("模块", ""))
        func = _esc(row.get("功能点", ""))
        priority = _esc(row.get("优先级", ""))
        expect = _esc(row.get("预期结果", ""))
        actual = _esc(row.get("实际结果", ""))
        evidence = _esc(row.get("证据路径", ""))
        defect_id = _esc(row.get("缺陷ID", ""))
        search_blob = _esc(
            " ".join(
                [
                    row.get("ID", ""),
                    row.get("模块", ""),
                    row.get("功能点", ""),
                    row.get("实际结果", ""),
                    row.get("缺陷ID", ""),
                    status,
                ]
            ).lower()
        )
        tr_list.append(
            f"<tr class='case-row' data-status='{_esc(status)}' data-search='{search_blob}'>"
            f"<td><code>{case_id}</code></td>"
            f"<td>{module}</td>"
            f"<td>{func}</td>"
            f"<td>{priority}</td>"
            f"<td><span class='badge {cls}'>{_esc(status)}</span></td>"
            f"<td>{expect}</td>"
            f"<td>{actual}</td>"
            f"<td><code>{evidence or '-'}</code></td>"
            f"<td><code>{defect_id or '-'}</code></td>"
            "</tr>"
        )
    return "".join(tr_list)


def _build_html(
    config: dict[str, Any],
    rows: list[dict[str, str]],
    summary: CaseSummary,
    note: str,
) -> str:
    counts = summary.counts
    total = max(summary.planned, 1)
    seg_pass = counts["通过"] / total * 100
    seg_fail = counts["失败"] / total * 100
    seg_block = counts["阻塞"] / total * 100
    seg_skip = counts["跳过"] / total * 100
    seg_todo = counts["未执行"] / total * 100

    note_banner = (
        f"<div class='alert-banner'>{_esc(note)}</div>" if note else ""
    )
    suggestions = config.get("suggestions") or []
    suggestions_html = (
        f"<h3>建议</h3><ul>{_render_list_items(suggestions, '')}</ul>"
        if suggestions
        else ""
    )

    filter_buttons = ["<button class='filter-btn active' data-filter='ALL'>全部 ({})</button>".format(summary.planned)]
    for st in STATUSES:
        filter_buttons.append(
            f"<button class='filter-btn' data-filter='{_esc(st)}'>{_esc(st)} ({counts[st]})</button>"
        )

    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{_esc(config['product_name'])} — 测试报告</title>
  <style>
    :root {{
      --bg: #f8fafc; --card: #ffffff; --ink: #0f172a; --muted: #64748b;
      --line: #e2e8f0; --pass: #10b981; --fail: #ef4444; --block: #f59e0b;
      --skip: #6366f1; --todo: #94a3b8; --accent: #0284c7;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif;
      background: var(--bg); color: var(--ink); line-height: 1.6;
    }}
    .container {{ max-width: 1120px; margin: 0 auto; padding: 32px 20px 64px; }}
    .hero {{
      background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%);
      color: #f8fafc; border-radius: 16px; padding: 28px 32px; margin-bottom: 24px;
      box-shadow: 0 10px 30px rgba(15, 23, 42, 0.12);
    }}
    .hero h1 {{ margin: 0 0 12px; font-size: 26px; font-weight: 700; }}
    .meta-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 10px 20px; font-size: 14px; color: #cbd5e1; }}
    .meta-grid strong {{ color: #ffffff; }}
    .alert-banner {{
      background: #fef2f2; border: 1px solid #fecaca; color: #991b1b;
      border-radius: 12px; padding: 14px 18px; margin-bottom: 20px; font-weight: 600;
    }}
    .kpi-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(140px, 1fr)); gap: 12px; margin-bottom: 16px; }}
    .kpi {{
      background: var(--card); border: 1px solid var(--line); border-radius: 12px;
      padding: 16px; text-align: left;
    }}
    .kpi .label {{ font-size: 12px; color: var(--muted); text-transform: uppercase; letter-spacing: .04em; }}
    .kpi .val {{ font-size: 26px; font-weight: 700; margin-top: 4px; }}
    .kpi.rate .val {{ color: var(--accent); }}
    .kpi.pass .val {{ color: var(--pass); }}
    .kpi.fail .val {{ color: var(--fail); }}
    .kpi.block .val {{ color: var(--block); }}
    .dist-bar {{
      display: flex; height: 10px; border-radius: 999px; overflow: hidden;
      background: var(--line); margin-bottom: 24px;
    }}
    .section {{
      background: var(--card); border: 1px solid var(--line); border-radius: 14px;
      padding: 22px 24px; margin-bottom: 20px;
    }}
    .section h2 {{ margin: 0 0 14px; font-size: 18px; border-bottom: 1px solid var(--line); padding-bottom: 10px; }}
    .section h3 {{ margin: 16px 0 8px; font-size: 15px; }}
    .feature-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 12px; }}
    .feature-card {{ border: 1px solid var(--line); border-radius: 10px; padding: 14px 16px; background: #fcfcfd; }}
    .feature-card h4 {{ margin: 0 0 6px; font-size: 15px; }}
    .feature-card p {{ margin: 0; font-size: 14px; color: #334155; }}
    .toolbar {{ display: flex; flex-wrap: wrap; gap: 8px; align-items: center; justify-content: space-between; margin-bottom: 14px; }}
    .filters {{ display: flex; flex-wrap: wrap; gap: 6px; }}
    .filter-btn {{
      border: 1px solid var(--line); background: #fff; color: var(--ink);
      padding: 6px 12px; border-radius: 999px; cursor: pointer; font-size: 13px;
    }}
    .filter-btn.active {{ background: var(--ink); color: #fff; border-color: var(--ink); }}
    .search-box {{
      border: 1px solid var(--line); border-radius: 8px; padding: 7px 12px;
      font-size: 13px; min-width: 240px;
    }}
    .table-wrap {{ overflow-x: auto; }}
    .data-table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
    .data-table th, .data-table td {{
      border-bottom: 1px solid var(--line); padding: 10px 10px; text-align: left; vertical-align: top;
    }}
    .data-table th {{ background: #f8fafc; font-weight: 600; color: #334155; white-space: nowrap; }}
    .badge {{
      display: inline-block; padding: 2px 9px; border-radius: 999px; font-size: 12px; font-weight: 600; white-space: nowrap;
    }}
    .status-pass {{ background: #dcfce7; color: #166534; }}
    .status-fail {{ background: #fee2e2; color: #991b1b; }}
    .status-block {{ background: #fef3c7; color: #92400e; }}
    .status-skip {{ background: #e0e7ff; color: #3730a3; }}
    .status-todo {{ background: #f1f5f9; color: #475569; }}
    .lvl-l1 {{ background: #991b1b; color: #fff; }}
    .lvl-l2 {{ background: #fee2e2; color: #991b1b; }}
    .lvl-l3 {{ background: #fef3c7; color: #92400e; }}
    .lvl-l4, .lvl-l5 {{ background: #f1f5f9; color: #475569; }}
    code {{ background: #f1f5f9; padding: 1px 5px; border-radius: 4px; font-size: 12px; word-break: break-all; }}
    .muted {{ color: var(--muted); }}
    .footer {{ text-align: center; color: var(--muted); font-size: 12px; margin-top: 24px; }}
  </style>
</head>
<body>
  <div class="container">
    <header class="hero">
      <h1>{_esc(config['product_name'])} — 功能特点与测试重点报告</h1>
      <div class="meta-grid">
        <div><strong>版本：</strong>{_esc(config['version'])}</div>
        <div><strong>日期：</strong>{_esc(config['report_date'])}</div>
        <div><strong>测试范围：</strong>{_esc(config['scope'])}</div>
        <div><strong>环境：</strong>{_esc(config['environment'])}</div>
      </div>
    </header>

    {note_banner}

    <section class="kpi-grid">
      <div class="kpi rate"><div class="label">执行通过率</div><div class="val">{_esc(summary.rate)}</div></div>
      <div class="kpi"><div class="label">计划 / 已执行</div><div class="val">{summary.planned} / {summary.executed}</div></div>
      <div class="kpi pass"><div class="label">通过</div><div class="val">{counts['通过']}</div></div>
      <div class="kpi fail"><div class="label">失败</div><div class="val">{counts['失败']}</div></div>
      <div class="kpi block"><div class="label">阻塞</div><div class="val">{counts['阻塞']}</div></div>
      <div class="kpi"><div class="label">跳过 / 未执行</div><div class="val">{counts['跳过']} / {counts['未执行']}</div></div>
    </section>

    <div class="dist-bar" title="通过 / 失败 / 阻塞 / 跳过 / 未执行 占比">
      <div style="width:{seg_pass:.2f}%;background:var(--pass)"></div>
      <div style="width:{seg_fail:.2f}%;background:var(--fail)"></div>
      <div style="width:{seg_block:.2f}%;background:var(--block)"></div>
      <div style="width:{seg_skip:.2f}%;background:var(--skip)"></div>
      <div style="width:{seg_todo:.2f}%;background:var(--todo)"></div>
    </div>

    <section class="section">
      <h2>一、产品功能特点</h2>
      <div class="feature-grid">{_render_features(config.get('features', []))}</div>
    </section>

    <section class="section">
      <h2>二、测试重点</h2>
      <ul>{_render_list_items(config.get('focuses', []), '暂无')}</ul>
    </section>

    <section class="section">
      <h2>三、缺陷清单</h2>
      {_render_defects(config.get('defects', []) or [])}
    </section>

    <section class="section">
      <h2>四、测试用例明细（唯一事实源：02-测试用例.csv）</h2>
      <div class="toolbar">
        <div class="filters">{"".join(filter_buttons)}</div>
        <input id="caseSearch" class="search-box" type="search" placeholder="搜索 ID / 模块 / 功能点 / 缺陷...">
      </div>
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>ID</th><th>模块</th><th>功能点</th><th>优先级</th>
              <th>状态</th><th>预期结果</th><th>实际结果</th><th>证据路径</th><th>缺陷ID</th>
            </tr>
          </thead>
          <tbody id="caseBody">{_render_cases(rows)}</tbody>
        </table>
      </div>
    </section>

    <section class="section">
      <h2>五、测试结论与建议</h2>
      <ul>{_render_list_items(config.get('conclusions', []), '暂无')}</ul>
      {suggestions_html}
    </section>

    <footer class="footer">
      Generated by Testing Workflow Evidence Gate · 通过率 = 通过 ÷（通过 + 失败），分母为 0 记为「不适用」
    </footer>
  </div>

  <script>
    (function () {{
      var activeFilter = "ALL";
      var buttons = document.querySelectorAll(".filter-btn");
      var searchInput = document.getElementById("caseSearch");
      var rows = document.querySelectorAll("#caseBody .case-row");

      function applyFilters() {{
        var q = (searchInput.value || "").trim().toLowerCase();
        rows.forEach(function (row) {{
          var statusOk = activeFilter === "ALL" || row.dataset.status === activeFilter;
          var textOk = !q || (row.dataset.search || "").indexOf(q) !== -1;
          row.style.display = (statusOk && textOk) ? "" : "none";
        }});
      }}

      buttons.forEach(function (btn) {{
        btn.addEventListener("click", function () {{
          buttons.forEach(function (b) {{ b.classList.remove("active"); }});
          btn.classList.add("active");
          activeFilter = btn.dataset.filter;
          applyFilters();
        }});
      }});
      searchInput.addEventListener("input", applyFilters);
    }})();
  </script>
</body>
</html>
"""


def generate_html(
    config_path: Path,
    cases_path: Path,
    output_path: Path,
    *,
    allow_missing_evidence: bool = False,
    check_files: bool = False,
) -> CaseSummary:
    config = json.loads(Path(config_path).read_text(encoding="utf-8-sig"))
    validate_config(config)

    rows = load_cases(cases_path)
    summary = summarize_file(cases_path, check_files=check_files)
    note = evidence_note(summary, allow_missing=allow_missing_evidence)

    rendered = _build_html(config, rows, summary, note)
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(rendered, encoding="utf-8")
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(
        description="从报告配置 + 用例表生成单文件交互式 HTML 测试报告。"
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
    if args.output.suffix.lower() != ".html":
        parser.error("输出文件须为 .html")
    try:
        summary = generate_html(
            args.config,
            args.cases,
            args.output,
            allow_missing_evidence=args.allow_missing_evidence,
            check_files=args.check_files,
        )
    except EvidenceGateError as exc:
        parser.exit(3, f"证据闸拦截：{exc}\n")
    except CaseTableError as exc:
        parser.exit(2, f"用例表不合法：{exc}\n")
    except (ValueError, OSError) as exc:
        parser.exit(2, f"生成失败：{exc}\n")

    print(f"已生成：{args.output}；计划 {summary.planned}；执行通过率 {summary.rate}")
    if summary.has_gaps:
        print(
            f"注意：带 --allow-missing-evidence 放行了 {len(summary.gaps)} 处证据缺口，报告已标注。",
            file=sys.stderr,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
