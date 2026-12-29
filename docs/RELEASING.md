# Release checklist / Lista kontrolna wydania

**English** | [Polski](#polski)

Keep `main` as the current shared source for both editions, not a collection of old installers. Historical versions belong in GitHub Releases and their tags. Do not overwrite assets or rewrite published tags.

Before publishing any release:

1. Update the version in the affected source directory: `StremioPL/version.py` (Python 3), `legacy/StremioPL/version.py` (Python 2.7), or both. Preserve independent release channels.
2. Update the planned release links and feature descriptions in **README.md, README.pl.md, INSTALL.md and INSTRUKCJA.md** on main. Update LEGACY.md and LEGACY.pl.md if Legacy support changes, plus CHANGELOG.md.
3. Set both runtime-specific versions in `packaging/install-tail.sh` (leave the unchanged variant at its existing version); regenerate `install.sh` from the exact header and the two packaging files:
   ```sh
   (printf '#!/bin/sh\n'; cat packaging/detect-python.sh packaging/install-tail.sh) > install.sh
   ```
4. Build packages with `python3 build.py`. Copy the current packages and corresponding SHA256SUMS from dist/ and dist/legacy/ to release-assets/ and release-assets/legacy/. Remove the superseded package copies from main, not from already published Releases.
5. Run `sh test.sh`, the packaged Python 2.7 CI tests, and all relevant physical receiver tests. Document test limitations; never mark an untested build stable. See tests/README.md for known test gaps.
6. Publish `vX.Y.Z` (Python 3) or `legacy-vX.Y.Z` (Python 2.7) as separate GitHub Releases with the correctly named IPK and SHA256SUMS and bilingual notes. Verify downloads and updater channel selection. Merge the exact tested source and all updated docs into main, and verify the four main-branch documents. Keep the current and previous release per runtime plus the latest stable release for rollback. Remove obsolete release assets/tags only after confirming the retention list; delete merged release branches after publication. Do not rewrite commit history.

## Polski

Gałąź main zawiera aktualny kod obu wariantów. Archiwalne instalatory pozostają w GitHub Releases i tagach, nie w katalogu głównym. Nie nadpisuj opublikowanych plików ani tagów.

Przy każdej nowej wersji:

1. Zmień numer we właściwym pliku version.py (Python 3 lub Legacy 2.7); zachowaj oddzielne kanały.
2. Obowiązkowo zaktualizuj **README.md, README.pl.md, INSTALL.md i INSTRUKCJA.md** na main: nowe numery i linki, funkcje, komendy i wymagania. W razie zmian Legacy popraw również LEGACY.md i LEGACY.pl.md; dopisz CHANGELOG.md.
3. Zaktualizuj oba numery w packaging/install-tail.sh, pozostawiając numer niezmienianego wariantu. Wygeneruj install.sh poleceniem z punktu 3 powyżej.
4. Zbuduj pakiety poleceniem python3 build.py i skopiuj aktualne IPK oraz SHA256SUMS do odpowiednich katalogów release-assets. Usuń zastąpione kopie z main, nie z już opublikowanych wydań.
5. Uruchom sh test.sh, testy pakietu na Pythonie 2.7 w CI i właściwe testy na dekoderach. Opisz ograniczenia; nie oznaczaj nieprzetestowanego wydania jako stabilne.
6. Opublikuj oddzielne wydania vX.Y.Z (Python 3) i/lub legacy-vX.Y.Z (Python 2.7) z właściwym IPK, sumą kontrolną i opisem PL/EN. Sprawdź pobieranie i wybór kanału aktualizacji. Połącz zweryfikowany kod i dokumentację z main oraz sprawdź cztery wymagane pliki. Zachowaj aktualne i poprzednie wydanie każdego wariantu oraz najnowsze wydanie stabilne do ewentualnego powrotu. Usuwaj zastąpione wydania i tagi dopiero po potwierdzeniu listy zachowywanych wersji; usuwaj połączone gałęzie wydawnicze. Nie przepisuj historii commitów.
