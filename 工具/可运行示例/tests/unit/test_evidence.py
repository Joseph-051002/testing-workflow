"""用例表证据与统计的单元测试 —— 覆盖出报告路径上的关键约束。

不需要 demo server、不需要设备，可在任意环境运行：
    python -m pytest tests/unit -q
"""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "utils"))

from evidence import (  # noqa: E402
    CaseTableError,
    audit_evidence,
    audit_evidence_files,
    compute_rate,
    load_cases,
    split_evidence_paths,
    summarize_file,
    summarize_rows,
)

HEADER = "ID,状态,预期结果,实际结果,证据路径\n"


def write_cases(tmp_path: Path, body: str) -> Path:
    path = tmp_path / "02-测试用例.csv"
    path.write_text(HEADER + body, encoding="utf-8")
    return path


def row(case_id="TC-001", status="通过", expect="", actual="", evidence=""):
    return f"{case_id},{status},{expect},{actual},{evidence}\n"


# ── 状态合法性 ────────────────────────────────────────────────

def test_全未执行时通过率为不适用(tmp_path):
    """全部未执行时不得报 100%，这是章程明令禁止的注水写法。"""
    path = write_cases(tmp_path, row("TC-001", "未执行") + row("TC-002", "未执行"))
    summary = summarize_file(path)
    assert summary.rate == "不适用"
    assert summary.executed == 0
    assert summary.planned == 2


def test_非法状态值直接报错(tmp_path):
    """状态写错必须在读表阶段炸掉，不能悄悄当成未执行。"""
    path = write_cases(tmp_path, row("TC-001", "PASS"))
    with pytest.raises(CaseTableError, match="未知用例状态"):
        load_cases(path)


def test_空状态按未执行处理(tmp_path):
    path = write_cases(tmp_path, row("TC-001", ""))
    summary = summarize_file(path)
    assert summary.counts["未执行"] == 1
    assert summary.rate == "不适用"


def test_缺列与空表均报错(tmp_path):
    """专治静默降级：表头不对或没数据行，不得退化成 0 条继续。"""
    bad_header = tmp_path / "bad.csv"
    bad_header.write_text("ID,状态\nTC-001,通过\n", encoding="utf-8")
    with pytest.raises(CaseTableError, match="缺少列"):
        load_cases(bad_header)

    with pytest.raises(CaseTableError, match="没有数据行"):
        load_cases(write_cases(tmp_path, ""))


def test_多余字段报错而引号内的逗号正常读取(tmp_path):
    cases = write_cases(tmp_path, 'TC-001,通过,"预期,含逗号",实际,evidence/01.png\n')
    assert load_cases(cases)[0]["预期结果"] == "预期,含逗号"

    cases = write_cases(tmp_path, "TC-001,通过,预期,含逗号,实际,evidence/01.png\n")
    with pytest.raises(CaseTableError, match="第 2 行字段数超过表头"):
        load_cases(cases)


def test_重复列名与错误编码均报错(tmp_path):
    path = tmp_path / "02-测试用例.csv"
    path.write_text(HEADER.rstrip("\n") + ",状态\n", encoding="utf-8")
    with pytest.raises(CaseTableError, match="重复列名"):
        load_cases(path)

    path.write_bytes(b"\xff")
    with pytest.raises(CaseTableError, match="无法读取用例表"):
        load_cases(path)


# ── 证据缺口 ──────────────────────────────────────────────────

def test_缺证据的通过被列为缺口(tmp_path):
    path = write_cases(tmp_path, row("TC-001", "通过", expect="登录成功"))
    gaps = audit_evidence(load_cases(path))
    assert len(gaps) == 1
    assert "TC-001" in gaps[0]
    assert "实际结果" in gaps[0] and "证据路径" in gaps[0]


def test_未执行条目不要求证据(tmp_path):
    """未执行本来就没结果，不该被判成缺口，否则会逼人编证据。"""
    path = write_cases(tmp_path, row("TC-001", "未执行"))
    assert audit_evidence(load_cases(path)) == []


def test_证据齐备时无缺口(tmp_path):
    path = write_cases(
        tmp_path,
        row("TC-001", "通过", "登录成功", "登录成功", "evidence/01.png"),
    )
    summary = summarize_file(path)
    assert summary.gaps == []
    assert summary.rate == "100.0%"


# ── 阻塞/跳过：要原因，不要证据 ────────────────────────────────

def test_阻塞不因缺证据路径被判缺口(tmp_path):
    """环境真挂了拿不出截图是正常的，不能因此逼人编造证据。"""
    path = write_cases(
        tmp_path, row("TC-001", "阻塞", "收到短信", "短信服务未就绪")
    )
    summary = summarize_file(path)
    assert summary.gaps == []
    assert summary.counts["阻塞"] == 1
    assert summary.executed == 0, "阻塞不计入已执行"
    assert summary.rate == "不适用"


