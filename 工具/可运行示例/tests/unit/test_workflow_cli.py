"""workflow.py 统一 CLI 的端到端测试（init / summary / report）。"""

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT_DIR = Path(__file__).resolve().parents[4]
WORKFLOW_PY = ROOT_DIR / "workflow.py"


def run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(WORKFLOW_PY), *args],
        cwd=ROOT_DIR,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


def test_init_生成骨架并防误覆盖(tmp_path):
    project_dir = tmp_path / "demo-proj"
    res = run_cli("init", str(project_dir), "--name", "演示项目", "--test-type", "API")
    assert res.returncode == 0, res.stderr
    assert (project_dir / "evidence").is_dir()
    assert (project_dir / "02-测试用例.csv").is_file()
    assert "演示项目" in (project_dir / "00-测试章程.md").read_text(encoding="utf-8")
    assert "API" in (project_dir / "00-测试章程.md").read_text(encoding="utf-8")

    config = json.loads((project_dir / "report_config.json").read_text(encoding="utf-8"))
    assert config["product_name"] == "演示项目"

    # 再次执行不加 --force 应拒绝覆盖
    blocked = run_cli("init", str(project_dir))
    assert blocked.returncode == 2

    forced = run_cli("init", str(project_dir), "--force")
    assert forced.returncode == 0


def test_summary_与_report_证据闸(tmp_path):
    pytest.importorskip("docx")
    project_dir = tmp_path / "gate-proj"
    assert run_cli("init", str(project_dir), "--name", "闸门测试").returncode == 0

    (project_dir / "report_config.json").write_text(
        json.dumps(
            {
                "product_name": "闸门测试",
                "version": "v1.0.0",
                "report_date": "2026-12-11",
                "scope": "冒烟",
                "environment": "本地",
                "features": [{"title": "健康检查", "description": "GET /health 返回 ok"}],
                "focuses": ["核心接口"],
                "conclusions": ["测试完成"],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    # 填写一个不存在的假路径：不加 --check-files 放行，加了 --check-files 拦截
    (project_dir / "02-测试用例.csv").write_text(
        "ID,状态,预期结果,实际结果,证据路径\n"
        "TC-001,通过,返回200,返回200,evidence/not-found.txt\n",
        encoding="utf-8",
    )

    strict_missing = run_cli("summary", str(project_dir), "--strict", "--check-files")
    assert strict_missing.returncode == 1
    assert "证据文件不存在" in strict_missing.stdout

    report_blocked = run_cli("report", str(project_dir), "--check-files")
    assert report_blocked.returncode == 3

    # 补齐真实证据文件后应全部通过并生成报告
    (project_dir / "evidence" / "ok.txt").write_text("HTTP 200", encoding="utf-8")
    (project_dir / "02-测试用例.csv").write_text(
        "ID,状态,预期结果,实际结果,证据路径\n"
        "TC-001,通过,返回200,返回200,evidence/ok.txt\n",
        encoding="utf-8",
    )

    strict_ok = run_cli("summary", str(project_dir), "--strict", "--check-files")
    assert strict_ok.returncode == 0

    out_docx = project_dir / "final.docx"
    report_ok = run_cli("report", str(project_dir), "--output", str(out_docx), "--check-files")
    assert report_ok.returncode == 0, report_ok.stderr
    assert out_docx.is_file()
