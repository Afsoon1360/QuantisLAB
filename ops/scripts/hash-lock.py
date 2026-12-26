"""Write a hash-pinned copy of the dependency lock (plan 008 T004).

Reads exact `name==version` pins, fetches the release metadata from PyPI and writes
all SHA-256 hashes of every distribution file in pip `--require-hashes` format.

Usage:
    python ops/scripts/hash-lock.py --output <file>
    python ops/scripts/hash-lock.py --input backend/requirements.lock.txt --output <file>

The output is deterministic: packages are sorted case-insensitively by name and the
hashes of each package are sorted. Plain pin files and already hashed locks are both
accepted as input. The default input is `backend/requirements.lock.txt` next to this
repository root.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys
import urllib.request

PIN = re.compile(r"^([A-Za-z0-9][A-Za-z0-9._-]*)==([^\s\\]+)")
HEADER = (
    "# Hashed lock (plan 008 T004). Generated from PyPI JSON release metadata; all files carry SHA-256.",
    "# Install: pip install --require-hashes -r backend/requirements.lock.txt",
)


def pins_from(path: pathlib.Path) -> list[tuple[str, str]]:
    pins: list[tuple[str, str]] = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        match = PIN.match(raw.strip())
        if match:
            pins.append((match.group(1), match.group(2)))
    if not pins:
        raise SystemExit(f"no pins found in {path}")
    names = [name.lower() for name, _ in pins]
    if len(set(names)) != len(names):
        raise SystemExit("duplicate package in input")
    pins.sort(key=lambda item: (item[0].lower(), item[1]))
    return pins


def hashes_for(name: str, version: str) -> list[str]:
    url = f"https://pypi.org/pypi/{name}/{version}/json"
    with urllib.request.urlopen(url, timeout=30) as response:
        data = json.load(response)
    digests = sorted({item["digests"]["sha256"] for item in data["urls"] if item["digests"]["sha256"]})
    if not digests:
        raise SystemExit(f"no distribution hashes for {name}=={version}")
    return digests


def render(pins: list[tuple[str, str]]) -> tuple[str, int]:
    lines = list(HEADER)
    total = 0
    for name, version in pins:
        digests = hashes_for(name, version)
        total += len(digests)
        lines.append(f"{name}=={version} \\")
        for index, digest in enumerate(digests):
            suffix = " \\" if index < len(digests) - 1 else ""
            lines.append(f"    --hash=sha256:{digest}{suffix}")
    return "\n".join(lines) + "\n", total


def main() -> int:
    root = pathlib.Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--input", type=pathlib.Path, default=root / "backend" / "requirements.lock.txt")
    parser.add_argument("--output", type=pathlib.Path, required=True)
    args = parser.parse_args()

    pins = pins_from(args.input)
    text, total = render(pins)
    args.output.write_bytes(text.encode("utf-8"))
    print(f"packages={len(pins)} hashes={total} bytes={args.output.stat().st_size}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
