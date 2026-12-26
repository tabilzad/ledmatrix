#!/usr/bin/env python3
"""Print rpi-rgb-led-matrix command-line flags from config/matrix.yaml.

Usage: matrix_flags.py [path/to/matrix.yaml]
Used by shell tools (demo, testpattern) so every program shares one config.
"""
import shlex
import sys
from pathlib import Path

DEFAULT = Path(__file__).resolve().parent.parent / "config" / "matrix.yaml"


def load(path: Path) -> dict:
    try:
        import yaml
    except ImportError:
        sys.exit("matrix_flags.py: PyYAML is required (apt install python3-yaml)")
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def to_flags(cfg: dict) -> list[str]:
    flags = []
    for key, value in cfg.items():
        if value is None or value is False or value == "":
            continue
        if value is True:
            flags.append(f"--led-{key}")
        else:
            flags.append(f"--led-{key}={value}")
    return flags


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT
    print(" ".join(shlex.quote(f) for f in to_flags(load(path))))
