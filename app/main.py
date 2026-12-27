"""The web app: routes only. The work is done in the modules next to this one."""

from contextlib import asynccontextmanager
from threading import Thread
from typing import Annotated

from fastapi import FastAPI, Query, Request, Response
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import StringConstraints

from . import database, directory, favorites, icons, settings
from .config import STATIC_DIR
from .errors import AppError
from .models import PlayerStatus, Station, VolumeInput
from .player import PiPlayer

# Pictures come from strangers. An SVG opened on its own must not run scripts here.
ICON_HEADERS = {
    "Content-Security-Policy": "default-src 'none'; img-src data:; style-src 'unsafe-inline'; sandbox",
    "X-Content-Type-Options": "nosniff",
}

pi_player = PiPlayer()


@asynccontextmanager
async def lifespan(_: FastAPI):
    database.initialize()
    icons.prune()
    # In the background: a slow directory must not delay the start.
    Thread(target=favorites.add_places, daemon=True).start()
    pi_player.set_volume(settings.load_volume())
    yield
    pi_player.stop()


app = FastAPI(title="Radio Pi", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.exception_handler(AppError)
def show_app_error(_: Request, error: AppError) -> JSONResponse:
    return JSONResponse({"detail": error.code}, status_code=error.status_code)


@app.middleware("http")
async def revalidate_page_files(request: Request, call_next):
    """Make browsers check for a new version, so an update shows up at once."""
    response = await call_next(request)
    if request.url.path == "/" or request.url.path.startswith("/static/"):
        response.headers["Cache-Control"] = "no-cache"
    return response


@app.get("/", include_in_schema=False)
def get_page() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


# The handlers below are plain functions on purpose: FastAPI runs them in threads,
# so SQLite, downloads and mpv do not block other requests.


@app.get("/api/search")
def search_stations(
    q: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=100), Query()],
    country_code: Annotated[str | None, Query(pattern="^[A-Za-z]{2}$")] = None,
) -> list[Station]:
    stations = directory.search(q, country_code)
    icons.remember(stations)
    return stations


@app.get("/api/icons/{station_id}", include_in_schema=False)
def get_station_icon(station_id: str) -> Response:
    path = icons.find(station_id)
    if path is None:
        # The page draws a monogram instead. Not cached, so a picture can appear later.
        return Response(status_code=404, headers={"Cache-Control": "no-cache"})
    return FileResponse(
        path,
        media_type=icons.MEDIA_TYPES[path.suffix],
        headers={"Cache-Control": "public, max-age=86400", **ICON_HEADERS},
    )


@app.get("/api/stations")
def list_favorites() -> list[Station]:
    return favorites.list_all()


@app.post("/api/stations", status_code=201)
def save_favorite(station: Station) -> Station:
    station.require_http_stream()
    favorites.save(station)
    return station


@app.delete("/api/stations/{station_id}", status_code=204)
def delete_favorite(station_id: str) -> None:
    favorites.delete(station_id)


@app.get("/api/player/pi")
def get_pi_status() -> PlayerStatus:
    return pi_player.status()


@app.post("/api/player/pi/start")
def start_pi_playback(station: Station) -> PlayerStatus:
    pi_player.start(station)
    return pi_player.status()


@app.post("/api/player/pi/stop")
def stop_pi_playback() -> PlayerStatus:
    pi_player.stop()
    return pi_player.status()


@app.post("/api/player/pi/volume")
def set_pi_volume(body: VolumeInput) -> PlayerStatus:
    """Works while nothing plays too: the next station starts at this level."""
    pi_player.set_volume(body.volume)
    settings.save_volume(body.volume)
    return pi_player.status()
