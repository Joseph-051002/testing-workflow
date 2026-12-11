"""Appium 测试环境检查脚本 —— 入职后跑一遍确认环境就绪"""
from shutil import which
import subprocess
import sys
sys.stdout.reconfigure(encoding='utf-8')


def check_tool(name: str, command: list[str]) -> bool:
    """检查命令行工具是否可用"""
    executable = which(command[0])
    if executable is None:
        print(f"  ❌ {name}: 未安装或不在 PATH 中")
        return False
    try:
        result = subprocess.run(
            [executable, *command[1:]], capture_output=True, text=True, errors="replace", timeout=10
        )
        if result.returncode == 0:
            version = (result.stdout.strip() or result.stderr.strip()).split("\n")[0]
            print(f"  ✅ {name}: {version}")
            return True
        else:
            print(f"  ⚠️  {name}: 命令返回异常 {result.returncode}")
            return False
    except FileNotFoundError:
        print(f"  ❌ {name}: 未安装或不在 PATH 中")
        return False
    except (OSError, subprocess.TimeoutExpired) as e:
        print(f"  ❌ {name}: {e}")
        return False


def main():
    print("=" * 50)
    print("  📱 Appium 测试环境检查")
    print("=" * 50)

    checks = [
        ("Python",       [sys.executable, "--version"]),
        ("Appium",       ["appium", "--version"]),
        ("adb",          ["adb", "version"]),
        ("Node.js",      ["node", "--version"]),
        ("npm",          ["npm", "--version"]),
        ("Java",         ["java", "-version"]),
    ]

    results = {}
    for name, cmd in checks:
        results[name] = check_tool(name, cmd)

    print("\n" + "=" * 50)
    print("  📋 检查结果汇总")
    print("=" * 50)

    passed = sum(results.values())
    total = len(results)
    print(f"  通过: {passed}/{total}")

    if not results["Appium"]:
        print("\n  💡 Appium 未安装，执行以下命令安装：")
        print("     npm install -g appium")
        print("     appium driver install uiautomator2")

    if not results["adb"]:
        print("\n  💡 adb 未找到，请安装 Android SDK Platform Tools")
        print("     https://developer.android.com/tools/releases/platform-tools")

    if passed != total:
        return 1
    print("\n  下一步：打开 Android 模拟器或连接真机 → 启动 appium → 运行测试")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
