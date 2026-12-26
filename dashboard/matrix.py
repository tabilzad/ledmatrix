"""Build the LED matrix (real hardware or RGBMatrixEmulator) from config/matrix.yaml.

matrix.yaml uses the C++ flag names (without "--led-") so shell tools and Python share
one file; FLAG_TO_OPTION maps them onto RGBMatrixOptions attributes.
"""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import yaml

from . import CONFIG_DIR

log = logging.getLogger(__name__)

FLAG_TO_OPTION = {
    "rows": "rows",
    "cols": "cols",
    "chain": "chain_length",
    "parallel": "parallel",
    "gpio-mapping": "hardware_mapping",
    "panel-type": "panel_type",
    "row-addr-type": "row_address_type",
    "multiplexing": "multiplexing",
    "scan-mode": "scan_mode",
    "rgb-sequence": "led_rgb_sequence",
    "pixel-mapper": "pixel_mapper_config",
    "slowdown-gpio": "gpio_slowdown",
    "no-hardware-pulse": "disable_hardware_pulsing",
    "brightness": "brightness",
    "pwm-bits": "pwm_bits",
    "pwm-lsb-nanoseconds": "pwm_lsb_nanoseconds",
    "pwm-dither-bits": "pwm_dither_bits",
    "limit-refresh": "limit_refresh_rate_hz",
    "no-busy-waiting": "disable_busy_waiting",
    "show-refresh": "show_refresh_rate",
    "inverse": "inverse_colors",
}

# Options that only mean something to the real driver; the emulator keeps its own defaults.
HARDWARE_ONLY = {
    "hardware_mapping", "panel_type", "row_address_type", "multiplexing", "scan_mode",
    "led_rgb_sequence", "gpio_slowdown", "disable_hardware_pulsing", "pwm_bits",
    "pwm_lsb_nanoseconds", "pwm_dither_bits", "limit_refresh_rate_hz", "show_refresh_rate",
    "disable_busy_waiting",
}


def load_matrix_config(path: Path | None = None) -> dict[str, Any]:
    path = path or CONFIG_DIR / "matrix.yaml"
    with open(path, encoding="utf-8") as f:
        cfg = yaml.safe_load(f) or {}
    unknown = sorted(set(cfg) - set(FLAG_TO_OPTION))
    if unknown:
        raise ValueError(f"{path}: unknown matrix option(s): {', '.join(unknown)}")
    return cfg


def option_values(cfg: dict[str, Any]) -> dict[str, Any]:
    """matrix.yaml entries -> {RGBMatrixOptions attribute: value}, skipping unset ones."""
    out = {}
    for key, value in cfg.items():
        if value is None or value is False or value == "":
            continue
        out[FLAG_TO_OPTION[key]] = value
    return out


def create_matrix(cfg: dict[str, Any], emulate: bool | None = None):
    """Return (matrix, backend). emulate=None: use the real bindings if importable."""
    if emulate is None:
        try:
            import rgbmatrix  # noqa: F401
            emulate = False
        except ImportError:
            emulate = True

    values = option_values(cfg)
    if emulate:
        from RGBMatrixEmulator import RGBMatrix, RGBMatrixOptions

        values = {k: v for k, v in values.items() if k not in HARDWARE_ONLY}
        # A monitor at 50% looks far dimmer than LEDs at 50%; preview at full brightness.
        values["brightness"] = 100
        backend = "emulator"
    else:
        from rgbmatrix import RGBMatrix, RGBMatrixOptions

        backend = "hardware"

    options = RGBMatrixOptions()
    values = apply_options(options, values)
    log.info("creating %s matrix: %s", backend, values)
    return RGBMatrix(options=options), backend


def apply_options(options, values: dict[str, Any]) -> dict[str, Any]:
    """Set values on an RGBMatrixOptions, skipping what these bindings don't know; returns
    what was applied."""
    values = dict(values)
    unsupported = [a for a in values if not _supports(options, a)]
    if "disable_busy_waiting" in unsupported and values.get("limit_refresh_rate_hz"):
        # Without it the refresh cap is enforced by spinning, which costs CPU instead of
        # saving it (bindings not built with patches/rgbmatrix-busy-waiting.patch).
        unsupported.append("limit_refresh_rate_hz")
    for attr in unsupported:
        log.warning("matrix option %s not supported by these bindings; ignored", attr)
        values.pop(attr)
    for attr, value in values.items():
        setattr(options, attr, value)
    return values


def _supports(options, attr: str) -> bool:
    if hasattr(options, "__dict__"):
        return True                  # plain Python options (emulator): anything can be set
    # C extension: look for the property on the class. Never call the getter: the bindings'
    # getters for unset string options dereference NULL and crash the process.
    return hasattr(type(options), attr)
