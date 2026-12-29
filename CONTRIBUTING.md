# Contributing to Stremio PL

**English** | [Polski](CONTRIBUTING.pl.md)

Start with an [issue](https://github.com/trebor099/enigma2-stremio/issues) to discuss a feature or report a bug. For code changes, fork the repository, create a branch from main and open a pull request in English. Describe what changed and how you checked it.

## Build and test

Run these commands from the project root with Python 3.

```sh
sh test.sh
python3 build.py
```

The build produces Python 3 and Legacy IPKs in `dist/` and `dist/legacy/`. The tests simulate Enigma2. If you have a receiver, include the model, image version, Python version and player mode. Report picture and sound separately for MKV and MP4. Mark any checks you skipped.

## Code and translations

- Write code, comments and documentation in English. Keep user-facing text in English inside `tr("…")` and add matching entries in the affected variant's `pl.py`. Preserve formatting placeholders and spaces.
- Use stable action IDs for menu logic. Check both languages, EXIT navigation and persistence after reopening.
- Keep network operations off the UI thread. Use synthetic data for tests and omit tokens, personal details, private URLs and unredacted logs from all contributions.
- Keep changes focused. Every release must update both READMEs and both installation guides on main. Follow the [release checklist](docs/RELEASING.md).
