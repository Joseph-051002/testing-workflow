"""Summarize errors without modifying the source log."""

import argparse
import collections
import re
from pathlib import Path


ERROR = re.compile(r"\b(ERROR|FATAL|CRITICAL|EXCEPTION|TRACEBACK|ANR)\b", re.I)
WARNING = re.compile(r"\b(WARN|WARNING)\b", re.I)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("path", type=Path)
    parser.add_argument("--top", type=int, default=10)
    args = parser.parse_args()
    if args.top < 1:
        parser.error("--top 必须大于零")
    if not args.path.is_file():
        parser.error("日志文件不存在")
    counts = collections.Counter()
    examples = collections.Counter()
    total = 0
    with args.path.open(encoding="utf-8", errors="replace") as source:
        for line in source:
            total += 1
            if ERROR.search(line):
                counts["error"] += 1
                examples[line.strip()[:240]] += 1
            elif WARNING.search(line):
                counts["warning"] += 1
    print(f"总行数：{total}；错误行：{counts['error']}；警告行：{counts['warning']}")
    for message, count in examples.most_common(args.top):
        print(f"{count} × {message}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
