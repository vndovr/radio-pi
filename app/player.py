"""Playback on the device itself, through an mpv process."""

import json
import logging
import socket
import subprocess
import tempfile
import threading
import time
from pathlib import Path

from .config import MPV_AUDIO_DEVICE, PI_AUDIO_ENABLED
from .errors import DeviceOffError, MpvMissingError
from .models import PlayerStatus, Station

IPC_TIMEOUT = 2  # Seconds. mpv needs a moment after its start to open the socket.

logger = logging.getLogger(__name__)


class PiPlayer:
    """Runs at most one mpv process. Safe to use from several request threads."""

    def __init__(self) -> None:
        self._process: subprocess.Popen[bytes] | None = None
        self._station: Station | None = None
        self._failed = False
        self._volume = 100
        # mpv takes commands on this socket while it plays.
        self._socket_path = Path(tempfile.mkdtemp(prefix="radio-pi-")) / "mpv.sock"
        self._lock = threading.Lock()

    def start(self, station: Station) -> None:
        """Play a station instead of the current one."""
        if not PI_AUDIO_ENABLED:
            raise DeviceOffError
        station.require_http_stream()

        with self._lock:
            self._stop()
            try:
                self._process = subprocess.Popen(
                    [
                        "mpv",
                        "--no-video",
                        "--no-terminal",
                        "--really-quiet",
                        "--cache=yes",
                        "--ao=alsa",
                        f"--audio-device={MPV_AUDIO_DEVICE}",
                        f"--volume={self._volume}",
                        f"--input-ipc-server={self._socket_path}",
                        "--",  # What follows is never read as an option.
                        station.stream_url,
                    ],
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
            except FileNotFoundError as error:
                raise MpvMissingError from error
            self._station = station

    def stop(self) -> None:
        with self._lock:
            self._stop()

    def set_volume(self, volume: int) -> None:
        """Set the level, 0 to 100, for the playing stream and for the next ones."""
        with self._lock:
            self._volume = volume
            if self._process is not None and self._process.poll() is None:
                try:
                    self._send_command("set_property", "volume", volume)
                except (OSError, ValueError) as error:
                    logger.warning("mpv did not take the new volume: %r", error)

    def status(self) -> PlayerStatus:
        with self._lock:
            # mpv ends by itself when a stream breaks, which only shows up here.
            if self._process is not None and self._process.poll() is not None:
                self._failed = self._process.returncode != 0
                self._process = None
                self._station = None
            return PlayerStatus(
                available=PI_AUDIO_ENABLED,
                playing=self._process is not None,
                failed=self._failed,
                station=self._station,
                volume=self._volume,
            )

    def _stop(self) -> None:
        """End mpv and forget the last result. The caller holds the lock."""
        if self._process is not None and self._process.poll() is None:
            self._process.terminate()
            try:
                self._process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                self._process.kill()
                self._process.wait(timeout=2)
        self._process = None
        self._station = None
        self._failed = False
        self._socket_path.unlink(missing_ok=True)

    def _send_command(self, *command: str | int) -> None:
        """Send a command to the running mpv and wait until it is taken. The caller holds the lock."""
        deadline = time.monotonic() + IPC_TIMEOUT
        while True:
            try:
                with socket.socket(socket.AF_UNIX) as connection:
                    connection.settimeout(IPC_TIMEOUT)
                    connection.connect(str(self._socket_path))
                    connection.sendall(json.dumps({"command": command}).encode() + b"\n")
                    # Events may come before the answer. Only the answer has "error".
                    for line in connection.makefile():
                        answer = json.loads(line)
                        if "error" in answer:
                            if answer["error"] != "success":
                                raise ValueError(answer["error"])
                            return
                    raise ConnectionError("mpv closed the connection")
            except (FileNotFoundError, ConnectionRefusedError):
                # mpv has just started and does not listen yet.
                if time.monotonic() > deadline:
                    raise
                time.sleep(0.05)
