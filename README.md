# Stremio PL for Enigma2

Stremio PL is an independent Enigma2 plugin for browsing movies and series and playing supported Real-Debrid streams through Torrentio. It is not affiliated with Stremio, Torrentio, or Real-Debrid.

**Status:** experimental. OpenPLi 10 on the Octagon SF8008 has been used during development. OpenATV compatibility is unverified on hardware. Features may depend on the receiver, image, installed players and media codecs.

## Features

- Browse and search movie and series catalogues and view available posters.
- Connect or disconnect Torrentio RD in Settings and test a Real-Debrid account.
- Switch the interface between Polish and English under Settings → Language / Język.
- Test local MKV and MP4 playback, select a player mode and resume playback.
- Select audio and subtitle tracks. Online subtitle search currently targets Polish subtitles.

## Installation

Download the IPK from the project's releases or build it with Python 3 using `python3 build.py`. Transfer the package to `/tmp` on your receiver and run:

```sh
opkg install /tmp/StremioPL_0.4.5_all.ipk
```

Restart the Enigma2 graphical interface and open Stremio PL from the plugin menu. See [INSTALL.md](INSTALL.md) for setup, player testing and privacy notes. The older Polish guide is available as [INSTRUKCJA.md](INSTRUKCJA.md) and may describe an earlier interface.

## Development

Run `sh test.sh` and `PYTHONPATH="$PWD" python3 -B tests/test44.py`. Tests use simulated Enigma2 components and do not replace receiver testing.

Use the plugin only with media you are authorized to access. Availability depends on external providers.
