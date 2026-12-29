# Changelog / Historia zmian

## 0.8.0 — Python 3 and Legacy (test)

[Python 3](https://github.com/trebor099/enigma2-stremio/releases/tag/v0.8.0) · [Legacy](https://github.com/trebor099/enigma2-stremio/releases/tag/legacy-v0.8.0)

## Polski

Wydanie testowe dla Pythona 2.7 i 3. Żółty przycisk na liście filmów i seriali otwiera kartę informacji w języku wtyczki. Dane pobierane są na żądanie z publicznego dodatku TMDB (tmdb.elfhosted.com) po IMDb ID. Przy braku opisu używany jest zapasowy opis Cinemeta (EN), oznaczony źródłem. Dostępność i kompletność tłumaczeń zależy od dostawcy. TMDB is used for metadata; this product is not endorsed or certified by TMDB.

Nowe menu **Kontynuuj oglądanie** i **Historia oglądania**. [OK] oznacza obejrzany, [>] rozpoczęty. Dla odcinków czerwony przycisk wybiera pierwszy nieobejrzany. Karta informacji: czerwony zmienia status, OK wybiera źródło lub odcinki, EXIT wraca, strzałki przewijają. Obejrzane jest oznaczane po osiągnięciu 90% znanej długości. Przerwanie ładowania nie oznacza filmu jako obejrzanego. Jeśli długość jest nieznana, można oznaczyć ręcznie. Historia na dekoderze: /etc/enigma2/stremiopl.watched.json; pozycje w dotychczasowym pliku stremiopl.resume.json. Wcześniejsze zakładki bez nazw mogą widnieć jako IMDb ID.

Podczas odtwarzania żółty nadal wybiera audio. Aktualizacja pilotem z wersji 0.7.5 Python 3 i 0.7.6+ Legacy.

## English

Test release for Python 2.7 and 3. Yellow on a title list opens a scrollable information card in the plugin language. Metadata is fetched on demand from the public TMDB add-on (tmdb.elfhosted.com) using IMDb IDs, with a labeled English Cinemeta fallback when unavailable. Availability and translations depend on the provider. This product uses TMDB metadata but is not endorsed or certified by TMDB.

New Continue watching and Watch history menus. [OK] means watched, [>] means started. Red in the episode list selects the first unwatched episode. On the information card, red toggles watched status, OK selects sources/episodes, EXIT returns, arrows scroll. A title is marked watched once 90% of a known duration is reached; unknown duration can be marked manually. History is saved locally in /etc/enigma2/stremiopl.watched.json, with existing resume bookmarks preserved. Old unnamed bookmarks may appear by IMDb ID.

Yellow still selects audio during playback. Update from Settings on Python 3 0.7.5 and Legacy 0.7.6+.

### SSH
```sh
cd /tmp &&
wget -O stremiopl-install.sh https://raw.githubusercontent.com/trebor099/enigma2-stremio/main/install.sh &&
sh /tmp/stremiopl-install.sh
```

## Retained rollback releases / Zachowane poprzednie wydania

- [0.7.5 Python 3](https://github.com/trebor099/enigma2-stremio/releases/tag/v0.7.5)
- [0.7.7 Legacy](https://github.com/trebor099/enigma2-stremio/releases/tag/legacy-v0.7.7)
- [0.6.6 stable Python 3](https://github.com/trebor099/enigma2-stremio/releases/tag/v0.6.6)
- [All releases / Wszystkie wydania](https://github.com/trebor099/enigma2-stremio/releases)
