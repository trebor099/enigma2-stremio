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
version=0.7.5
case "$runtime" in
    2) version=0.7.6; tag="legacy-v$version"; package="StremioPL_${version}_py2_all.ipk" ;;
    3) tag="v$version"; package="StremioPL_${version}_all.ipk" ;;
esac
base="https://github.com/trebor099/enigma2-stremio/releases/download/$tag"
case "${1:-}" in
    "") ;;
    --preview)
        echo "Installing explicit GitHub branch preview / Instalacja wersji testowej z gałęzi."
        base="https://raw.githubusercontent.com/trebor099/enigma2-stremio/release/legacy-0.7.6/release-assets"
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
