"""Summarize generic APK archive signals without unpacking product contents."""

import argparse
import json
import zipfile
from pathlib import Path


def inspect(path: Path) -> dict:
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        candidates = [name for name in names if name.endswith(("manifest.json", "dcloud_control.xml"))]
        frameworks = []
        if any("io/dcloud/" in name or "assets/apps/__UNI__" in name for name in names):
            frameworks.append("uni-app/DCloud 候选")
        if any("wap2app" in name.lower() for name in names):
            frameworks.append("wap2app 候选")
        if not frameworks:
            frameworks.append("未从文件名识别框架")
        routes = set()
        for name in candidates:
            if not name.endswith("manifest.json"):
                continue
            info = archive.getinfo(name)
            if info.file_size > 2_000_000:
                continue
            try:
                data = json.loads(archive.read(name))
            except (UnicodeError, ValueError):
                continue
            pages = data.get("pages", []) if isinstance(data, dict) else []
            if isinstance(pages, list):
                for page in pages:
                    if isinstance(page, dict) and isinstance(page.get("path"), str):
                        routes.add(page["path"])
        return {
            "file": path.name,
            "entries": len(names),
            "framework_signals": frameworks,
            "candidate_routes": sorted(routes),
            "config_paths": sorted(candidates),
            "permissions_not_parsed": "AndroidManifest.xml 可能为二进制；需用 apktool/aapt 进一步核对",
            "status": "静态候选，待真机确认",
        }


def main() -> int:
    parser = argparse.ArgumentParser(description="只输出 APK 的结构线索，不输出域名、令牌或源代码")
    parser.add_argument("apk", type=Path)
    parser.add_argument("--output", type=Path, help="可选 JSON 输出路径")
    args = parser.parse_args()
    if not args.apk.is_file():
        parser.error("APK 文件不存在")
    try:
        result = inspect(args.apk)
    except (OSError, zipfile.BadZipFile) as exc:
        parser.exit(2, f"读取失败：{exc}\n")
    payload = json.dumps(result, ensure_ascii=False, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(payload + "\n", encoding="utf-8")
    else:
        print(payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
