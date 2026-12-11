"""Collect a UI tree and screenshot from an authorized connected Android device."""

import argparse
import json
import shutil
import subprocess
from pathlib import Path
from xml.etree import ElementTree


def run(adb, device, *args, timeout=30):
    command = [adb]
    if device:
        command += ["-s", device]
    command += list(args)
    result = subprocess.run(command, capture_output=True, timeout=timeout, check=True)
    return result.stdout


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--device", help="adb devices 显示的设备 ID；多设备时必填")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    adb = shutil.which("adb")
    if not adb:
        parser.error("找不到 adb")
    try:
        devices = run(adb, None, "devices", timeout=10).decode(errors="replace").splitlines()[1:]
        connected = [line.split()[0] for line in devices if line.strip().endswith("device")]
        if args.device and args.device not in connected:
            parser.error("指定设备未处于 device 状态")
        if not args.device and len(connected) != 1:
            parser.error("需恰好连接一台设备，或显式提供 --device")
        device = args.device or connected[0]
        run(adb, device, "shell", "uiautomator", "dump", "/sdcard/window.xml")
        xml = run(adb, device, "exec-out", "cat", "/sdcard/window.xml")
        root = ElementTree.fromstring(xml)
        nodes = list(root.iter("node"))
        screenshot = run(adb, device, "exec-out", "screencap", "-p")
        if not screenshot.startswith(b"\x89PNG\r\n\x1a\n"):
            raise ValueError("截图不是有效 PNG")
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, ElementTree.ParseError, ValueError) as exc:
        parser.exit(2, f"采集失败：{exc}\n")
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "screen.png").write_bytes(screenshot)
    (args.output / "ui.xml").write_bytes(xml)
    summary = {"device": device, "nodes": len(nodes),
               "clickable": sum(node.get("clickable") == "true" for node in nodes),
               "with_text": sum(bool(node.get("text")) for node in nodes)}
    (args.output / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
