from urllib.parse import urlparse

from pydantic import BaseModel, Field

from .errors import InvalidStreamError


class Station(BaseModel):
    """A radio station, in the same shape for search, favorites and playback."""

    id: str
    name: str  # Empty when the directory has no name; the page shows its own text.
    stream_url: str
    homepage: str = ""
    state: str = ""
    region: str = ""  # An ISO 3166-2 code, such as "PL-14".
    country: str = ""
    country_code: str = ""
    tags: str = ""
    favicon: str = ""
    codec: str = ""
    bitrate: int = 0

    def require_http_stream(self) -> None:
        """Refuse anything but HTTP(S): mpv would also open local files."""
        try:
            parsed = urlparse(self.stream_url)
        except ValueError as error:
            raise InvalidStreamError from error
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise InvalidStreamError


class VolumeInput(BaseModel):
    volume: int = Field(ge=0, le=100)


class PlayerStatus(BaseModel):
    available: bool
    playing: bool
    failed: bool
    station: Station | None
    volume: int
