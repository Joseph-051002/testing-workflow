"""外置防失忆状态机（state.py）的单元测试。"""

import json
import sys
from pathlib import Path

import pytest

UTILS = Path(__file__).resolve().parents[2] / "utils"
sys.path.insert(0, str(UTILS))

from state import (  # noqa: E402
    inspect_project,
    load_state,
    pass_checkpoint,
    render_next,
    reset_checkpoint,
)


def _setup_minimal_project(tmp_path: Path) -> Path:
    (tmp_path / "evidence").mkdir()
    (tmp_path / "report_config.json").write_text(
        json.dumps(
            {
                "product_name": "测试系统",
                "version": "v1.0.0",
                "report_date": "2026-12-14",
                "scope": "接口冒烟",
                "environment": "本地",
                "features": [{"title": "健康检查", "description": "GET /health"}],
                "focuses": ["核心接口"],
                "conclusions": ["测试完成"],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    (tmp_path / "02-测试用例.csv").write_text(
        "ID,状态,预期结果,实际结果,证据路径,缺陷ID\n"
        "TC-001,未执行,返回200,,,\n",
        encoding="utf-8",
    )
    return tmp_path


def test_缺state文件时自动按Stage1恢复(tmp_path):
    proj = _setup_minimal_project(tmp_path)
    assert load_state(proj)["closed"] is False
    directive = inspect_project(proj)
    assert directive.stage_code == "plan"
    assert directive.ready_for_gate == "start"
    assert "CP-Start" in render_next(proj, directive)


def test_必须按顺序推进检查点除非显式force(tmp_path):
    proj = _setup_minimal_project(tmp_path)
    with pytest.raises(ValueError, match="不能跳过前置阶段"):
        pass_checkpoint(proj, "execute")

    pass_checkpoint(proj, "execute", force=True)
    assert load_state(proj)["checkpoints"]["execute"]["passed"] is True


def test_四阶段全流转与重置级联(tmp_path):
    proj = _setup_minimal_project(tmp_path)

    # Stage 1 -> pass start
    assert inspect_project(proj).stage_code == "plan"
    pass_checkpoint(proj, "start")

    # Stage 2: 还有未执行用例时不得 ready_for_gate
    d2 = inspect_project(proj)
    assert d2.stage_code == "execute"
    assert d2.ready_for_gate is None
    assert "未执行" in d2.pending_items[0]

    # 写一个失败用例但故意不填缺陷ID + 真实证据文件
    (proj / "evidence" / "01.txt").write_text("HTTP 500", encoding="utf-8")
    (proj / "02-测试用例.csv").write_text(
        "ID,状态,预期结果,实际结果,证据路径,缺陷ID\n"
        "TC-001,失败,返回200,返回500,evidence/01.txt,\n",
        encoding="utf-8",
    )
    d2_ready = inspect_project(proj)
    assert d2_ready.ready_for_gate == "execute"
    assert any("尚未关联缺陷ID" in w for w in d2_ready.warnings)
    pass_checkpoint(proj, "execute")

    # Stage 3: 未出报告前提示生成报告
    d3 = inspect_project(proj)
    assert d3.stage_code == "report"
    assert d3.ready_for_gate is None
    assert "report" in d3.next_action

    # 放入报告文件后进入 CP-Close 准备态
    (proj / "测试报告.html").write_text("<html></html>", encoding="utf-8")
    d3_ready = inspect_project(proj)
    assert d3_ready.ready_for_gate == "close"
    pass_checkpoint(proj, "close")

    # Stage 4 -> Done
    d4 = inspect_project(proj)
    assert d4.stage_code == "close"
    pass_checkpoint(proj, "closed")
    assert inspect_project(proj).stage_code == "done"

    # 重置 execute 会连带重置 close 和 closed
    reset_checkpoint(proj, "execute")
    state = load_state(proj)
    assert state["checkpoints"]["start"]["passed"] is True
    assert state["checkpoints"]["execute"]["passed"] is False
    assert state["checkpoints"]["close"]["passed"] is False
    assert state["closed"] is False
