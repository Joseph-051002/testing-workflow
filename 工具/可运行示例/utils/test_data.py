"""Generate deterministic synthetic inputs; no real identities or credentials."""

import argparse
import json
import random
import string
import uuid


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--count", type=int, default=3)
    args = parser.parse_args()
    if not 1 <= args.count <= 1000:
        parser.error("--count 必须在 1 到 1000 之间")
    rng = random.Random(args.seed)
    rows = []
    for i in range(args.count):
        token = "".join(rng.choices(string.ascii_lowercase + string.digits, k=8))
        rows.append({"id": str(uuid.uuid5(uuid.NAMESPACE_DNS, f"test-{args.seed}-{i}")),
                     "label": f"test-{token}", "value": rng.randint(0, 1000)})
    print(json.dumps({"seed": args.seed, "records": rows,
                      "boundaries": ["", " ", "0", "-1", "a" * 255, "中文", "'\"<>\\"]}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
