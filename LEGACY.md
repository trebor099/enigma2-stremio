# StremioPL Legacy 0.8.0 (test)

[Polski](LEGACY.pl.md) · [Standard installation](INSTALL.md)

The Python 2.7 build is independent of the Python 3 build. Sources are in `legacy/StremioPL`. The two packages install to the same Enigma2 extension path; do not install both. Saved language, media preferences, add-ons and bookmarks retain their previous file names.

- Minimum runtime: Python 2.7.9 with verified HTTPS and a working CA certificate store; Python 2.7.18 is preferable.
- Expected test target: OpenATV 6.4, and other Python 2.7 receivers. Earlier Legacy builds have been tried on Zgemma/OpenATV; 0.8.0 has passed Python 2.7.18 automated tests but still requires physical receiver testing.
- TV interface: English by default, Polish selectable. Catalogue/search, posters, IMDb episodes, configured direct HTTPS add-ons, existing RD integration, local test clips, audio/subtitle preferences, bookmarks, localized information cards, watch history and separate episode status are included for testing.
- No OpenWebif configuration or standalone web server in Legacy. On-screen updates have been available since Legacy 0.7.6; select Settings → Check for updates (Legacy channel only). SSH installation remains available. No torrent streaming engine. Use authorized media only.
- Python 2.7 and older TLS stacks are unsupported by their original maintainers. Even with certificate verification, old images should not be exposed to the Internet. Do not disable HTTPS verification. If TLS fails, use a supported image.

Dependencies: `enigma2 python-core python-json python-twisted-core python-netclient python-crypt python-compression ca-certificates`. Optional: ServiceApp, gstplayer, exteplayer3. Names/availability depend on the receiver feed. The installer does not change feeds or replace the system Python. Missing dependencies are resolved by opkg; if a feed fails, available package indexes are tried, and a failed installation remains a failure.

## Install / update

Read [INSTALL.md](INSTALL.md). Download [Legacy 0.8.0](https://github.com/trebor099/enigma2-stremio/releases/tag/legacy-v0.8.0). Use the automatic installer on the receiver, not on a PC. It selects the correct release based on the Python linked to Enigma2 (or the sole installed major if it cannot inspect it). A system with ambiguous runtimes is rejected. Restart the GUI only after successful installation, after recordings finish.

## Testing

Run `PYTHONPATH=legacy python2.7 -B tests/test_legacy070.py` from the source checkout. The same test suite can also run with Python 3, which does not establish Python 2 runtime compatibility. Report model, image version, Python version, package manager output (redact private feed URLs) and local playback results. Never provide account tokens or configured manifest URLs.
