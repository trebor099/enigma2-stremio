#!/bin/sh
# Sourced by the installer and IPK preinst. POSIX / BusyBox shell.
detect_enigma_python() {
    runtime=""
    for pid in $(pidof enigma2 2>/dev/null || true); do
        maps="/proc/$pid/maps"
        [ -r "$maps" ] || continue
        if grep -q 'libpython2\.7' "$maps"; then runtime=2; fi
        if grep -q 'libpython3\.' "$maps"; then
            [ "$runtime" != 2 ] || return 1
            runtime=3
        fi
    done
    if [ -z "$runtime" ] && command -v ldd >/dev/null 2>&1 && command -v enigma2 >/dev/null 2>&1; then
        libs=$(ldd "$(command -v enigma2)" 2>/dev/null || true)
        case "$libs" in
            *libpython2.7*) runtime=2 ;;
            *libpython3.*) runtime=3 ;;
        esac
    fi
    # Fallback only when exactly one major is installed; never guess with both.
    if [ -z "$runtime" ]; then
        have2=0; have3=0
        for exe in python2.7 python2 python python3; do
            command -v "$exe" >/dev/null 2>&1 || continue
            major=$("$exe" -c 'import sys; print(sys.version_info[0])' 2>/dev/null) || continue
            case "$major" in 2) have2=1 ;; 3) have3=1 ;; esac
        done
        case "$have2$have3" in 10) runtime=2 ;; 01) runtime=3 ;; *) return 1 ;; esac
    fi
    for exe in python3 python2.7 python2 python; do
        command -v "$exe" >/dev/null 2>&1 || continue
        if "$exe" -c 'import sys; v=sys.version_info; sys.exit(0 if v[0]==int(sys.argv[1]) and (v >= (2,7,9) if v[0]==2 else v >= (3,8)) else 1)' "$runtime" 2>/dev/null; then
            printf '%s\n' "$runtime"
            return 0
        fi
    done
    return 1
}
# Only official receiver feeds; no changes to feed configuration.
set -eu
[ "$(id -u)" = 0 ] || { echo "Run on the receiver as root / Uruchom jako root."; exit 1; }
for cmd in opkg wget sha256sum mktemp awk; do
    command -v "$cmd" >/dev/null 2>&1 || { echo "Missing command / Brak polecenia: $cmd"; exit 1; }
done
runtime=$(detect_enigma_python) || {
    echo "Cannot identify a supported Enigma2 Python (2.7.9+ or 3.8+). / Nie można rozpoznać zgodnego Pythona."
    exit 1
}
version=0.7.0
case "$runtime" in
    2) version=0.7.4; tag="legacy-v$version"; package="StremioPL_${version}_py2_all.ipk" ;;
    3) tag="v$version"; package="StremioPL_${version}_all.ipk" ;;
esac
base="https://github.com/trebor099/enigma2-stremio/releases/download/$tag"
case "${1:-}" in
    "") ;;
    --preview)
        echo "Installing explicit GitHub branch preview / Instalacja wersji testowej z gałęzi."
        base="https://raw.githubusercontent.com/trebor099/enigma2-stremio/release/legacy-0.7.4/release-assets"
        [ "$runtime" = 3 ] || base="$base/legacy"
        ;;
    *) echo "Usage: install.sh [--preview]"; exit 1 ;;
esac
echo "Enigma2 Python $runtime: $package"
dir=$(mktemp -d /tmp/stremiopl.XXXXXX) || exit 1
trap 'rm -rf "$dir"' EXIT
cd "$dir"
wget -O "$package" "$base/$package"
wget -O SHA256SUMS "$base/SHA256SUMS"
awk -v name="$package" '$2 == name || $2 == "*" name {print}' SHA256SUMS > selected.sha256
[ "$(wc -l < selected.sha256)" -eq 1 ] || { echo "Missing or duplicate checksum"; exit 1; }
sha256sum -c selected.sha256
if ! opkg update; then
    echo "Warning: feed refresh incomplete. Trying existing indexes. / Uwaga: niepełna aktualizacja feedów; używam dostępnych indeksów."
fi
opkg install "./$package"
opkg status enigma2-plugin-extensions-stremiopl > status.txt
grep -qx "Version: $version" status.txt
grep -q '^Status: .* installed$' status.txt
echo "Installed $version (Python $runtime). Restart Enigma2 after recordings. / Zrestartuj Enigmę2 po nagraniach."
