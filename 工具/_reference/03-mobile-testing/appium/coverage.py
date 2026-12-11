"""Compare candidate pages with dynamically visited page IDs."""

import argparse
import json
from pathlib import Path


def read_ids(path):
    return {line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip() and not line.lstrip().startswith("#")}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("candidates", type=Path)
    parser.add_argument("visited", type=Path)
    args = parser.parse_args()
    if not args.candidates.is_file() or not args.visited.is_file():
        parser.error("两个列表文件都必须存在")
    expected = read_ids(args.candidates)
    actual = read_ids(args.visited)
    covered = expected & actual
    print(json.dumps({"candidate_count": len(expected), "visited_count": len(actual),
                      "covered_count": len(covered),
                      "coverage": f"{len(covered) / len(expected) * 100:.1f}%" if expected else "不适用",
                      "unvisited": sorted(expected - actual),
                      "unexpected_visited": sorted(actual - expected)}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
