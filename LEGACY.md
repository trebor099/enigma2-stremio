# StremioPL Legacy 0.7.0 (experimental)

[Polski](LEGACY.pl.md) · [Standard installation](INSTALL.md)

The Python 2.7 build is independent of the Python 3 build. Sources are in `legacy/StremioPL`. The two packages install to the same Enigma2 extension path; do not install both. Saved language, media preferences, add-ons and bookmarks retain their previous file names.

- Minimum runtime: Python 2.7.9 with verified HTTPS and a working CA certificate store; Python 2.7.18 is preferable.
- Expected test target: OpenATV 6.4, and other Python 2.7 receivers. No receiver has yet been verified.
- TV interface: English by default, Polish selectable. Catalogue/search, posters, IMDb episodes, configured direct HTTPS add-ons, existing RD integration, local test clips, audio/subtitle preferences and bookmarks are included for testing.
- No OpenWebif configuration, standalone web server, or on-screen update in Legacy; use the SSH installer for updates. No torrent streaming engine. Use authorized media only.
- Python 2.7 and older TLS stacks are unsupported by their original maintainers. Even with certificate verification, old images should not be exposed to the Internet. Do not disable HTTPS verification. If TLS fails, use a supported image.

Dependencies: `enigma2 python-core python-json python-twisted-core python-netclient python-crypt python-compression ca-certificates`. Optional: ServiceApp, gstplayer, exteplayer3. Names/availability depend on the receiver feed. The installer does not change feeds or replace the system Python. Missing dependencies are resolved by opkg; if a feed fails, available package indexes are tried, and a failed installation remains a failure.

## Install / update

Read [INSTALL.md](INSTALL.md#experimental-070-python-3-and-legacy-python-27). Use the automatic installer on the receiver, not on a PC. It selects the correct release based on the Python linked to Enigma2 (or the sole installed major if it cannot inspect it). A system with ambiguous runtimes is rejected. Restart the GUI only after successful installation, after recordings finish.

## Testing

Run `PYTHONPATH=legacy python2.7 -B tests/test_legacy070.py` from the source checkout. The same test suite can also run with Python 3, which does not establish Python 2 runtime compatibility. Report model, image version, Python version, package manager output (redact private feed URLs) and local playback results. Never provide account tokens or configured manifest URLs.
