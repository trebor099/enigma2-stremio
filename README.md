# Stremio PL for Enigma2

**English** | [Polski](README.pl.md)

Stremio PL is an independent Enigma2 plugin for browsing movies and series and playing supported Real-Debrid streams through Torrentio. It is not affiliated with Stremio, Torrentio, or Real-Debrid.


## Experimental 0.7.0

Independent Python 3 and Python 2.7 Legacy releases: [installation and automatic installer](INSTALL.md), [Legacy limitations](LEGACY.md). The stable 0.6.6 release remains recommended.

## Features

- Browse and search movie and series catalogues and view available posters.
- Connect or disconnect Torrentio RD in Settings and test a Real-Debrid account.
- Switch the interface between Polish and English under Settings → Language (English by default).
- Check and install newer releases from GitHub in Settings, using the remote control.
- Test local MKV and MP4 playback, select a player mode and resume playback.
- Add trusted Stremio manifest URLs for compatible HTTPS movie and series streams; enable, disable, test or remove providers.
- Select audio and subtitle tracks. Subtitle search and preferred audio follow the receiver language by default, with independent overrides.

- Optional bilingual web configuration through **OpenWebif → Extras → StremioPL** (HTTPS) or an authenticated SSH tunnel; view saved receiver settings and manage add-ons without exposing API keys; install updates and request a GUI restart.

## Installation

See the [required packages and recommended players](INSTALL.md#requirements) before installing. The IPK declares dependencies for opkg.

Install or update directly on the receiver over SSH using the commands in [INSTALL.md](INSTALL.md). The procedure downloads the [0.6.6 stable package](https://github.com/trebor099/enigma2-stremio/releases/tag/v0.6.6), checks SHA-256 and installs it with opkg. You can also build from source with `python3 build.py`.

[Polish installation guide](INSTRUKCJA.md)

## Development

Read the [contribution guide](CONTRIBUTING.md) ([Polski](CONTRIBUTING.pl.md)) and run `sh test.sh`. Tests use simulated Enigma2 components and do not replace receiver testing.

Use the plugin only with media you are authorized to access. Availability depends on external providers.
