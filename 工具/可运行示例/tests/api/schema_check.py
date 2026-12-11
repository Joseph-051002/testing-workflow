"""Validate a JSON response or saved JSON file against an explicit JSON Schema."""

import argparse
import json
from pathlib import Path

from jsonschema import validate


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("data", type=Path)
    parser.add_argument("schema", type=Path)
    args = parser.parse_args()
    payload = json.loads(args.data.read_text(encoding="utf-8"))
    schema = json.loads(args.schema.read_text(encoding="utf-8"))
    validate(instance=payload, schema=schema)
    print("契约校验通过")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
