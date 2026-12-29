## Polski

Wersja testowa dla Enigma2 z Pythonem 2.7. Poprawia typ nazwy wtyczki przy sortowaniu menu w OpenATV 6.4 i usuwa stary kod bajtowy .pyc oraz .pyo w katalogu StremioPL. Zastępuje Legacy 0.7.0, po której zgłoszono niebieski ekran. Wymaga sprawdzenia na dekoderze. Panel WWW i aktualizacje pilotem pozostają wyłączone. Zachowaj dostęp przez SSH. Po instalacji sprawdź MENU i CH+ przed otwarciem wtyczki.

## English

Experimental Enigma2 Python 2.7 build. Registers the plugin name as native bytes to avoid mixed-type comparisons in the OpenATV 6.4 plugin list. Clears stale .pyc and .pyo files within StremioPL. Supersedes Legacy 0.7.0 following a receiver crash report. Physical receiver validation pending. Web configuration and in-plugin updates remain disabled. Keep SSH available and test MENU and CH+ before opening the plugin.

### SSH
```sh
cd /tmp &&
wget -O StremioPL_0.7.1_py2_all.ipk https://github.com/trebor099/enigma2-stremio/releases/download/legacy-v0.7.1/StremioPL_0.7.1_py2_all.ipk &&
echo 'a02676cd4f1c0185d3dd6c599fc7b3cc839692b0e07092eddad3ea5b5032a3cd  StremioPL_0.7.1_py2_all.ipk' | sha256sum -c - &&
opkg install /tmp/StremioPL_0.7.1_py2_all.ipk
```
