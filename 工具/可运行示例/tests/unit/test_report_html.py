"""单文件交互式 HTML 报告生成器（report_html.py）的单元测试。"""

import json
import sys
from pathlib import Path

import pytest

UTILS = Path(__file__).resolve().parents[2] / "utils"
sys.path.insert(0, str(UTILS))

from report_docx import EvidenceGateError  # noqa: E402
from report_html import generate_html  # noqa: E402


@pytest.fixture
def html_config(tmp_path):
    path = tmp_path / "report_config.json"
    path.write_text(
        json.dumps(
            {
                "product_name": "Demo <script>alert(1)</script>",
                "version": "v1.0.0",
                "report_date": "2026-12-14",
                "scope": "冒烟测试",
                "environment": "本地",
                "features": [{"title": "登录", "description": "支持账号密码登录"}],
                "focuses": ["登录主流程"],
                "defects": [
                    {"id": "BUG-001", "level": "L2", "title": "错误提示缺失", "status": "新建"}
                ],
                "conclusions": ["核心流程可测"],
                "suggestions": ["补充异常提示"],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    return path


def test_html报告同样受证据闸与真实文件校验拦截(tmp_path, html_config):
    cases = tmp_path / "02-测试用例.csv"
    cases.write_text(
        "ID,模块,功能点,优先级,状态,预期结果,实际结果,证据路径,缺陷ID\n"
        "TC-001,登录,正常登录,P0,通过,登录成功,登录成功,evidence/fake.png,\n",
        encoding="utf-8",
    )
    out = tmp_path / "report.html"

    with pytest.raises(EvidenceGateError, match="证据文件不存在"):
        generate_html(html_config, cases, out, check_files=True)
    assert not out.exists()


def test_html报告生成转义XSS并包含交互筛选(tmp_path, html_config):
    (tmp_path / "evidence").mkdir()
    (tmp_path / "evidence" / "ok.txt").write_text("ok", encoding="utf-8")
    cases = tmp_path / "02-测试用例.csv"
    cases.write_text(
        "ID,模块,功能点,优先级,状态,预期结果,实际结果,证据路径,缺陷ID\n"
        "TC-001,登录,正常登录,P0,通过,成功,成功,evidence/ok.txt,\n"
        "TC-002,登录,错误提示,P1,失败,提示错误,无提示,evidence/ok.txt,BUG-001\n",
        encoding="utf-8",
    )
    out = tmp_path / "report.html"
    summary = generate_html(html_config, cases, out, check_files=True)

    assert out.is_file()
    assert summary.rate == "50.0%"
    content = out.read_text(encoding="utf-8")
    assert "<script>alert(1)</script>" not in content
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in content
    assert "BUG-001" in content
    assert "TC-001" in content and "TC-002" in content
    assert "caseSearch" in content


def test_html显式放行缺口时渲染警示条(tmp_path, html_config):
    cases = tmp_path / "02-测试用例.csv"
    cases.write_text(
        "ID,状态,预期结果,实际结果,证据路径\n"
        "TC-001,通过,预期,,\n",
        encoding="utf-8",
    )
    out = tmp_path / "report.html"
    summary = generate_html(html_config, cases, out, allow_missing_evidence=True)
    assert out.is_file()
    assert len(summary.gaps) == 1
    assert "alert-banner" in out.read_text(encoding="utf-8")
