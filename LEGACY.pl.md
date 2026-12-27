# StremioPL Legacy 0.7.0 (eksperymentalna)

[English](LEGACY.md) · [Instalacja standardowa](INSTRUKCJA.md)

Wersja Python 2.7 jest rozwijana niezależnie od wersji Python 3. Kod znajduje się w `legacy/StremioPL`. Oba pakiety instalują się w tym samym katalogu rozszerzenia Enigma2; nie instaluj obu. Nazwy plików ustawień, dodatków i zakładek pozostają takie same.

- Minimum: Python 2.7.9 z weryfikowanym HTTPS i działającym magazynem certyfikatów CA; preferowany Python 2.7.18.
- Cel testów: OpenATV 6.4 i inne odbiorniki z Pythonem 2.7. Nie potwierdzono jeszcze działania na fizycznym dekoderze.
- Menu telewizyjne: angielski domyślnie, polski do wyboru. Do testów włączono katalog, wyszukiwarkę, okładki, odcinki IMDb, skonfigurowane dodatki z bezpośrednimi linkami HTTPS, dotychczasową integrację RD, lokalne próbki, preferencje audio/napisów i wznawianie.
- Brak panelu OpenWebif, oddzielnego WWW i aktualizacji pilotem w Legacy. Aktualizacja przez SSH. Nie ma silnika torrentów. Korzystaj z materiałów, do których masz uprawnienia.
- Python 2.7 i stare biblioteki TLS nie otrzymują poprawek. Nie wystawiaj starego dekodera do Internetu, nie wyłączaj weryfikacji HTTPS. W razie problemów z TLS użyj wspieranego obrazu.

Zależności: `enigma2 python-core python-json python-twisted-core python-netclient python-crypt python-compression ca-certificates`. Opcjonalnie ServiceApp, gstplayer, exteplayer3. Dostępność i nazwy zależą od feedów obrazu. Instalator nie zmienia feedów ani systemowego Pythona. Opkg instaluje brakujące zależności; przy niedostępnym feedzie próbuje użyć dostępnych indeksów.

## Instalacja i aktualizacja

Zobacz [INSTRUKCJA.md](INSTRUKCJA.md). Automatyczny instalator uruchom na dekoderze, nie komputerze. Rozpoznaje Pythona używanego przez Enigmę2; gdy nie można tego sprawdzić, wybiera wyłącznie jedyną dostępną wersję główną. Niejednoznaczne środowisko zostanie odrzucone. GUI uruchom ponownie dopiero po poprawnej instalacji i zakończeniu nagrań.

## Testy

W katalogu źródeł: `PYTHONPATH=legacy python2.7 -B tests/test_legacy070.py`. Testy wykonane przy użyciu Pythona 3 nie potwierdzają działania pod Pythonem 2.7. W zgłoszeniu podaj model, wersję systemu, Pythona, wynik opkg i testów lokalnych. Usuń prywatne adresy feedów, tokeny i adresy manifestów.
