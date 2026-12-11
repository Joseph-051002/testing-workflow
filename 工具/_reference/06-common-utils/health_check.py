"""服务健康检查脚本 —— 快速验证被测服务是否在线"""
import requests
import socket
import sys
import time


def check_endpoint(url: str, timeout: int = 5, expected_status: int = 200) -> bool:
    """
    检查单个端点。

    Returns:
        True 如果状态码匹配
    """
    try:
        resp = requests.get(url, timeout=timeout)
        if resp.status_code == expected_status:
            print(f"  ✅ {url} → {resp.status_code} ({resp.elapsed.total_seconds():.2f}s)")
            return True
        else:
            print(f"  ⚠️  {url} → {resp.status_code} (期望 {expected_status})")
            return False
    except requests.ConnectionError:
        print(f"  ❌ {url} → 连接失败")
        return False
    except requests.Timeout:
        print(f"  ❌ {url} → 超时 ({timeout}s)")
        return False
    except Exception as e:
        print(f"  ❌ {url} → {e}")
        return False


def check_http_server(host: str, port: int, timeout: int = 5):
    """检查 HTTP 服务是否可达"""
    try:
        sock = socket.create_connection((host, port), timeout=timeout)
        sock.close()
        print(f"  ✅ {host}:{port} → 端口可达")
        return True
    except Exception:
        print(f"  ❌ {host}:{port} → 端口不可达")
        return False


def wait_until_ready(url: str, max_wait: int = 30, interval: int = 2):
    """轮询等待服务就绪"""
    print(f"\n⏳ 等待 {url} 就绪...")
    for i in range(max_wait // interval):
        try:
            resp = requests.get(url, timeout=3)
            if resp.status_code == 200:
                print(f"  ✅ 服务就绪 ({i * interval}s)")
                return True
        except Exception:
            pass
        time.sleep(interval)
    print(f"  ❌ 等待超时 ({max_wait}s)")
    return False


# ── 命令行用法 ─────────────────────────

if __name__ == "__main__":
    targets = [
        "https://jsonplaceholder.typicode.com/posts",
        "https://www.baidu.com",
    ]

    if len(sys.argv) > 1:
        targets = sys.argv[1:]

    print("🏥 健康检查\n")
    results = [check_endpoint(url) for url in targets]

    passed = sum(results)
    print(f"\n📊 {passed}/{len(results)} 通过")
    sys.exit(0 if passed == len(results) else 1)
