#!/bin/sh
set -eu
sh -n install.sh
for folder in legacy modern; do
    if [ "$folder" = legacy ]; then
        base=release-assets/legacy
        package=StremioPL_0.8.0_py2_all.ipk
        source=legacy/StremioPL
    else
        base=release-assets
        package=StremioPL_0.8.0_all.ipk
        source=StremioPL
    fi
    (cd "$base" && sha256sum -c SHA256SUMS)
    out="$PWD/unpack/$folder"
    mkdir -p "$out"
    for part in control data; do
        ar p "$base/$package" "$part.tar.gz" | tar -xz -C "$out"
    done
    sh -n "$out/preinst"
    sh -n "$out/postinst"
    grep -Fx 'Version: 0.8.0' "$out/control"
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
