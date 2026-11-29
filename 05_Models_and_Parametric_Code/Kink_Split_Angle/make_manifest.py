#!/usr/bin/env python3
"""Write a fresh SHA-256 manifest for the deliverable package."""

from __future__ import annotations

import csv
import hashlib
from pathlib import Path


ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "MANIFEST_SHA256.csv"


def digest(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(block)
    return value.hexdigest()


def main() -> None:
    files = [
        path
        for path in ROOT.rglob("*")
        if path.is_file()
        and path != OUTPUT
        and "__pycache__" not in path.parts
    ]
    with OUTPUT.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["relative_path", "size_bytes", "sha256"])
        for path in sorted(files, key=lambda item: item.relative_to(ROOT).as_posix().lower()):
            writer.writerow([path.relative_to(ROOT).as_posix(), path.stat().st_size, digest(path)])
    print(f"{len(files)} files -> {OUTPUT}")


if __name__ == "__main__":
    main()

