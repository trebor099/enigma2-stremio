# Stremio PL 0.4.3 • instalacja i obsługa

[Strona projektu](README.md) · [Wydanie v0.4.3](https://github.com/trebor099/enigma2-stremio/releases/tag/v0.4.3)

## 1. Przygotowanie dekodera

Potrzebujesz OpenPLi 10 z Pythonem 3, dostępu SSH i adresu IP dekodera. Adres sprawdzisz w ustawieniach sieci Enigma2. Przed zmianami wykonaj kopię ustawień dekodera. Jeśli aktualizujesz wtyczkę, zamknij ją. Konfiguracja w katalogu `/etc/enigma2` pozostanie na miejscu.

**Na komputerze** pobierz na komputer  `StremioPL_0.4.3_all.ipk` i wgraj pakiet na dekoder do katalogu /tmp.

opkg update
opkg install /tmp/StremioPL_0.4.3_all.ipk
opkg list-installed | grep '^enigma2-plugin-extensions-stremiopl '

### Dodatkowe odtwarzacze

4097 to tryb domyślny. Przed testem 5001 lub 5002 sprawdź, czy obraz oferuje ServiceApp i odpowiedni odtwarzacz.

```sh
opkg list-installed | grep -E '^(enigma2-plugin-systemplugins-serviceapp|gstplayer|exteplayer3) '
opkg list | grep -E '^(enigma2-plugin-systemplugins-serviceapp|gstplayer|exteplayer3) '
```

Jeżeli pakiety są dostępne, brakujące składniki możesz doinstalować na dekoderze.

```sh
opkg install enigma2-plugin-systemplugins-serviceapp gstplayer exteplayer3
```

Po instalacji i po zakończeniu nagrań wybierz w menu zasilania **Restart interfejsu graficznego**. Następnie otwórz **Menu → Wtyczki → Stremio PL**. Sprawdź najpierw próbki lokalne.

## 3. Konto Real-Debrid

Do testu lokalnego, katalogu i wyszukiwania nie potrzeba tokena. Do obsługi źródeł RD potrzebne jest własne aktywne konto. Jeśli konto jest już skonfigurowane, przejdź do kontroli połączenia.

Pobierz token z [panelu Real-Debrid](https://real-debrid.com/apitoken). Na dekoderze, w interaktywnej sesji SSH, utwórz plik w katalogu /etc/enigma2 plik stremiopl.token i wpisz token real-debrid.

Nadaj plikowi uprawnienia 600. Klucz jest przechowywany lokalnie w postaci jawnej. Chroń dostęp SSH i kopie ustawień.

```sh
chmod 600 /etc/enigma2/stremiopl.token
```

Na ekranie głównym wybierz **Sprawdź połączenie z Real-Debrid**. Nie wysyłaj nikomu tokena ani wyników polecenia wyświetlającego jego zawartość.

### Torrentio RD

W trybie klasycznym wtyczka pyta Torrentio o źródła i obsługuje konto bezpośrednio przez API RD. Po wybraniu **Włącz Torrentio RD** i potwierdzeniu zgody klucz RD jest wysyłany w adresie żądania HTTPS do zewnętrznego serwisu `torrentio.strem.fun`. Adres może trafić do logów usługi. Włącz tę opcję tylko wtedy, gdy ufasz dostawcy. Wyłączenie dodatku przywraca tryb klasyczny.

- **[RD+]** oznacza źródło wskazane przez dodatek jako gotowe. Dostępność może się zmienić.
- **[RD download]** wymaga potwierdzenia zlecenia pobrania. Po przygotowaniu pliku odśwież listę źródeł.
- W trybie klasycznym wybór źródła z jednym filmem automatycznie zleca pobranie. Przy kilku plikach wybierz właściwy i naciśnij OK. EXIT kończy oczekiwanie we wtyczce, zadanie może pozostać w RD.

## 4. Obsługa pilotem

| Przycisk | W katalogu | Podczas odtwarzania |
|---|---|---|
| OK | Otwórz pozycję lub potwierdź wybór | Funkcja odtwarzacza Enigmy |
| EXIT | Wróć lub zakończ oczekiwanie | Wyjdź i zapisz pozycję |
| Zielony | Wyszukaj film albo serial | Zależnie od konfiguracji OpenPLi |
| Niebieski | Przełącz 4097 → 5001 → 5002 | Zmień tryb po powrocie na listę |
| Czerwony | Na liście źródeł RD lub plików sprawdź ostatni link po próbie | Parametry obrazu, liczba ścieżek audio i czas |
| Żółty | Wskazówka dotycząca audio | Natywny wybór audio w OpenPLi |
| SUBTITLE | — | Menu napisów |

**Audio.** Jeżeli obraz jest widoczny, a dźwięku brak, przed uruchomieniem pliku przełącz tryb niebieskim przyciskiem na 5001 (GstPlayer). Na testowym SF8008 pomogło to przy odtwarzaniu MKV. Tryb 5002 wymaga ExtePlayer3. Wersja 0.4.3 pokazuje wszystkie tryby niezależnie od zainstalowanych pakietów i zaczyna od 4097. Lektor musi być dostępny w ścieżce audio materiału.

**Napisy.** Podczas odtwarzania naciśnij SUBTITLE. Wybierz napisy wbudowane, pobieranie polskich napisów do filmu lub lokalny plik SRT/VTT z `/tmp`, `/media/hdd/napisy` albo `/media/usb/napisy`. Dla napisów zewnętrznych można zmieniać przesunięcie co 0,5 s. Wyszukiwanie online dotyczy filmów. Pliki w `/tmp` mogą zniknąć po restarcie.

**Wznawianie.** Po minimum 10 s oglądania wyjdź przez EXIT lub STOP. Przy następnym otwarciu wybierz kontynuację lub odtwarzanie od początku. Zapis działa oddzielnie dla filmów i odcinków. Wtyczka zapisuje też postęp co około minutę w `/etc/enigma2/stremiopl.resume.json`. Wznawianie wymaga obsługi przewijania. Inna wersja montażowa filmu może mieć inną oś czasu.

## 5. Rozwiązywanie problemów

| Objaw | Co sprawdzić |
|---|---|
| Brak wtyczki w menu | Sprawdź wynik instalacji i wersję Pythona. Zrestartuj GUI. |
| Czarny ekran lub szybki powrót | Zacznij od testu lokalnego. Porównaj ten sam odtwarzacz i obydwa kontenery. Czerwonym sprawdź parametry, potem odpowiedź HTTP po powrocie. |
| Brak źródeł z oznaczeniem RD | Sprawdź nagłówek ekranu głównego, wybrany tryb, token i filtry. |
| HTTP 401 albo RD 8 | Sprawdź ważność tokena i uprawnienia pliku. |
| HTTP 429 albo RD 34 | Zaczekaj do końca wskazanej przerwy. Nie ponawiaj wielokrotnie żądania. |
| HTTP 451 albo RD 35 | Usługa odmawia dostępu z powodów prawnych. RD 35 oznacza blokadę prawnoautorską. W razie pomyłki skontaktuj się z dostawcą. |
| Archiwum RAR | Wtyczka nie rozpakowuje archiwów. |
| Brak polskich napisów | Sprawdź dostępne wersje napisów i wypróbuj własny plik SRT. |

## Testy

Na każdym urządzeniu zapisz model, wersję systemu, wersję wtyczki i podłączenie audio. Dla każdej próby zanotuj obraz, dźwięk i wynik powrotu do menu. Jeśli odtwarzacz nie jest zainstalowany, zaznacz to osobno.

| Tryb | MKV H.264 + AAC | MP4 H.264 + AAC |
|---|---|---|
| 4097 | do sprawdzenia | do sprawdzenia |
| 5001 | do sprawdzenia | do sprawdzenia |
| 5002 | do sprawdzenia | do sprawdzenia |

W próbkach powinny być widoczne kolorowe pasy i ruchomy prostokąt. Co sekundę słychać sygnał. Test lokalny nie sprawdza połączenia HTTPS ani HEVC, HDR czy dźwięku wielokanałowego.

Na materiale dostępnym do odtworzenia sprawdź również wyszukiwanie, plakat po szybkim przewijaniu listy, język audio, napisy, pauzę, przewijanie, wznowienie po EXIT oraz powrót do telewizji. [Zgłoś wynik](https://github.com/trebor099/enigma2-stremio/issues/new). Usuń identyfikatory konta i adresy strumieni ze zdjęć oraz logów.

## Usunięcie wtyczki

Zamknij wtyczkę. W sesji SSH dekodera wykonaj

```sh
opkg remove enigma2-plugin-extensions-stremiopl
```

Po zakończeniu nagrań zrestartuj GUI. Pliki użytkownika pozostają w `/etc/enigma2`. Przy przekazywaniu urządzenia innej osobie usuń zapisany token, stan integracji, filtry i historię po sprawdzeniu ich nazw, a klucz unieważnij w panelu usługi.
