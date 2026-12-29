## Polski

Wersja testowa dla Enigmy2 z Pythonem 2.7.9–2.7.18. W Legacy 0.7.5 i starszych zainstaluj 0.7.6 przez SSH poniższą komendą i zrestartuj interfejs Enigma2 po zakończeniu nagrań.

Kolejne wydania pobierzesz przez **StremioPL → Ustawienia → Sprawdź aktualizacje**. Wtyczka sprawdza na żądanie publiczne wydania Legacy, w tym testowe. Pokazuje wersję i rodzaj wydania, prosi o zgodę i sprawdza SHA-256 przed instalacją. Po instalacji porównuje wynik opkg z wersją na dysku i pyta o restart. Jeśli odłożysz restart, otwórz tę opcję ponownie. Nie wyłączaj zasilania w trakcie instalacji. W przypadku błędu opkg sprawdź /tmp/stremiopl-update.log.

Dopóki nie pojawi się nowsze wydanie Legacy, prawidłowy wynik to komunikat o aktualnej wersji 0.7.6. Testy automatyczne symulują GitHub, opkg i interfejs dekodera. Wymaga potwierdzenia na sprzęcie.

## English

Test build for Enigma2 with Python 2.7.9–2.7.18. From Legacy 0.7.5 or earlier, install 0.7.6 via SSH below and restart the Enigma2 GUI once recordings finish.

For subsequent updates use **StremioPL → Settings → Check for updates**. The plugin checks published Legacy releases on demand, including prereleases. It displays the version and release type, asks for confirmation and verifies SHA-256 before installation. It checks opkg status and the version on disk before asking to restart. Open the same option again if you postpone the restart. Keep power connected. For opkg errors see /tmp/stremiopl-update.log.

Until a newer Legacy release appears, expect the up-to-date message for 0.7.6. Automated tests simulate GitHub, opkg and receiver UI. Hardware confirmation is pending.

### SSH
```sh
cd /tmp &&
wget -O StremioPL_0.7.6_py2_all.ipk https://github.com/trebor099/enigma2-stremio/releases/download/legacy-v0.7.6/StremioPL_0.7.6_py2_all.ipk &&
echo '14cfb4576cbbfe215a746fef851423325b487f04d8206a4e413f948118bd707a  StremioPL_0.7.6_py2_all.ipk' | sha256sum -c - &&
opkg install /tmp/StremioPL_0.7.6_py2_all.ipk
```
