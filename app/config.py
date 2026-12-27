"""Settings, read once from environment variables when the app starts."""

import os
from pathlib import Path

STATIC_DIR = Path(__file__).parent / "static"

DB_PATH = Path(os.getenv("RADIO_DB_PATH", "/data/radio.db"))
ICON_CACHE_DIR = Path(os.getenv("RADIO_ICON_CACHE_DIR", str(DB_PATH.parent / "icons")))

PI_AUDIO_ENABLED = os.getenv("PI_AUDIO_ENABLED", "false").lower() in {"1", "true", "yes"}
MPV_AUDIO_DEVICE = os.getenv("MPV_AUDIO_DEVICE", "auto")

# Radio Browser asks clients to identify themselves.
USER_AGENT = "RadioPi/0.1 (personal radio web app)"
