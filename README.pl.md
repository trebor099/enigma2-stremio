# Stremio PL dla Enigma2

[English](README.md) | **Polski**

Niezależna dwujęzyczna wtyczka Enigma2 do przeglądania filmów i seriali oraz odtwarzania zgodnych strumieni ze skonfigurowanych dodatków Stremio. Projekt nie jest powiązany ze Stremio, Torrentio, Real-Debrid ani TMDB. Korzystaj z materiałów, do których masz uprawnienia.

## Aktualne wydania — 0.8.0 (testowe)

| Wariant | Środowisko | Najnowsze wydanie testowe | Kod źródłowy |
|---|---|---|---|
| Standardowy | Python 3.8+ | [0.8.0](https://github.com/trebor099/enigma2-stremio/releases/tag/v0.8.0) | [StremioPL/](StremioPL/) |
| Legacy | Python 2.7.9+ (zalecany 2.7.18) | [0.8.0](https://github.com/trebor099/enigma2-stremio/releases/tag/legacy-v0.8.0) | [legacy/StremioPL/](legacy/StremioPL/) |

Poprzednie [wydanie stabilne 0.6.6](https://github.com/trebor099/enigma2-stremio/releases/tag/v0.6.6) pozostaje dostępne dla Pythona 3. Wersja 0.8.0 to wydanie testowe obu wariantów. Testy automatyczne Python 2.7/3, sumy kontrolne instalatorów i pobieranie opisów TMDB PL/EN zakończyły się pomyślnie; testy 0.8.0 na fizycznych dekoderach nadal są wymagane. OpenPLi 10 jest środowiskiem rozwoju Python 3, a OpenATV 6.4 celem testów Legacy. Nie instaluj obu pakietów na jednym obrazie systemu.

Pakiety do ewentualnego powrotu: [Python 3 0.7.5](https://github.com/trebor099/enigma2-stremio/releases/tag/v0.7.5) oraz [Legacy 0.7.7](https://github.com/trebor099/enigma2-stremio/releases/tag/legacy-v0.7.7). Wcześniejsze zastąpione wydania są wycofane; historia kodu pozostaje w Git.

## Funkcje

- Katalog filmów i seriali, wyszukiwanie, plakaty i wybór odcinków.
- Karta informacji (żółty na liście tytułów): opis, rok, gatunek, czas trwania, ocena, reżyser i obsada, gdy dane są dostępne. Metadane TMDB w PL/EN, z oznaczonym angielskim opisem zapasowym z Cinemeta.
- Kontynuuj oglądanie i Historia oglądania. Oddzielny postęp dla każdego odcinka, [OK] obejrzany / [>] rozpoczęty, ręczna zmiana statusu i wybór pierwszego nieobejrzanego odcinka. Automatyczny status po 90% znanej długości.
- Interfejs po angielsku (domyślnie) lub polsku. Niezależny język napisów i preferowanego audio, domyślnie zgodny z językiem dekodera.
- Zaufane manifesty Stremio ze zgodnymi bezpośrednimi źródłami HTTPS, opcjonalne połączenie Real-Debrid i test konta. Brak wbudowanego silnika torrentów.
- Lokalne testy MKV/MP4, wybór odtwarzacza, wznawianie, wybór audio i EXIT podczas ładowania.
- Aktualizacje pilotem z GitHuba w obu wariantach, z oddzielnymi kanałami wydań.
- Opcjonalny dwujęzyczny panel WWW przez OpenWebif → Dodatki → StremioPL (HTTPS) lub tunel SSH, w tym aktualizacja i restart GUI (**tylko Python 3**).

## Instalacja i aktualizacja

Uruchom na dekoderze przez SSH jako root. Instalator automatyczny wykrywa Pythona używanego przez Enigmę2, weryfikuje sumę SHA-256 pakietu, instaluje wymagane zależności przez opkg i kontroluje zainstalowaną wersję. Nie podmienia systemowego Pythona ani nie zmienia feedów.

```sh
cd /tmp &&
wget -O stremiopl-install.sh https://raw.githubusercontent.com/trebor099/enigma2-stremio/main/install.sh &&
sh /tmp/stremiopl-install.sh
```

Po instalacji i zakończeniu nagrań zrestartuj GUI Enigma2. Aktualizacja z Python 3 0.7.5 lub Legacy 0.7.6+ jest dostępna w **Ustawienia → Sprawdź aktualizacje**.

- [Polska instrukcja instalacji](INSTRUKCJA.md) · [English guide](INSTALL.md)
- [Wymagania i ograniczenia Legacy](LEGACY.pl.md) · [Historia zmian](CHANGELOG.md) · [Wszystkie wydania](https://github.com/trebor099/enigma2-stremio/releases)

## Rozwój projektu

Zachęcamy do zgłaszania błędów, pomysłów i zmian. Zobacz [poradnik dla współtwórców](CONTRIBUTING.pl.md). Polecenie `python3 build.py` tworzy oba pakiety; `sh test.sh` weryfikuje aktualne pakiety i dokumentację. Testy automatyczne symulują komponenty Enigma2 i nie zastępują testów na dekoderach. [Zgłoś błąd](https://github.com/trebor099/enigma2-stremio/issues/new), podając model, obraz systemu, wersję Pythona i zanonimizowane logi.

[Lista kontrolna wydania](docs/RELEASING.md#polski) · [Uwagi do testów](tests/README.md)
