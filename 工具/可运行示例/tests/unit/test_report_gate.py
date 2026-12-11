"""证据闸的测试 —— 覆盖「不许注水」在出报告路径上的强制落点。

这一组是本次修复的核心：生成器必须在缺证据时拒绝出报告。
没有它，evidence.py 的逻辑再对也证明不了 report_docx 真的调用了它。
"""

import json
import sys
from pathlib import Path

import pytest

UTILS = Path(__file__).resolve().parents[2] / "utils"
sys.path.insert(0, str(UTILS))

from evidence import CaseTableError  # noqa: E402
from report_docx import EvidenceGateError, generate  # noqa: E402

HEADER = "ID,状态,预期结果,实际结果,证据路径\n"


@pytest.fixture
def 配置(tmp_path):
    """最小可用报告配置 —— 刻意不填 summaries/stats 等字段。"""
    path = tmp_path / "report_config.json"
    path.write_text(
        json.dumps({
            "product_name": "示例产品",
            "version": "V1.0.0",
            "report_date": "2026.01.01",
            "scope": "冒烟",
            "environment": "本地",
            "features": [{"title": "登录", "description": "账号密码登录"}],
            "focuses": ["正常登录"],
            "conclusions": ["核心流程可用"],
        }, ensure_ascii=False),
        encoding="utf-8",
    )
    return path


def 用例表(tmp_path, body):
    path = tmp_path / "02-测试用例.csv"
    path.write_text(HEADER + body, encoding="utf-8")
    return path


def test_缺证据时拒绝生成报告(tmp_path, 配置):
    """核心断言：10 条全标通过但没证据，生成器必须拒绝。"""
    cases = 用例表(tmp_path, "".join(
        f"TC-{i:03d},通过,预期{ i},,\n" for i in range(1, 11)
    ))
    out = tmp_path / "报告.docx"
    with pytest.raises(EvidenceGateError, match="拒绝生成报告"):
        generate(配置, cases, out)
    assert not out.exists(), "被拦下时不得留下半成品报告"


def test_证据齐备时正常出报告(tmp_path, 配置):
    """反向断言：防止把正常用例也拒了。"""
    cases = 用例表(
        tmp_path,
        "TC-001,通过,登录成功,登录成功,evidence/01.png\n"
        "TC-002,失败,密码错误提示,无提示,evidence/02.png\n",
    )
    out = tmp_path / "报告.docx"
    summary = generate(配置, cases, out)
    assert out.exists()
    assert summary.rate == "50.0%"
    assert summary.gaps == []


def test_显式放行时出报告但如实标注(tmp_path, 配置):
    """放行不等于沉默：必须出报告且正文带证据缺口标注。"""
    pytest.importorskip("docx")
    cases = 用例表(tmp_path, "TC-001,通过,登录成功,,\n")
    out = tmp_path / "报告.docx"
    summary = generate(配置, cases, out, allow_missing_evidence=True)
    assert out.exists()
    assert len(summary.gaps) == 1


def test_非法状态时用例表错误优先于出报告(tmp_path, 配置):
    """状态写错时不该绕开证据闸出报告。"""
    cases = 用例表(tmp_path, "TC-001,PASS,预期,实际,证据\n")
    with pytest.raises(CaseTableError, match="未知用例状态"):
        generate(配置, cases, tmp_path / "报告.docx")


def test_配置字段未填时拒绝(tmp_path):
    """配置校验仍然有效，不因本次改动被绕过。"""
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({
        "product_name": "待填写", "version": "V1", "report_date": "2026.01.01",
        "scope": "s", "environment": "e",
        "features": [{"title": "t", "description": "d"}],
        "focuses": ["f"], "conclusions": ["c"],
    }, ensure_ascii=False), encoding="utf-8")
    cases = 用例表(tmp_path, "TC-001,通过,预期,实际,证据\n")
    with pytest.raises(ValueError, match="未填写"):
        generate(bad, cases, tmp_path / "报告.docx")


@pytest.mark.parametrize(("changes", "message"), [
    ({"environment": None}, "未填写：environment"),
    ({"product_name": "{{项目名称}}"}, "未填写：product_name"),
    ({"features": ["登录"]}, "格式不正确：features"),
    ({"focuses": "登录"}, "格式不正确：focuses"),
])
def test_配置格式错误时拒绝(tmp_path, 配置, changes, message):
    config = json.loads(配置.read_text(encoding="utf-8"))
    配置.write_text(json.dumps({**config, **changes}, ensure_ascii=False), encoding="utf-8")
    cases = 用例表(tmp_path, "TC-001,未执行,,,\n")
    output = tmp_path / "报告.docx"

    with pytest.raises(ValueError, match=message):
        generate(配置, cases, output)
    assert not output.exists()



def test_check_files_假证据路径在出报告时被拒绝(tmp_path, 配置):
    """开启 check_files 后，填了不存在的假证据路径也必须拦截。"""
    cases = 用例表(tmp_path, "TC-001,通过,登录成功,登录成功,evidence/fake.png\n")
    out = tmp_path / "报告.docx"
    with pytest.raises(EvidenceGateError, match="证据文件不存在"):
        generate(配置, cases, out, check_files=True)
    assert not out.exists()


def test_check_files_真实证据文件存在时允许出报告(tmp_path, 配置):
    pytest.importorskip("docx")
    (tmp_path / "evidence").mkdir()
    (tmp_path / "evidence" / "01.txt").write_text("ok", encoding="utf-8")
    cases = 用例表(tmp_path, "TC-001,通过,登录成功,登录成功,evidence/01.txt\n")
    out = tmp_path / "报告.docx"
    summary = generate(配置, cases, out, check_files=True)
    assert out.exists()
    assert summary.gaps == []
