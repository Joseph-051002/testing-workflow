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



def test_next_checkpoint_与_双格式报告流转(tmp_path):
    pytest.importorskip("docx")
    project_dir = tmp_path / "v2-proj"
    assert run_cli("init", str(project_dir), "--name", "V2演示", "--test-type", "Web").returncode == 0
    assert (project_dir / "state.json").is_file()

    (project_dir / "report_config.json").write_text(
        json.dumps(
            {
                "product_name": "V2演示",
                "version": "v2.0.0",
                "report_date": "2026-12-14",
                "scope": "Web 冒烟",
                "environment": "Chrome",
                "features": [{"title": "表单", "description": "提交校验"}],
                "focuses": ["表单提交"],
                "conclusions": ["验证完成"],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    # 1. Stage 1 next -> ready for CP-Start
    n1 = run_cli("next", str(project_dir))
    assert n1.returncode == 0
    assert "Stage 1 / 4" in n1.stdout
    assert "CP-Start" in n1.stdout

    # 尚未通过 start 时不能直接 pass execute
    bad_cp = run_cli("checkpoint", str(project_dir), "--pass", "execute")
    assert bad_cp.returncode == 2

    assert run_cli("checkpoint", str(project_dir), "--pass", "start", "--note", "范围确认").returncode == 0

    # 2. Stage 2: 补全真实证据与用例
    (project_dir / "evidence" / "web.txt").write_text("PASS", encoding="utf-8")
    (project_dir / "02-测试用例.csv").write_text(
        "ID,状态,预期结果,实际结果,证据路径\n"
        "TC-001,通过,显示你好,显示你好,evidence/web.txt\n",
        encoding="utf-8",
    )
    n2 = run_cli("next", str(project_dir))
    assert "Stage 2 / 4" in n2.stdout
    assert "CP-Execute" in n2.stdout
    assert run_cli("checkpoint", str(project_dir), "--pass", "execute").returncode == 0

    # 3. Stage 3: 生成双格式报告（docx + html）
    out_base = project_dir / "v2-report"
    rep = run_cli("report", str(project_dir), "--format", "both", "--output", str(out_base), "--check-files")
    assert rep.returncode == 0, rep.stderr
    assert (project_dir / "v2-report.docx").is_file()
    assert (project_dir / "v2-report.html").is_file()

    n3 = run_cli("next", str(project_dir))
    assert "Stage 3 / 4" in n3.stdout
    assert "CP-Close" in n3.stdout
    assert run_cli("checkpoint", str(project_dir), "--pass", "close").returncode == 0

    # 4. Stage 4 -> Done
    assert run_cli("checkpoint", str(project_dir), "--pass", "closed").returncode == 0
    n_done = run_cli("next", str(project_dir))
    assert "已闭环" in n_done.stdout
