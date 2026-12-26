# Stremio PL dla Enigma2

**0.4.3 · prywatna wersja testowa · OpenPLi 10**

[Instalator IPK i suma SHA-256](https://github.com/trebor099/enigma2-stremio/releases/tag/v0.4.3) · [Instrukcja instalacji i obsługi](INSTRUKCJA.md) · [Zgłoszenia](https://github.com/trebor099/enigma2-stremio/issues)

Wtyczka uruchamia się z menu Enigma2. Pozwala wyszukiwać filmy i seriale, przeglądać plakaty, wybierać źródła, ścieżki audio i napisy oraz wznawiać oglądanie. Działa bez Kodi i domowego serwera. To niezależny projekt z polskim interfejsem. Nie synchronizuje konta ani historii z aplikacją Stremio.

## Pierwszy test

Po instalacji wybierz **Menu → Wtyczki → Stremio PL → Test lokalny MKV i MP4**. Zacznij od trybu 4097. Dwie 12-sekundowe próbki zawierają ten sam obraz H.264 i dźwięk AAC. Test działa bez konta i internetu.

| Dekoder | Środowisko | Stan |
|---|---|---|
| Octagon SF8008 | OpenPLi 10, Python 3.12.15, ARMv7 | Podczas rozwoju potwierdzono działanie katalogów i odtwarzanie z dźwiękiem w trybie 5001. Pełne testy 0.4.3 w toku. |
| Zgemma H9SE | OpenPLi 10, Python 3.12.15, ARMv7 | Sprawdzono środowisko. Odtwarzanie wymaga testu. |
| Inne modele | Enigma2 z Pythonem 3 | Brak potwierdzenia. Oznaczenie pakietu `all` nie gwarantuje obsługi kodeków ani zgodności interfejsu. |

## Zasady testów

Używaj materiałów, do których masz uprawnienia. Projekt nie dostarcza filmów komercyjnych, kont ani kluczy. Funkcje sieciowe zależą od dostępności zewnętrznych usług. Przed włączeniem Torrentio RD przeczytaj [informacje o przekazywaniu klucza](INSTRUKCJA.md#torrentio-rd).

W zgłoszeniach podaj model, wersję OpenPLi, wersję wtyczki, tryb odtwarzania i kroki odtworzenia błędu. Usuń tokeny, prywatne adresy URL i dane konta. Nie dodawaj kopii katalogu konfiguracyjnego dekodera.

## Praca ze źródłami

W katalogu głównym repozytorium na macOS lub Linuksie z Pythonem 3.9 lub nowszym wykonaj

```sh
sh test.sh
python3 build.py
```

Skrypt tworzy `dist/StremioPL_0.4.3_all.ipk` z jawnej listy modułów i dwóch próbek. Sumę kontrolną z wydania porównuj z pobranym instalatorem. Przy lokalnej kompilacji sposób pakowania może zmienić sumę całego archiwum.

Testy korzystają z symulacji Enigmy i odpowiedzi usług. Sprawdzają m.in. wybór źródeł, przekierowania, błędy API, układ ekranu, napisy i wznowienie. Pilot, dźwięk, dekodowanie i przewijanie sprawdzamy na sprzęcie według [listy kontrolnej](INSTRUKCJA.md#testy).
