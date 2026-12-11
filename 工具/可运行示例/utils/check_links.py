"""检查仓库内全部 Markdown 文件的本地相对路径链接，避免目录调整后遗留断链。

用法：
  python 工具/可运行示例/utils/check_links.py [仓库根目录]
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from urllib.parse import unquote

SKIP_DIRS = {".git", "node_modules", "work", "__pycache__", ".pytest_cache", ".venv", "venv"}
PLACEHOLDER_TARGETS = {"screenshots/xx.png"}
LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
FENCE_RE = re.compile(r"```.*?```", re.DOTALL)
INLINE_CODE_RE = re.compile(r"`[^`\n]+`")


def configure_console_encoding() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")


def strip_code(text: str) -> str:
    """保留行号结构的前提下遮蔽代码块与行内代码中的示例链接。"""
    def blank_lines(match: re.Match[str]) -> str:
        return "\n" * match.group(0).count("\n")

    cleaned = FENCE_RE.sub(blank_lines, text)
    return INLINE_CODE_RE.sub("", cleaned)


def is_external_or_anchor(target: str) -> bool:
    lower = target.lower()
    return (
        lower.startswith(("http://", "https://", "mailto:", "tel:", "#"))
        or target.startswith("<")
        or "{{" in target
    )


def find_broken_links(root: Path) -> list[str]:
    broken: list[str] = []
    for md_path in sorted(root.rglob("*.md")):
        rel_parts = set(md_path.relative_to(root).parts)
        if rel_parts & SKIP_DIRS:
            continue

        raw_text = md_path.read_text(encoding="utf-8")
        cleaned = strip_code(raw_text)
        for line_no, line in enumerate(cleaned.splitlines(), start=1):
            for match in LINK_RE.finditer(line):
                target = match.group(1).strip()
                if not target or is_external_or_anchor(target):
                    continue
                path_part = unquote(target.split("#", 1)[0].split("?", 1)[0])
                if not path_part or path_part in PLACEHOLDER_TARGETS:
                    continue
                resolved = (md_path.parent / path_part).resolve()
                if not resolved.exists():
                    rel_md = md_path.relative_to(root).as_posix()
                    broken.append(f"{rel_md}:{line_no} -> {target}")
    return broken


def main() -> int:
    configure_console_encoding()
    parser = argparse.ArgumentParser(description="校验 Markdown 本地相对链接是否存在断链")
    parser.add_argument(
        "root",
        nargs="?",
        type=Path,
        default=Path(__file__).resolve().parents[3],
        help="待扫描的仓库根目录（默认为当前仓库根目录）",
    )
    args = parser.parse_args()
    root = args.root.resolve()
    broken = find_broken_links(root)
    if broken:
        print(f"❌ 发现 {len(broken)} 处本地断链：", file=sys.stderr)
        for item in broken:
            print(f"  - {item}", file=sys.stderr)
        return 1
    print("✅ Markdown 本地链接检查通过（0 条断链）。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
