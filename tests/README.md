# Testy deweloperskie

Uruchom z katalogu głównego repozytorium:

```sh
sh test.sh
```

Skrypt uruchamia zestawy `check`, `test35`, `test40` i `test43`. Pozostałe skrypty są dostępne do dodatkowych kontroli. Katalog `tests/` nie jest częścią pakietu IPK.

## Diagnostyka na tunerze

Pliki `StremioPL/test.mkv` i `StremioPL/test.mp4` są zasobami funkcji `localtest` w interfejsie wtyczki. Muszą pozostać w katalogu wtyczki i w pakiecie IPK, dopóki ta funkcja z nich korzysta.

## Bezpieczeństwo

Nie zapisuj w repozytorium rzeczywistych tokenów, danych kont, prywatnych konfiguracji tunerów ani logów. Do testów stosuj dane syntetyczne. Przed publikacją sprawdź również historię Git.
