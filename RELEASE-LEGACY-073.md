## Polski

Wersja testowa dla Enigmy2 z Pythonem 2.7. Menu i odtwarzacz przekazują teraz nazwy grup przycisków pilota jako str. Usuwa to zgłoszony błąd eActionMap_bindAction przy otwieraniu wtyczki. Użytkownik potwierdził działanie ręcznej poprawki na OpenATV 6.4. Pakiet zbudowano na bazie opublikowanej wersji Legacy 0.7.1. Nie zweryfikowano innych lokalnych zmian z 0.7.2.

Po zakończeniu nagrań zrestartuj interfejs Enigma2. Sprawdź MENU, CH+, wyszukiwanie i żółty przycisk w odtwarzaczu. Panel WWW i aktualizacje pilotem pozostają wyłączone w Legacy.

## English

Test release for Python 2.7 receivers. The browser and player now pass native str contexts to ActionMap to fix the reported eActionMap_bindAction error on launch. A user confirmed the manual fix on OpenATV 6.4. Based on published Legacy 0.7.1. Other local changes in 0.7.2 could not be verified.

Restart the Enigma2 GUI after recordings finish. Check MENU, CH+, search and the yellow button during playback. Web configuration and in-plugin updates remain disabled on Legacy.
### SSH
```sh
cd /tmp &&
wget -O StremioPL_0.7.3_py2_all.ipk https://github.com/trebor099/enigma2-stremio/releases/download/legacy-v0.7.3/StremioPL_0.7.3_py2_all.ipk &&
echo '6c335f7adb866d27d6bf0a137f91b5ace99bedf1b426b3f846f046647e6ecee4  StremioPL_0.7.3_py2_all.ipk' | sha256sum -c - &&
opkg install /tmp/StremioPL_0.7.3_py2_all.ipk
```
