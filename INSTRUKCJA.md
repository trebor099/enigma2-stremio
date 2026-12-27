# Stremio PL 0.6.6 • instalacja i obsługa

[English](INSTALL.md) | **Polski**

[Strona projektu](README.pl.md) · [Wydanie v0.6.6](https://github.com/trebor099/enigma2-stremio/releases/tag/v0.6.6)

## Wydanie testowe 0.7.0 – Python 3 i Legacy Python 2.7

Stabilne 0.6.6 pozostaje zalecaną wersją dla OpenPLi 10. Wydania testowe są niezależne:
- Python 3.8+: `StremioPL_0.7.0_all.ipk` (tag `v0.7.0`).
- Python 2.7.9+: `StremioPL_0.7.0_py2_all.ipk` (tag `legacy-v0.7.0`); [instrukcja Legacy](LEGACY.pl.md).

Automatyczną instalację wykonaj po SSH na odbiorniku, po zamknięciu wtyczki. Pobierz i sprawdź skrypt przed uruchomieniem:

```sh
wget -O /tmp/stremiopl-install.sh https://raw.githubusercontent.com/trebor099/enigma2-stremio/release/0.7.0/install.sh
sh /tmp/stremiopl-install.sh
```

Jeżeli wydanie testowe nie jest jeszcze dostępne w Releases, wyłącznie do testów gałęzi użyj: `sh /tmp/stremiopl-install.sh --preview`.

Instalator rozpoznaje środowisko, weryfikuje sumę SHA-256 pakietu, odświeża feedy (niedostępny feed powoduje ostrzeżenie), instaluje wymagane zależności przez opkg i sprawdza wersję. Wymaga roota, wget, mktemp, awk, sha256sum. Nie zmieniaj systemowego Pythona i nie wymuszaj zależności. Przy błędzie nie restartuj dekodera; zgłoś wynik. Oba warianty mają tę samą nazwę pakietu w opkg – należy zainstalować tylko właściwy.

## 1. Przygotowanie dekodera

Potrzebujesz OpenPLi 10 z Pythonem 3, dostępu SSH i adresu IP dekodera. Adres sprawdzisz w ustawieniach sieci Enigma2. Przed zmianami wykonaj kopię ustawień dekodera. Jeśli aktualizujesz wtyczkę, zamknij ją. Konfiguracja w katalogu `/etc/enigma2` pozostanie na miejscu.

### Wymagane pakiety

Pakiet IPK w wersji 0.6.6 deklaruje poniższe dokładne nazwy zależności w polu Depends.

| Pakiet (opkg) | Zastosowanie |
|---|---|
| `enigma2` | Interfejs dekodera i natywny odtwarzacz |
| `python3-core` | Środowisko uruchomieniowe Python 3 |
| `python3-json` | Obsługa odpowiedzi JSON z API katalogu i usług |
| `python3-twisted-core` | Operacje sieciowe w tle |
| `python3-netclient` | Moduły klienta HTTP i HTTPS |
| `python3-netserver` | Lokalny serwer konfiguracji WWW |
| `python3-crypt` | Obliczanie skrótów i weryfikacja sum kontrolnych |
| `python3-compression` | Obsługa skompresowanych odpowiedzi i napisów |
| `ca-certificates` | Weryfikacja certyfikatów TLS |

Podczas instalacji opkg sprawdza pakiety i pobiera brakujące zależności z feedów skonfigurowanych w systemie dekodera. Może również pobrać zależności pośrednie. Jeśli nie można zainstalować wymaganego pakietu, instalacja wtyczki może się nie powieść. Wtyczka nie dodaje zewnętrznych feedów.

### Zalecane pakiety odtwarzaczy

| Pakiet (opkg) | Zastosowanie |
|---|---|
| `enigma2-plugin-systemplugins-serviceapp` | Obsługa zewnętrznych odtwarzaczy |
| `gstplayer` | Odtwarzacz GStreamer, tryb 5001 |
| `exteplayer3` | Odtwarzacz zewnętrzny, tryb 5002 |

Pakiety te są zadeklarowane w polu Recommends. Opkg standardowo doinstalowuje brakujące zalecenia, jeśli są dostępne i system ich nie wyłącza. Tryb 4097 korzysta z natywnego odtwarzacza systemu. Tryby 5001 i 5002 wymagają ServiceApp oraz odpowiedniego odtwarzacza. Obsługa kodeków zależy od dekodera i systemu.

### Sprawdzenie zainstalowanych pakietów

Na dekoderze w sesji SSH wykonaj polecenie.

```sh
opkg list-installed | grep -E '^(enigma2|python3-core|python3-json|python3-twisted-core|python3-netclient|python3-netserver|python3-crypt|python3-compression|ca-certificates|enigma2-plugin-systemplugins-serviceapp|gstplayer|exteplayer3) '
```

Brak danego pakietu na liście oznacza, że nie został wykazany jako zainstalowany. Do instalacji przez SSH potrzebne są również polecenia wget, mktemp i sha256sum. Jeśli pobieranie po HTTPS nie działa z powodu braku certyfikatów CA, zainstaluj ca-certificates z feedów systemu przed pobraniem IPK.

## 2. Instalacja lub aktualizacja bezpośrednio z GitHuba przez SSH

Na komputerze połącz się z dekoderem, zastępując ADRES_IP jego rzeczywistym adresem.

```sh
ssh root@ADRES_IP
```

Wklej poniższy blok w sesji SSH dekodera. Polecenia pobiorą pakiet i sumę kontrolną przez HTTPS, sprawdzą integralność pliku i zainstalują go przez opkg.

```sh
(
  version=0.6.6
  base="https://github.com/trebor099/enigma2-stremio/releases/download/v$version"
  package="StremioPL_${version}_all.ipk"
  dir=$(mktemp -d /tmp/stremiopl.XXXXXX) || exit 1
  trap 'rm -rf "$dir"' EXIT
  cd "$dir" || exit 1
  wget -O "$package" "$base/$package" &&
  wget -O SHA256SUMS "$base/SHA256SUMS" &&
  sha256sum -c SHA256SUMS &&
  opkg update &&
  opkg install "./$package" &&
  opkg list-installed | grep '^enigma2-plugin-extensions-stremiopl '
)
```

Ten sam zestaw poleceń służy do pierwszej instalacji i aktualizacji starszej wersji. W przypadku kolejnego wydania zmień wartość version na numer z [Releases](https://github.com/trebor099/enigma2-stremio/releases). Nie trzeba odinstalowywać poprzedniej wersji. Ustawienia, token i zapisane pozycje odtwarzania pozostają w /etc/enigma2.

Jeżeli weryfikacja sumy kontrolnej się nie powiedzie, instalacja się nie rozpocznie. Jeśli brakuje sha256sum, doinstaluj odpowiednie narzędzie z feedu swojego systemu.

### Ręczne doinstalowanie opcjonalnych odtwarzaczy

Sprawdź, czy pakiety są dostępne w feedach systemu.

```sh
opkg update
opkg list | grep -E '^(enigma2-plugin-systemplugins-serviceapp|gstplayer|exteplayer3) '
```

Jeśli wszystkie trzy pakiety są dostępne, możesz je w razie potrzeby doinstalować poleceniem.

```sh
opkg install enigma2-plugin-systemplugins-serviceapp gstplayer exteplayer3
```

Jeśli dostępne są tylko niektóre pakiety, zainstaluj pojedynczo dostępne brakujące składniki. Nazwy i dostępność pakietów mogą różnić się między obrazami systemu.

Po instalacji i po zakończeniu nagrań wybierz w menu zasilania **Restart interfejsu graficznego**. Następnie otwórz **Menu → Wtyczki → Stremio PL**. Przy pierwszej instalacji interfejs jest po angielsku. Wybierz **Settings → Language** i naciśnij OK, aby przełączyć na polski. Wtyczka zachowa zapisany wybór po aktualizacji. Próbki znajdziesz w **Ustawienia → Test lokalny MKV i MP4**.

### Aktualizacja pilotem z poziomu wtyczki

Od wersji 0.4.7 wybierz **Ustawienia → Sprawdź aktualizacje**. Od wersji 0.4.10 numer wersji jest widoczny w prawym górnym rogu ekranów wtyczki. Pozycja Sprawdź aktualizacje nie zawiera numeru wersji. Po jej wybraniu wtyczka sprawdzi wydania GitHuba i wyświetli aktualną oraz dostępną wersję lub informację o braku aktualizacji. Po udanej instalacji nagłówek pokaże nową wersję i informację o wymaganym restarcie. Wersje testowe są wyraźnie oznaczone. Przed instalacją weryfikowana jest suma SHA-256. Od wersji 0.4.9 mechanizm aktualizacji próbuje również odświeżyć listy pakietów. Podczas instalacji nie odłączaj zasilania. Po instalacji pojawi się pytanie o restart Enigma2. Domyślna odpowiedź to Nie. Wybierz Tak, aby skorzystać z natywnego restartu interfejsu, lub odłóż restart do zakończenia nagrań. Pytanie można ponownie wyświetlić wybierając Sprawdź aktualizacje. Ustawienia i token pozostają zapisane.

### Po aktualizacji nadal widać starą wersję

W starszych wydaniach pamięć podręczna Pythona mogła zachować stary numer wersji. Instalator 0.4.10 zmienia znaczniki czasu plików i usuwa stare skompilowane pliki z katalogu wtyczki. Jeśli problem wystąpił w poprzednim wydaniu, wykonaj na dekoderze przez SSH:

```sh
opkg list-installed | grep '^enigma2-plugin-extensions-stremiopl '
cd /usr/lib/enigma2/python/Plugins/Extensions/StremioPL &&
find . -type f -name '*.pyc' -exec rm -f {} \; &&
python3 -B -c 'import version; print(version.VERSION)'
```

Po wyczyszczeniu pamięci podręcznej zrestartuj interfejs Enigma2. Od wersji 0.4.10 mechanizm aktualizacji sprawdza zainstalowaną wersję i zapisuje lokalnie wynik opkg w `/tmp/stremiopl-update.log` (dostęp dla roota). Przed udostępnieniem logu usuń prywatne adresy feedów.

## 3. Konto Real-Debrid

Do testu lokalnego, katalogu i wyszukiwania nie potrzeba tokena. Do obsługi źródeł RD potrzebne jest własne aktywne konto. Jeśli konto jest już skonfigurowane, przejdź do kontroli połączenia.

Pobierz token z [panelu Real-Debrid](https://real-debrid.com/). Na dekoderze, w interaktywnej sesji SSH, utwórz plik w katalogu /etc/enigma2 plik stremiopl.token i wpisz token real-debrid.

Nadaj plikowi uprawnienia 600. Klucz jest przechowywany lokalnie w postaci jawnej. Chroń dostęp SSH i kopie ustawień.

```sh
chmod 600 /etc/enigma2/stremiopl.token
```

Wybierz **Ustawienia → Sprawdź połączenie z Real-Debrid**. Nie wysyłaj nikomu tokena ani wyników polecenia wyświetlającego jego zawartość.

### Torrentio RD

Po wybraniu **Ustawienia → Połącz Torrentio RD** i potwierdzeniu zgody klucz RD jest wysyłany w adresie żądania HTTPS do zewnętrznego serwisu `torrentio.strem.fun`. Adres może trafić do logów usługi. Włącz tę opcję tylko wtedy, gdy ufasz dostawcy. Opcja **Odłącz Torrentio RD** wyłącza wbudowany dostęp do RD oraz test połączenia, zachowując token na dekoderze do ponownego połączenia. Inne włączone dodatki działają niezależnie. Bez zgodnego aktywnego dostawcy pojawi się możliwość otwarcia ustawień dodatków lub połączenia. Źródła wyłącznie torrentowe nie są odtwarzane bezpośrednio.

- **[RD+]** oznacza źródło wskazane przez dodatek jako gotowe. Dostępność może się zmienić.
- **[RD download]** wymaga potwierdzenia zlecenia pobrania. Po przygotowaniu pliku odśwież listę źródeł.

## Język napisów, audio i dodatkowe API (0.5.1)

W **Ustawienia → Język napisów / Preferowane audio** wybierz Automatycznie (język dekodera), konkretny język lub Wszystkie języki / Bez preferencji. Język menu wtyczki pozostaje niezależny. OpenSubtitles wyszukuje napisy do filmów według preferencji. Wbudowane napisy i audio są wybierane po udostępnieniu ścieżek przez odtwarzacz; ręczny wybór pozostaje dostępny. Gdy brak pasującej ścieżki, pozostaje standardowe zachowanie odtwarzacza. Ustawienia są zapisywane lokalnie w /etc/enigma2/stremiopl.media.json (uprawnienia 600).

W **Ustawienia → Dodatki Stremio → Dodaj manifest Stremio** wpisz skonfigurowany adres HTTPS manifest.json (stremio:// zostanie zamienione na HTTPS). Potwierdź komunikat zaufania. Zapisany dodatek można testować, włączać, wyłączać lub usuwać. Po wybraniu filmu lub odcinka wybierz dostawcę źródeł. Obsługiwane są bezpośrednie źródła HTTPS dla identyfikatorów IMDb filmów i seriali. Nie są obsługiwane źródła wyłącznie torrentowe, zewnętrzne odtwarzacze WWW, archiwa ani źródła wymagające dodatkowych nagłówków proxy. Zasoby katalogów, metadanych i napisów z dodatkowych manifestów oraz osobne klienty API kont AllDebrid/Premiumize/TorBox nie są jeszcze wdrożone. Te usługi mogą działać za pośrednictwem zgodnego skonfigurowanego dodatku, ale nie zostały przetestowane. OpenSubtitles i Torrentio RD zachowują dotychczasowe integracje. Korzystaj wyłącznie z materiałów, do których masz uprawnienia.

Adresy manifestów mogą zawierać dane dostępu i są przechowywane lokalnie w /etc/enigma2/stremiopl.addons.json (uprawnienia 600). Korzystaj z zaufanych dostawców, nie udostępniaj konfiguracji, adresów odtwarzania ani logów z danymi konta. Dodatek otrzymuje identyfikator tytułu tylko po jego wybraniu. Wtyczka nie przekazuje klucza RD do dodatkowych dostawców.

### Test manifestu bez konta

Użyj testowego manifestu projektu, który nie wymaga żadnego klucza API:

```text
https://raw.githubusercontent.com/trebor099/enigma2-stremio/main/tests/manifest/manifest.json
```

1. Wejdź w **Ustawienia → Dodatki Stremio → Dodaj manifest Stremio…**, wpisz adres i potwierdź.
2. Wybierz zapisany dodatek `raw.githubusercontent.com`, następnie **Test połączenia z dodatkiem**. Oczekiwany komunikat: **Połączenie z dodatkiem OK.**
3. Wróć do głównego menu i wyszukaj **The Kid (1921)** (IMDb `tt0012349`). Tytuł służy wyłącznie jako identyfikator testowy; manifest odtwarza krótki [przykładowy materiał CC0 z MDN](https://interactive-examples.mdn.mozilla.net/pages/tabbed/video.html), a nie film.
4. Wybierz dostawcę testowego i **Źródło HTTPS 1**. Sprawdź odtwarzanie MP4 bez konta RD. Do odrębnego sprawdzenia MKV i dźwięku służy **Ustawienia → Test lokalny MKV i MP4**.
5. Wyłącz dodatek i sprawdź, czy znika z listy dostawców. Włącz go ponownie i sprawdź, czy ustawienie pozostaje aktywne po restarcie Enigmy2. Po teście możesz usunąć dodatek.

W przypadku dostawcy wymagającego konta, np. AllDebrid, skonfiguruj zaufany i zgodny dodatek Stremio przy użyciu własnego konta, a następnie skopiuj gotowy adres manifestu do StremioPL. Osobny klient API AllDebrid nie jest potrzebny, jeśli dodatek zwraca bezpośrednie źródła HTTPS. Nie publikuj adresów manifestów zawierających klucze API. Pomyślny test manifestu nie potwierdza jeszcze działania odtwarzania ani zgodności mechanizmu rozwiązywania adresów z konkretnym dostawcą. Korzystaj wyłącznie z zaufanych dodatków.

## Konfiguracja WWW (0.6.6)

Opcjonalny panel WWW PL/EN korzysta ze wspólnych ustawień wtyczki. Po zalogowaniu sekcja Aktualna konfiguracja pokazuje zapisany język interfejsu, preferencje napisów i audio, odtwarzacz, stan aktywacji RD i tokena oraz liczbę dodatków. Lista dodatków pokazuje zapisane manifesty, stan włączenia i obsługiwane typy materiałów; prywatne ścieżki konfiguracji i tokeny pozostają ukryte. Przyciski testowania sprawdzają rzeczywiste połączenie. Wybierz OpenWebif HTTPS (patrz niżej) lub niezależny tryb awaryjny przez SSH. Niezależny serwer nasłuchuje tylko na interfejsie lokalnym i nie startuje automatycznie. Tymczasowe sesje z kodem i SSH wygasają po 15 minutach i zatrzymują się po zamknięciu wtyczki. Dostęp przez uwierzytelniony OpenWebif HTTPS korzysta z jego sesji serwerowej i nie wymaga otwartej wtyczki na TV.

1. Na dekoderze wybierz **Ustawienia → Konfiguracja WWW → Tryb awaryjny – tunel SSH**. Zapisz wyświetlony ośmiocyfrowy kod i pozostaw wtyczkę otwartą.
2. Na komputerze uruchom polecenie, zastępując ADRES_IP adresem dekodera. Nie zamykaj terminala SSH.

```sh
ssh -N -L 127.0.0.1:8765:127.0.0.1:8765 root@ADRES_IP
```

3. Na tym samym komputerze otwórz w przeglądarce `http://127.0.0.1:8765/`. Zaloguj się jako `stremio`, używając kodu wyświetlonego na dekoderze.
4. Zapisz język interfejsu, preferencje napisów i audio oraz tryb odtwarzacza. Zarządzaj zaufanymi manifestami, zmień token RD albo włącz, wyłącz i przetestuj RD. Zapisane dane dostępu nie są wyświetlane. Panel sprawdza aktualizacje; instalacja i restart GUI pozostają w menu wtyczki na TV. Otwórz ponownie wtyczkę, aby odświeżyć ustawienia.
5. Zamknij wtyczkę lub ponownie wybierz Konfiguracja WWW i zatrzymaj serwer. Zamknij terminal SSH.

Tunel SSH szyfruje połączenie. Nie wystawiaj portu 8765 do LAN lub Internetu, nie ustawiaj przekierowania na routerze i nie wyłączaj uwierzytelniania. Na telefonie potrzebny jest zaufany klient SSH obsługujący lokalne przekierowanie portów. Jeśli panel się nie uruchamia, sprawdź pakiet `python3-netserver`, dostępność portu 8765 i obsługę przekierowań przez SSH.

### Aktualizacja i restart z poziomu przeglądarki

Od wersji 0.6.3 w zalogowanym panelu WWW dostępna jest sekcja **Aktualizacje**. Wybierz **Sprawdź aktualizacje**, potwierdź wyświetloną wersję i kliknij **Zainstaluj aktualizację**. Instalacja odbywa się w tle, a strona postępu odświeża się automatycznie. Wtyczka sprawdza sumę SHA-256, instaluje pakiet przez opkg i weryfikuje zainstalowaną wersję. Nie odłączaj zasilania. Jeśli sesja WWW wygaśnie lub zamkniesz przeglądarkę, pozwól instalacji się zakończyć przed ponownym otwarciem panelu.

Po zweryfikowanej instalacji panel pokazuje zainstalowaną wersję i opcję **Zrestartuj Enigmę2**. Potwierdź restart samego GUI, a nie całego dekodera. Natywny mechanizm restartu chroni nagrania i inne zadania dekodera; zależnie od obrazu systemu może wyświetlić ostrzeżenie na TV. Jeśli restart jest wstrzymany, spróbuj później. Restart kończy sesję WWW; połącz się ponownie z OpenWebif HTTPS i w razie potrzeby zaloguj się. Przy dostępie z kodem uruchom ponownie Konfigurację WWW na dekoderze. Jeśli instalacja się nie powiedzie, panel wyświetli błąd i nie zaproponuje restartu.

Aktualizację z 0.6.2 do 0.6.3 wykonaj najpierw pilotem lub przez SSH, ponieważ starszy panel WWW jedynie sprawdza dostępność wersji. Wersja 0.6.4 jest wydaniem przeznaczonym do testu aktualizacji z 0.6.3 przez panel WWW.

### OpenWebif

OpenWebif ma [mechanizm rejestracji zewnętrznych zasobów WWW](https://github.com/E2OpenPlugins/e2openplugin-OpenWebif/blob/master/plugin/httpserver.py). Opcjonalne rozszerzenie rejestruje ścieżkę `/stremiopl` i nie nadpisuje istniejących plików OpenWebif. Po instalacji zrestartuj Enigmę2. Otwórz `http://ADRES_IP/stremiopl`, aby sprawdzić rejestrację (oczekiwany komunikat o wymaganym HTTPS). Włącz HTTPS OpenWebif z zaufanym certyfikatem. Włącz uwierzytelnianie HTTPS w OpenWebif i zaloguj się normalnie. W menu OpenWebif wybierz **Dodatki (Extras) → StremioPL**. Panel otworzy się w nowej karcie; nadal można używać ścieżki HTTPS `/stremiopl`. Wpis menu korzysta z mechanizmu rejestracji interfejsu zewnętrznego OpenWebif (obsługiwane interfejsy klasyczny i responsywny). Od 0.6.5 potwierdzona sesja logowania OpenWebif otwiera panel bez dodatkowego kodu i bez limitu 15 minut StremioPL. Jeśli uwierzytelnianie HTTPS jest wyłączone lub obraz nie udostępnia potwierdzonej sesji logowania, wybierz na dekoderze **Ustawienia → Konfiguracja WWW → OpenWebif HTTPS** i wpisz tymczasowy kod dostępu. Zwykły HTTP zawsze wyświetla informację, nie konfigurację ani formularz danych dostępu. Opcja **Zatrzymaj panel WWW** na TV wyłącza oba tryby do ponownego włączenia na TV lub restartu Enigmy2. Tunel SSH pozostaje opcją awaryjną. Rejestracja i konfiguracja certyfikatu wymagają testów na fizycznych dekoderach OpenPLi/OpenATV.

### Torrentio bez konta premium

W **Ustawienia → Dodatki Stremio → Dodaj Torrentio bez konta** (także w panelu WWW) potwierdź komunikat zaufania. Opcja dodaje publiczny manifest bez przekazywania klucza RD. Odtwarzane są wyłącznie zgodne bezpośrednie źródła HTTPS. Jeżeli dodatek zwróci źródła wyłącznie torrentowe (`infoHash`), wymagany jest osobny silnik strumieniowania. Wersja 0.6.6 nie instaluje ani nie zawiera silnika torrentów; odtwarzanie takich źródeł bez konta premium nie zostało wdrożone. Korzystaj z materiałów, do których masz uprawnienia.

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

**Audio.** Jeżeli obraz jest widoczny, a dźwięku brak, przed uruchomieniem pliku przełącz tryb niebieskim przyciskiem na 5001 (GstPlayer). Na testowym SF8008 pomogło to przy odtwarzaniu MKV. Tryb 5002 wymaga ExtePlayer3. Wersja 0.4.7 pokazuje wszystkie tryby niezależnie od zainstalowanych pakietów i zaczyna od 4097. Lektor musi być dostępny w ścieżce audio materiału.

**Napisy.** Podczas odtwarzania naciśnij SUBTITLE. Wybierz napisy wbudowane, pobieranie napisów do filmu w wybranym języku lub lokalny plik SRT/VTT z `/tmp`, `/media/hdd/napisy` albo `/media/usb/napisy`. Dla napisów zewnętrznych można zmieniać przesunięcie co 0,5 s. Wyszukiwanie online dotyczy filmów. Pliki w `/tmp` mogą zniknąć po restarcie.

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
| Brak napisów w wybranym języku | Sprawdź dostępne wersje napisów i wypróbuj własny plik SRT. |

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
