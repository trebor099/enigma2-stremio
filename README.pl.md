# Stremio PL dla Enigma2

[English](README.md) | **Polski**

Stremio PL to niezależna wtyczka Enigma2 do przeglądania filmów i seriali oraz odtwarzania obsługiwanych strumieni Real-Debrid przez Torrentio. Projekt nie jest powiązany ze Stremio, Torrentio ani Real-Debrid.

## Testowa wersja 0.7.0

Niezależne wydania Python 3 oraz Python 2.7 Legacy: [instalator automatyczny i instrukcja](INSTRUKCJA.md), [ograniczenia Legacy](LEGACY.pl.md). Stabilne wydanie 0.6.6 pozostaje zalecane.

## Funkcje

- Katalog filmów i seriali, wyszukiwanie oraz plakaty.
- Połączenie i odłączenie Torrentio RD oraz test konta.
- Interfejs po angielsku lub polsku. Wybór w Settings → Language.
- Sprawdzanie wersji i instalowanie aktualizacji z GitHuba przy użyciu pilota.
- Lokalne testy MKV i MP4, wybór trybu odtwarzacza oraz wznawianie odtwarzania.
- Wybór audio i napisów, w tym wyszukiwanie napisów online według preferencji.

- Konfigurowalne języki napisów i audio (domyślnie język dekodera).
- Dodatki Stremio przez manifest.json: zgodne źródła HTTPS, włączanie, wyłączanie, testowanie i usuwanie.

- Opcjonalny dwujęzyczny panel WWW przez **OpenWebif → Dodatki → StremioPL** (HTTPS) lub uwierzytelniony tunel SSH; podgląd zapisanej konfiguracji i zarządzanie dodatkami bez ujawniania kluczy API, instalowanie aktualizacji i restart GUI.

## Instalacja i aktualizacja

Zobacz [wymagane pakiety i zalecane odtwarzacze](INSTRUKCJA.md#wymagane-pakiety). Pakiet IPK deklaruje zależności obsługiwane przez opkg.

[Pobierz wersję stabilną 0.6.6](https://github.com/trebor099/enigma2-stremio/releases/tag/v0.6.6) lub wykonaj polecenia z [polskiej instrukcji instalacji](INSTRUKCJA.md). Pakiet można pobrać i zainstalować bezpośrednio przez SSH. Od wersji 0.4.7 kolejne aktualizacje można instalować w ustawieniach wtyczki.

## Rozwój projektu

Zachęcamy do zgłaszania błędów, pomysłów i zmian. Przeczytaj [poradnik dla współtwórców](CONTRIBUTING.pl.md). Testy uruchamiane przez `sh test.sh` symulują komponenty Enigma2. Weryfikacja na dekoderze pozostaje niezbędna.

Korzystaj wyłącznie z materiałów, do których masz uprawnienia. Dostępność zależy od zewnętrznych usług.
