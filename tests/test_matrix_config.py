import subprocess
import sys

import pytest

from dashboard import REPO_ROOT
from dashboard.matrix import FLAG_TO_OPTION, load_matrix_config, option_values


def test_repo_config_loads_and_maps_every_key():
    cfg = load_matrix_config()
    assert cfg["rows"] == 64 and cfg["cols"] == 128 and cfg["parallel"] == 2   # 128x128
    values = option_values(cfg)
    assert values["hardware_mapping"] == "regular"         # Triple Bonnet
    assert "disable_hardware_pulsing" not in values         # OE on GPIO18: hardware pulses
    assert "pixel_mapper_config" not in values  # "" means unset


def test_dashboard_runs_without_eco_mode():
    from dashboard.__main__ import load_dashboard_config
    assert not load_dashboard_config().get("wifi", {}).get("eco_pwm_bits")   # four cores: not needed


def test_unknown_key_is_rejected(tmp_path):
    bad = tmp_path / "matrix.yaml"
    bad.write_text("rows: 64\nslowdwn-gpio: 2\n")
    with pytest.raises(ValueError, match="slowdwn-gpio"):
        load_matrix_config(bad)


def test_shell_flags_match_python_mapping():
    """scripts/matrix_flags.py and dashboard.matrix must agree on what is passed."""
    out = subprocess.run([sys.executable, str(REPO_ROOT / "scripts" / "matrix_flags.py")],
                         capture_output=True, text=True, check=True).stdout.split()
    flag_keys = {f.removeprefix("--led-").split("=")[0] for f in out}
    # Identity checks: 0 == False in Python, but 0 is a real value (e.g. limit-refresh: 0).
    python_keys = {k for k, v in load_matrix_config().items()
                   if not (v is None or v is False or v == "")}
    assert flag_keys == python_keys
    assert flag_keys <= set(FLAG_TO_OPTION)
