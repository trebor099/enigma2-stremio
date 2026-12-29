## Polski

Wersja testowa dla dekoderów z Enigmą2 i Pythonem 2.7.9–2.7.18. Naprawia niebieski ekran po naciśnięciu EXIT w ustawieniach w Legacy 0.7.3. Zachowuje poprawkę obsługi pilota. Poprawia przekazywanie ścieżek okładek i plików testowych do Enigmy2, obsługę polskich znaków, kolejność języków i zapis ostatnich 300 pozycji odtwarzania. Obsługuje datę HTTP w Retry-After.

Po nagraniach zrestartuj interfejs Enigma2. Sprawdź Ustawienia → Dodatki → EXIT → EXIT, następnie okładki, lokalne MKV/MP4, wybór audio i napisy. Testy automatyczne korzystają z symulacji Enigmy2. Potrzebne potwierdzenie na dekoderze. W Legacy aktualizacje wykonuje się przez SSH. Panel WWW jest wyłączony.

## English

Test build for Enigma2 receivers with Python 2.7.9–2.7.18. Fixes the 0.7.3 crash on EXIT from Settings and retains the remote control fix. Improves native strings for posters and local playback, Unicode handling, language ordering, retention of the last 300 bookmarks and HTTP-date Retry-After support.

Restart the Enigma2 GUI after recordings finish. Test Settings → Add-ons → EXIT → EXIT, posters, local MKV/MP4 playback, audio and subtitles. Automated tests use Enigma2 stand-ins. Receiver confirmation is pending. Legacy uses SSH updates and has no web panel.

### SSH
```sh
cd /tmp &&
wget -O StremioPL_0.7.4_py2_all.ipk https://github.com/trebor099/enigma2-stremio/releases/download/legacy-v0.7.4/StremioPL_0.7.4_py2_all.ipk &&
echo '851b0e8d3d0cd7ad5ca1349be1d3fa5f74d9504079a63fe4141281439f82fa00  StremioPL_0.7.4_py2_all.ipk' | sha256sum -c - &&
opkg install /tmp/StremioPL_0.7.4_py2_all.ipk
```
