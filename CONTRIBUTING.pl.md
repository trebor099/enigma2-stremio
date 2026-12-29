# Współtworzenie Stremio PL

[English](CONTRIBUTING.md) | **Polski**

Zgłaszaj pomysły i błędy w [Issues](https://github.com/trebor099/enigma2-stremio/issues). Aby zaproponować kod, utwórz fork repozytorium i gałąź na podstawie main, a następnie otwórz Pull Request po angielsku. Opisz zmiany i sposób ich sprawdzenia.

## Budowanie i testy

W katalogu głównym repozytorium uruchom w Pythonie 3:

```sh
sh test.sh
python3 build.py
```

Pakiety Python 3 i Legacy powstają w katalogach dist/ oraz dist/legacy/. Testy symulują Enigmę2. Przy testach fizycznych podaj model dekodera, system, wersję Pythona, odtwarzacz i wynik testów obrazu oraz dźwięku dla MKV i MP4.

## Kod i tłumaczenia

- Pisz kod, komentarze i dokumentację techniczną po angielsku. Teksty interfejsu umieszczaj w tr("…"), a tłumaczenia w pl.py odpowiedniego wariantu. Zachowuj znaczniki formatowania.
- Sprawdzaj oba języki, powrót z menu i zapamiętywanie ustawień.
- Operacje sieciowe wykonuj poza wątkiem interfejsu. Stosuj syntetyczne dane testowe i nie publikuj tokenów, prywatnych adresów ani niesprawdzonych logów.
- Przy każdym wydaniu zaktualizuj oba README i obie instrukcje instalacji na main. Postępuj według [listy kontrolnej wydania](docs/RELEASING.md#polski).
