# Radio Pi

[Русская версия](README.ru.md)

A small self-hosted web app for internet radio. Find a station by name, city or country, save it to your favorites, and listen in one of two ways:

- **In the browser**: the sound plays on the phone or computer where the page is open.
- **On the device**: the server plays the stream itself through [mpv](https://mpv.io/), for example on a Raspberry Pi connected to speakers.

> [!IMPORTANT]
> Sound output on a real Raspberry Pi has not been tested yet. If you try it, please open an issue and say how it went.

![The player and the list of favorite stations](docs/favorites.png)

<details>
<summary>More screenshots</summary>

![Search results for "Krakow"](docs/search.png)

<img src="docs/phone.png" width="390" alt="The same page on a phone">

</details>

## Features

- Search in the Radio Browser directory by station, city, region or country
- Favorites and device volume stored on the server and shared by all your devices
- Interface in 20 European languages, with the names of countries, regions and large cities translated too
- Pages for phones and desktops, with no build step and no external scripts or fonts

## Run it on a computer

You need [Docker](https://docs.docker.com/get-docker/) with Docker Compose. In the project folder, run:

```sh
docker compose up -d --build
```

Open <http://localhost:8080>. To stop the app, run `docker compose down`. Your favorites stay in the `radio-data` Docker volume.

## Run it on a Raspberry Pi

Sound from the Pi itself needs a second Compose file, which gives the container access to the audio devices in `/dev/snd`:

```sh
docker compose -f compose.yaml -f compose.pi.yaml up -d --build
```

Then open `http://ADDRESS-OF-YOUR-PI:8080` from any device on your home network.

If there is no sound, check these two settings:

1. The ID of the `audio` group. Run `getent group audio` on the Pi. If the number is not `29`, set `AUDIO_GID`.
2. The audio output. If the default one is wrong, set `MPV_AUDIO_DEVICE`, for example to `alsa/plughw:0,0`. The name depends on the output, such as HDMI or a USB DAC.

## Settings

Put these in a file named `.env` next to `compose.yaml`, then run the start command again.

| Variable | Default | Meaning |
| --- | --- | --- |
| `AUDIO_GID` | `29` | ID of the host's `audio` group. Used only with `compose.pi.yaml` |
| `MPV_AUDIO_DEVICE` | `auto` | Audio device for mpv |

`compose.pi.yaml` turns on playback on the device (`PI_AUDIO_ENABLED`). To use another port, change `8080` in `compose.yaml`.

## Security

The app has no login. Anyone who can open the page can change the favorites and control playback. Use it on a home network or through a private VPN such as Tailscale. Before you open it to the internet, put it behind a reverse proxy with HTTPS and authentication.

## Where the stations come from

Stations come from [Radio Browser](https://www.radio-browser.info/), a free community directory. Searches are sent there from the server. Some streams may be offline or may not play in every browser.

Station pictures are downloaded when needed and cached in the `radio-data` volume. A station without a picture gets a square with its initials.

## Names of places

Region names come from [Unicode CLDR](https://cldr.unicode.org/), and city names from [GeoNames](https://www.geonames.org/) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). To change a name or add a city, edit `app/static/places/overrides.json`. The scripts in `tools/` rebuild the rest of the data, and each one starts with instructions. They need [Node.js](https://nodejs.org/). The app itself does not.

## Code

The server is Python with FastAPI, in `app/`. The page is plain JavaScript and CSS, in `app/static/`. API documentation is at <http://localhost:8080/docs> while the app runs.

## Tests

The tests run in their own Docker image, so nothing else has to be installed:

```sh
docker compose -f compose.test.yaml run --rm --build tests
```

They start the real server and open the page in Chromium. Radio Browser, the streams and mpv are replaced with stand-ins, so the tests need no internet and no sound, and they never touch your favorites. The first run takes longer, because it downloads the browser.

To run only some of the tests, add a part of their name: `… tests -k volume`.

## Support

If you like Radio Pi, you can [buy me a coffee](https://buymeacoffee.com/radchuk).

## License

Radio Pi is available under the [MIT License](LICENSE). The bundled fonts, flags and place names have their own licenses, listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

Radio Pi is an independent project. It is not affiliated with or endorsed by Raspberry Pi Ltd. Raspberry Pi is a trademark of Raspberry Pi Ltd.
