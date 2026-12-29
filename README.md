# Stremio PL for Enigma2

**English** | [Polski](README.pl.md)

Independent bilingual Enigma2 plugin for browsing movies and series and playing supported streams from configured Stremio add-ons. This project is not affiliated with Stremio, Torrentio, Real-Debrid or TMDB. Use media you are authorized to access.

## Current releases — 0.8.0 (test)

| Edition | Runtime | Latest test release | Source |
|---|---|---|---|
| Standard | Python 3.8+ | [0.8.0](https://github.com/trebor099/enigma2-stremio/releases/tag/v0.8.0) | [StremioPL/](StremioPL/) |
| Legacy | Python 2.7.9+ (2.7.18 preferred) | [0.8.0](https://github.com/trebor099/enigma2-stremio/releases/tag/legacy-v0.8.0) | [legacy/StremioPL/](legacy/StremioPL/) |

The previous [stable release 0.6.6](https://github.com/trebor099/enigma2-stremio/releases/tag/v0.6.6) remains available for Python 3. The 0.8.0 release is a pre-release for both runtimes. Automated Python 2.7/3 tests, installer checksums and live TMDB PL/EN metadata checks passed; physical receiver testing of 0.8.0 remains pending. OpenPLi 10 is the Python 3 development target; OpenATV 6.4 is the Legacy test target. Do not install both packages on one image.

Rollback packages: [Python 3 0.7.5](https://github.com/trebor099/enigma2-stremio/releases/tag/v0.7.5) and [Legacy 0.7.7](https://github.com/trebor099/enigma2-stremio/releases/tag/legacy-v0.7.7). Older superseded releases are retired; their source history remains in Git.

## Features

- Movie/series catalogues, search, posters and episode selection.
- Localized information card (yellow on title lists): synopsis, year, genre, duration, rating, director and cast when available. TMDB metadata with a labeled Cinemeta English fallback.
- Continue watching and Watch history; separate progress for each episode, [OK] watched / [>] started, manual status change and first unwatched episode selection. Automatic watched status after 90% of a known duration.
- English (default) or Polish interface. Independent subtitle and preferred audio languages, automatically following receiver language by default.
- Trusted Stremio manifest URLs with compatible direct HTTPS streams; optional Real-Debrid connection and account test. No built-in torrent streaming engine.
- Local MKV/MP4 tests, selectable player modes, resume playback, audio selection and EXIT during loading.
- Remote-control updates from GitHub for both variants; separate release channels.
- Optional bilingual HTTPS configuration through OpenWebif → Extras → StremioPL, or SSH tunnel, including updates and GUI restart (**Python 3 only**).

## Installation and updates

Run on the receiver via SSH as root. The automatic installer detects the Python runtime used by Enigma2, verifies the package SHA-256, installs required dependencies through opkg and checks the installed version. It does not replace system Python or modify feeds.

```sh
cd /tmp &&
wget -O stremiopl-install.sh https://raw.githubusercontent.com/trebor099/enigma2-stremio/main/install.sh &&
sh /tmp/stremiopl-install.sh
```

Restart Enigma2 GUI after installation and after recordings finish. To update from Python 3 0.7.5 or Legacy 0.7.6+, open **Settings → Check for updates**.

- [English installation guide](INSTALL.md) · [Polish guide](INSTRUKCJA.md)
- [Legacy requirements and limitations](LEGACY.md) · [Changelog](CHANGELOG.md) · [All releases](https://github.com/trebor099/enigma2-stremio/releases)

## Development

See [contribution guide](CONTRIBUTING.md) ([Polski](CONTRIBUTING.pl.md)). Run `python3 build.py` to build both packages and `sh test.sh` to verify the current packages and documentation. Automated tests use simulated Enigma2 components; they do not replace receiver testing. [Report an issue](https://github.com/trebor099/enigma2-stremio/issues/new) with receiver model, image, Python version and sanitized logs.

[Release checklist](docs/RELEASING.md) · [Test notes](tests/README.md)