def test_跳过同样不要求证据路径(tmp_path):
    path = write_cases(tmp_path, row("TC-001", "跳过", "导出报表", "本轮不在范围"))
    assert summarize_file(path).gaps == []


def test_阻塞必须写明原因(tmp_path):
    """没测成可以接受，不交代为什么不行。"""
    path = write_cases(tmp_path, row("TC-001", "阻塞", "收到短信"))
    gaps = summarize_file(path).gaps
    assert len(gaps) == 1
    assert "实际结果" in gaps[0]
    assert "证据路径" not in gaps[0], "阻塞不应被要求提供证据路径"


def test_阻塞场景可以正常出报告(tmp_path):
    """本次改动的回归护栏：全是阻塞时不应被证据闸拦下。"""
    pytest.importorskip("docx")
    report_dir = Path(__file__).resolve().parents[2] / "utils"
    sys.path.insert(0, str(report_dir))
    from report_docx import EvidenceGateError, generate

    cases = write_cases(tmp_path, "".join(
        row(f"TC-{i:03d}", "阻塞", "收到短信", "短信服务未就绪")
        for i in range(1, 6)
    ))
    config = tmp_path / "c.json"
    config.write_text(json.dumps({
        "product_name": "示例", "version": "V1", "report_date": "2026.01.01",
        "scope": "冒烟", "environment": "本地",
        "features": [{"title": "登录", "description": "d"}],
        "focuses": ["f"], "conclusions": ["环境阻塞，待复测"],
    }, ensure_ascii=False), encoding="utf-8")
    out = tmp_path / "r.docx"
    try:
        summary = generate(config, cases, out)
    except EvidenceGateError as exc:
        pytest.fail(f"全是阻塞的用例表不该被拦下：{exc}")
    assert out.exists()
    assert summary.rate == "不适用"


def test_通过仍严格要求证据(tmp_path):
    """放宽只针对阻塞/跳过，不能顺带把通过也放过去。"""
    path = write_cases(tmp_path, row("TC-001", "通过", "登录成功", "登录成功"))
    gaps = summarize_file(path).gaps
    assert len(gaps) == 1
    assert "证据路径" in gaps[0]


# ── 统计口径 ──────────────────────────────────────────────────

def test_通过率分母只算通过与失败(tmp_path):
    """阻塞、跳过、未执行都不并入分母，否则通过率会被稀释或注水。"""
    rows = [
        {"ID": "1", "状态": "通过", "预期结果": "a", "实际结果": "a", "证据路径": "e"},
        {"ID": "2", "状态": "失败", "预期结果": "a", "实际结果": "b", "证据路径": "e"},
        {"ID": "3", "状态": "阻塞"},
        {"ID": "4", "状态": "跳过"},
        {"ID": "5", "状态": "未执行"},
    ]
    summary = summarize_rows(rows)
    assert summary.planned == 5
    assert summary.executed == 2
    assert summary.rate == "50.0%"
    assert summary.counts["阻塞"] == 1 and summary.counts["跳过"] == 1


def test_compute_rate_零分母返回不适用():
    from collections import Counter

    assert compute_rate(Counter({"通过": 0, "失败": 0})) == "不适用"



# ── 证据文件真实性检查（--check-files）──────────────────────────

def test_split_evidence_paths_支持中英文分号与去空白():
    assert split_evidence_paths("evidence/a.png; evidence/b.txt；；") == [
        "evidence/a.png",
        "evidence/b.txt",
    ]


def test_check_files_存在时无缺口且不存在时拦截(tmp_path):
    (tmp_path / "evidence").mkdir()
    (tmp_path / "evidence" / "01.png").write_bytes(b"png")
    path = write_cases(
        tmp_path,
        row("TC-001", "通过", "正常", "正常", "evidence/01.png")
        + row("TC-002", "失败", "提示错误", "无提示", "evidence/missing.png"),
    )

    assert summarize_file(path, check_files=False).gaps == []
    summary = summarize_file(path, check_files=True)
    assert len(summary.gaps) == 1
    assert "TC-002" in summary.gaps[0]
    assert "证据文件不存在" in summary.gaps[0]


def test_check_files_阻塞与跳过不受影响(tmp_path):
    path = write_cases(
        tmp_path,
        row("TC-001", "阻塞", "收到短信", "服务不可用", "")
        + row("TC-002", "跳过", "导出", "不在本轮范围", ""),
    )
    assert summarize_file(path, check_files=True).gaps == []
    assert audit_evidence_files(load_cases(path), tmp_path) == []
