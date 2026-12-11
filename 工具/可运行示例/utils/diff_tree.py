"""Compare two unpacked builds without copying their contents."""

import argparse
import hashlib
import json
import re
from pathlib import Path


ROUTE = re.compile(r"pages/[A-Za-z0-9_/-]+")


def inventory(root):
    files = {}
    routes = set()
    for path in root.rglob("*"):
        if not path.is_file() or path.is_symlink():
            continue
        relative = path.relative_to(root).as_posix()
        digest = hashlib.sha256()
        with path.open("rb") as source:
            for chunk in iter(lambda: source.read(1024 * 1024), b""):
                digest.update(chunk)
        files[relative] = digest.hexdigest()
        if path.name in {"app-service.js", "app-config-service.js", "pages.json"}:
            routes.update(ROUTE.findall(path.read_text(encoding="utf-8", errors="ignore")))
    return files, routes


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("old", type=Path)
    parser.add_argument("new", type=Path)
    args = parser.parse_args()
    if not args.old.is_dir() or not args.new.is_dir():
        parser.error("两个参数都必须是现有目录")
    old, old_routes = inventory(args.old)
    new, new_routes = inventory(args.new)
    result = {"added_files": sorted(new.keys() - old.keys()),
              "removed_files": sorted(old.keys() - new.keys()),
              "changed_files": sorted(name for name in old.keys() & new.keys() if old[name] != new[name]),
              "candidate_new_routes": sorted(new_routes - old_routes),
              "candidate_removed_routes": sorted(old_routes - new_routes),
              "note": "静态差异仅供制定回归范围；页面是否可见仍需动态验证"}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
