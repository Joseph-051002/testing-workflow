"""日志分析工具 —— 快速提取错误、统计频率、时间轴"""
import re
from collections import Counter
from pathlib import Path


class LogParser:
    """
    简易日志分析器。

    用法:
        parser = LogParser("app.log")
        print(parser.top_errors(10))
        print(parser.summary())
    """

    # 常见错误模式（预编译）
    _ERROR_PATTERNS = [
        re.compile(p, re.IGNORECASE)
        for p in [r"(ERROR|FATAL|CRITICAL|Exception|Traceback)",
                  r"(WARN|WARNING)",
                  r"\d{3,4}\s+(Internal Server Error|Service Unavailable)"]
    ]

    _LEVELS = ["ERROR", "WARN", "INFO", "DEBUG", "FATAL", "CRITICAL"]

    def __init__(self, filepath: str):
        self.filepath = Path(filepath)
        if not self.filepath.exists():
            raise FileNotFoundError(f"日志文件不存在: {filepath}")
        self.lines = self.filepath.read_text(encoding="utf-8", errors="ignore").splitlines()
        self._counts_cache = None  # 惰性计算

    def top_errors(self, n: int = 10) -> list[tuple[str, int]]:
        """返回出现频率最高的错误信息 Top-N"""
        counter = Counter()
        for line in self.lines:
            if any(p.search(line) for p in self._ERROR_PATTERNS):
                counter[line.strip()] += 1
        return counter.most_common(n)

    def filter_level(self, level: str):
        """按级别过滤日志行"""
        lu = level.upper()
        return [l for l in self.lines if lu in l.upper()]

    def count_by_level(self) -> dict:
        """统计各级别日志数量（单次遍历）"""
        if self._counts_cache is not None:
            return self._counts_cache
        counts = {lv: 0 for lv in self._LEVELS}
        for line in self.lines:
            upper = line.upper()
            for lv in self._LEVELS:
                if lv in upper:
                    counts[lv] += 1
        self._counts_cache = counts
        return counts

    def timeline(self, n: int = 20):
        """提取最后 n 行日志（用于近期诊断）"""
        return self.lines[-n:]

    def search(self, keyword: str):
        """搜索包含关键字的行"""
        return [l for l in self.lines if keyword.lower() in l.lower()]

    def summary(self) -> str:
        """生成日志摘要"""
        return (
            f"文件: {self.filepath}\n"
            f"总行数: {len(self.lines):,}\n"
            f"各级别: {self.count_by_level()}\n"
            f"Top-5 错误:\n" +
            "\n".join(f"  [{c}次] {msg[:100]}" for msg, c in self.top_errors(5))
        )


# ── 命令行用法 ─────────────────────────

if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("用法: python log_parser.py <日志文件路径>")
        sys.exit(1)

    parser = LogParser(sys.argv[1])
    print(parser.summary())
