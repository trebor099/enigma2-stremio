# Stremio PL dla Enigma2

[English](README.md) | **Polski**

Stremio PL to niezależna wtyczka Enigma2 do przeglądania filmów i seriali oraz odtwarzania obsługiwanych strumieni Real-Debrid przez Torrentio. Projekt nie jest powiązany ze Stremio, Torrentio ani Real-Debrid.

**Wersja testowa.** Podczas prac wykorzystywano Octagona SF8008 z OpenPLi 10. Zgodność z OpenATV wymaga weryfikacji na dekoderze. Dostępne funkcje zależą od modelu, systemu, zainstalowanych odtwarzaczy i kodeków.

## Funkcje

- Katalog filmów i seriali, wyszukiwanie oraz plakaty.
- Połączenie i odłączenie Torrentio RD oraz test konta.
- Interfejs po angielsku lub polsku. Wybór w Settings → Language.
- Sprawdzanie wersji i instalowanie aktualizacji z GitHuba przy użyciu pilota.
- Lokalne testy MKV i MP4, wybór trybu odtwarzacza oraz wznawianie odtwarzania.
- Wybór audio i napisów, w tym wyszukiwanie polskich napisów online.

## Instalacja i aktualizacja

Zobacz [wymagane pakiety i zalecane odtwarzacze](INSTRUKCJA.md#wymagane-pakiety). Pakiet IPK deklaruje zależności obsługiwane przez opkg.

[Pobierz wersję testową 0.4.9](https://github.com/trebor099/enigma2-stremio/releases/tag/v0.4.9) lub wykonaj polecenia z [polskiej instrukcji instalacji](INSTRUKCJA.md). Pakiet można pobrać i zainstalować bezpośrednio przez SSH. Od wersji 0.4.7 kolejne aktualizacje można instalować w ustawieniach wtyczki.

## Rozwój projektu

Zachęcamy do zgłaszania błędów, pomysłów i zmian. Przeczytaj [poradnik dla współtwórców](CONTRIBUTING.pl.md). Testy uruchamiane przez `sh test.sh` symulują komponenty Enigma2. Weryfikacja na dekoderze pozostaje niezbędna.

Korzystaj wyłącznie z materiałów, do których masz uprawnienia. Dostępność zależy od zewnętrznych usług.
