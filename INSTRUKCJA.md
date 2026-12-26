# Stremio PL 0.4.3 • instalacja i obsługa

[Strona projektu](README.md) · [Wydanie v0.4.3](https://github.com/trebor099/enigma2-stremio/releases/tag/v0.4.3)

## 1. Przygotowanie dekodera

Potrzebujesz OpenPLi 10 z Pythonem 3, dostępu SSH i adresu IP dekodera. Adres sprawdzisz w ustawieniach sieci Enigma2. Przed zmianami wykonaj kopię ustawień dekodera. Jeśli aktualizujesz wtyczkę, zamknij ją. Konfiguracja w katalogu `/etc/enigma2` pozostanie na miejscu.

**Na komputerze** zaloguj się na konto GitHub z dostępem do repozytorium. W wydaniu rozwiń sekcję **Assets** i pobierz do folderu Pobrane oba pliki, `StremioPL_0.4.3_all.ipk` i `SHA256SUMS`. Archiwa Source code służą do pracy nad kodem.

**Na Macu** otwórz Terminal. Użyj poniższych poleceń, zastępując przykładowy adres adresem swojego dekodera.

```sh
cd ~/Downloads
shasum -a 256 -c SHA256SUMS
```

Kontynuuj tylko po wyniku `StremioPL_0.4.3_all.ipk: OK`. Oczekiwana suma SHA-256 to `34875be04867e2a2f10ccdb57216844da39e0cb53426fbb31d8db17341cb1396`.

```sh
DEKODER=192.0.2.10
scp -O StremioPL_0.4.3_all.ipk "root@$DEKODER:/tmp/"
ssh "root@$DEKODER"
```

Przy pierwszym połączeniu zweryfikuj tożsamość dekodera. W systemie Windows możesz przesłać plik IPK do `/tmp/` programem WinSCP w trybie SCP i otworzyć sesję SSH.

## 2. Instalacja lub aktualizacja

**W sesji SSH dekodera** sprawdź, z którym urządzeniem się łączysz.

```sh
cat /proc/stb/info/model
cat /etc/issue
python3 --version
command -v opkg
```

Dla opisywanych urządzeń oczekuj `sf8008` lub `h9se`. Brak polecenia `opkg` to powód do sprawdzenia hosta i systemu przed dalszą instalacją.

```sh
opkg update
opkg install /tmp/StremioPL_0.4.3_all.ipk
opkg list-installed | grep '^enigma2-plugin-extensions-stremiopl '
```

Oczekiwany numer wersji to **0.4.3**. W razie błędów zależności sprawdź repozytoria obrazu. Nie wymuszaj instalacji. Wtyczka używa Enigmy2, Pythona 3, JSON i Twisted. Plakaty wyświetla przez ePicLoad.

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

Pobierz token z [panelu Real-Debrid](https://real-debrid.com/apitoken). Na dekoderze, w interaktywnej sesji SSH, uruchom polecenie poniżej. Wklej token dopiero po wyświetleniu pytania. Znaki będą ukryte. Polecenie nie nadpisze istniejącego pliku.

```sh
python3 -c '
import os, termios
path="/etc/enigma2/stremiopl.token"
old=termios.tcgetattr(0)
new=termios.tcgetattr(0)
new[3] &= ~termios.ECHO
try:
    termios.tcsetattr(0,termios.TCSADRAIN,new)
    token=input("Token RD (ukryty): ").strip()
finally:
    termios.tcsetattr(0,termios.TCSADRAIN,old)
    print()
if not token or not token.isascii() or any(c.isspace() for c in token):
    raise SystemExit("Sprawdź token.")
with os.fdopen(os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),"w") as f:
    f.write(token)
print("Zapisano token.")
'
```

Jeśli brakuje modułu termios, użyj zaufanego edytora na dekoderze i nadaj plikowi uprawnienia 600. Klucz jest przechowywany lokalnie w postaci jawnej. Chroń dostęp SSH i kopie ustawień.

```sh
chmod 600 /etc/enigma2/stremiopl.token
```

Na ekranie głównym wybierz **Sprawdź połączenie z Real-Debrid**. Nie wysyłaj nikomu tokena ani wyników polecenia wyświetlającego jego zawartość.

### Torrentio RD

W trybie klasycznym wtyczka pyta Torrentio o źródła i obsługuje konto bezpośrednio przez API RD. Po wybraniu **Włącz Torrentio RD** i potwierdzeniu zgody klucz RD jest wysyłany w adresie żądania HTTPS do zewnętrznego serwisu `torrentio.strem.fun`. Adres może trafić do logów usługi. Włącz tę opcję tylko wtedy, gdy ufasz dostawcy. Wyłączenie dodatku przywraca tryb klasyczny.

- **[RD+]** oznacza źródło wskazane przez dodatek jako gotowe. Dostępność może się zmienić.
- **[RD download]** wymaga potwierdzenia zlecenia pobrania. Po przygotowaniu pliku odśwież listę źródeł.
- W trybie klasycznym wybór źródła z jednym filmem automatycznie zleca pobranie. Przy kilku plikach wybierz właściwy i naciśnij OK. EXIT kończy oczekiwanie we wtyczce, zadanie może pozostać w RD.

Filtry z komputera są opcjonalne. W konfiguracji własnego dodatku skopiuj link instalacyjny Torrentio RD do schowka Maca. W tym samym oknie Terminala, w którym ustawiono zmienną DEKODER, **po wyjściu z sesji SSH** wpisz poniższe polecenie ręcznie, aby zachować zawartość schowka.

```sh
pbpaste | ssh "root@$DEKODER" 'cd /usr/lib/enigma2/python/Plugins/Extensions && python3 -m StremioPL.torrentio'
```

Link zawiera klucz. Przesyłaj go wyłącznie do własnego dekodera. Import zapisuje filtry i zachowuje dotychczasowy token dekodera. Po imporcie wyczyść schowek. Jeśli włączono synchronizację schowka, uwzględnij pozostałe urządzenia.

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
