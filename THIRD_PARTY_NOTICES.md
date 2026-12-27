# Third-party material

The license of Radio Pi does not cover the files listed here. They keep their own licenses.

## Manrope (font)

- Files: `app/static/fonts/manrope-*.woff2`, from the `@fontsource-variable/manrope` package, unmodified
- Copyright 2018, 2019 The Manrope Project Authors (https://github.com/googlefonts/manrope)
- License: SIL Open Font License 1.1, full text in [`app/static/fonts/LICENSE.txt`](app/static/fonts/LICENSE.txt)

## Source Serif 4 (font)

- Files: `app/static/fonts/source-serif-*.woff2`, from the `@fontsource/source-serif-4` package, renamed and otherwise unmodified
- Copyright 2014 The Source Serif 4 Project Authors (https://github.com/adobe-fonts/source-serif)
- © 2014 - 2021 Adobe Systems Incorporated (http://www.adobe.com/), with Reserved Font Name ‘Source’.
- License: SIL Open Font License 1.1, full text in [`app/static/fonts/LICENSE-source-serif.txt`](app/static/fonts/LICENSE-source-serif.txt)

## country-flag-icons (flags)

- Files: `app/static/flags/*.svg`, from the `country-flag-icons` package, unmodified
- Copyright (c) 2020 @catamphetamine (https://gitlab.com/catamphetamine/country-flag-icons)
- License: MIT, full text in [`app/static/flags/LICENSE.txt`](app/static/flags/LICENSE.txt)

## Unicode CLDR (names of regions)

- Files: `app/static/places/*.json`, except `cities.json` and `overrides.json`. Converted from CLDR release 49 and shortened by `tools/build-places.mjs`
- Copyright © 2001–2026 Unicode, Inc. (https://cldr.unicode.org/)
- License: Unicode License V3, full text in [`app/static/places/LICENSE.txt`](app/static/places/LICENSE.txt)

## GeoNames (names of cities)

- File: `app/static/places/cities.json`. A selection of cities and names, converted by `tools/build-cities.mjs`
- Data from GeoNames (https://www.geonames.org/)
- License: Creative Commons Attribution 4.0 (https://creativecommons.org/licenses/by/4.0/)

## Station data

Station names, addresses and tags come from [Radio Browser](https://www.radio-browser.info/) while the app runs and are not part of this repository. Radio Browser publishes its data as public domain. Station names, logos and streams belong to their owners.
