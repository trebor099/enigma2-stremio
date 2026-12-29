## Polski

Wersja testowa dla trybów 4097, 5001 i 5002. Żółty przycisk otwiera wybór audio. EXIT lub STOP podczas uruchamiania filmu anuluje ładowanie bez nadpisywania zapamiętanej pozycji. Po rozpoczęciu odtwarzania działa zwykły zapis pozycji. Jeśli sterownik blokuje interfejs Enigmy2, odebranie przycisku może się opóźnić.

Legacy jest przeznaczona dla Pythona 2.7.9–2.7.18, standardowa wersja dla Pythona 3.8+. Instalator poniżej dobiera pakiet. Po zakończeniu nagrań zrestartuj interfejs Enigma2. Sprawdź EXIT przed pierwszą klatką, żółty podczas filmu i wznowienie po wyjściu. Testy automatyczne symulują interfejs dekodera.

## English

Test release for modes 4097, 5001 and 5002. Yellow opens audio selection. EXIT or STOP cancels startup and preserves the previous bookmark. Normal resume saving continues once playback advances. A blocked native driver can delay remote input until the Enigma2 event loop responds.

Use Legacy for Python 2.7.9–2.7.18 and the standard build for Python 3.8+. The installer selects the package. Restart the Enigma2 GUI after recordings finish. Test EXIT before playback, yellow during playback and resume after exit. Automated tests use receiver stand-ins.

### SSH
```sh
cd /tmp &&
wget -O stremiopl-075.sh https://raw.githubusercontent.com/trebor099/enigma2-stremio/legacy-v0.7.5/install.sh &&
sh /tmp/stremiopl-075.sh
```
