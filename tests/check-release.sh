#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
sh -n install.sh
for folder in legacy modern; do
    if [ "$folder" = legacy ]; then
        base=release-assets/legacy
        version=$(python3 -B -c "from legacy.StremioPL.version import VERSION; print(VERSION)")
        package=StremioPL_${version}_py2_all.ipk
        source=legacy/StremioPL
    else
        base=release-assets
        version=$(python3 -B -c "from StremioPL.version import VERSION; print(VERSION)")
        package=StremioPL_${version}_all.ipk
        source=StremioPL
    fi
    (cd "$base" && sha256sum -c SHA256SUMS)
    out="$PWD/unpack/$folder"
    rm -rf "$out"
    mkdir -p "$out"
    for part in control data; do
        ar p "$base/$package" "$part.tar.gz" | tar -xz -C "$out"
    done
    sh -n "$out/preinst"
    sh -n "$out/postinst"
    grep -Fx "Version: $version" "$out/control"
    export PYTHONPATH="$out/usr/lib/enigma2/python/Plugins/Extensions"
    for f in "$source"/*.py; do
        cmp "$f" "$PYTHONPATH/StremioPL/$(basename "$f")"
    done
    python3 -B tests/test_legacy075.py
    python3 -B tests/test_watch080.py
    if [ "$folder" = legacy ]; then
        for t in check_actions check_descriptor test_legacy070 test_legacy074 test_legacy076 test_ui080; do
            python3 -B "tests/$t.py"
        done
    else
        cmp packaging/StremioPLWebif.py "$PYTHONPATH/WebInterface/WebChilds/External/StremioPLWebif.py"
    fi
done
