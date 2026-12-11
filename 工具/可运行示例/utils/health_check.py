"""Check an explicitly supplied HTTP endpoint with a bounded timeout."""

import argparse
import sys
import urllib.error
import urllib.request


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("url")
    parser.add_argument("--status", type=int, default=200)
    parser.add_argument("--timeout", type=float, default=5)
    args = parser.parse_args()
    try:
        with urllib.request.urlopen(args.url, timeout=args.timeout) as response:
            actual = response.status
    except urllib.error.HTTPError as exc:
        actual = exc.code
    except (urllib.error.URLError, TimeoutError, ValueError) as exc:
        print(f"连接失败：{type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    print(f"HTTP {actual}，期望 {args.status}")
    return 0 if actual == args.status else 1


if __name__ == "__main__":
    raise SystemExit(main())
