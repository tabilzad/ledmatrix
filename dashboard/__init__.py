"""ledmatrix: animations, live video and data pages on a 128x128 HUB75 LED matrix."""
import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = REPO_ROOT / "config"
# Runtime state (display settings; the example page's token). Outside the repo on the Pi: /var/lib/ledmatrix (see systemd unit).
STATE_DIR = Path(os.environ.get("LEDMATRIX_STATE", REPO_ROOT / ".state"))
