"""Build an OpenPLi IPK from an explicit list of distribution files."""
from pathlib import Path
import gzip
import hashlib
import io
import tarfile

ROOT = Path(__file__).resolve().parent
from StremioPL.version import VERSION

# Distinct, reproducible timestamps prevent stale timestamp-based bytecode.
major, minor, patch = (int(part) for part in VERSION.split("."))
assert all(0 <= part < 1000 for part in (major, minor, patch))
RELEASE_MTIME = 1700000000 + major * 1000000 + minor * 1000 + patch
FILES = ("__init__.py", "client.py", "player.py", "plugin.py", "resume.py",
         "subs.py", "preferences.py", "addons.py", "i18n.py", "pl.py", "torrentio.py", "ui.py", "updater.py", "webconfig.py", "openwebif.py", "version.py", "test.mkv", "test.mp4")
PREFIX = "usr/lib/enigma2/python/Plugins/Extensions/StremioPL/"
CONTROL = f"""Package: enigma2-plugin-extensions-stremiopl
Version: {VERSION}
Architecture: all
Section: multimedia
Priority: optional
Maintainer: Stremio PL local build
Depends: enigma2, python3-core, python3-json, python3-twisted-core, python3-netclient, python3-netserver, python3-crypt, python3-compression, ca-certificates
Recommends: enigma2-plugin-systemplugins-serviceapp, gstplayer, exteplayer3, python3-twisted-web
Description: English and Polish Stremio catalogue and Real-Debrid client for Enigma2
"""


POSTINST = b"""#!/bin/sh
plugin_dir="${IPKG_INSTROOT:-}/usr/lib/enigma2/python/Plugins/Extensions/StremioPL"
if [ -d "$plugin_dir" ]; then
    find "$plugin_dir" -type f -name '*.pyc' -exec rm -f {} \; || exit 1
fi
# Only invalidate this package's external OpenWebif registration hook.
external_dir="${IPKG_INSTROOT:-}/usr/lib/enigma2/python/Plugins/Extensions/WebInterface/WebChilds/External"
rm -f "$external_dir/StremioPLWebif.pyc" "$external_dir/StremioPLWebif.pyo" "$external_dir"/__pycache__/StremioPLWebif.*.pyc || exit 1
exit 0
"""


def archive(files, executable=()):
    stream = io.BytesIO()
    with tarfile.open(fileobj=stream, mode="w", format=tarfile.USTAR_FORMAT) as tar:
        for path, data in files.items():
            entry = tarfile.TarInfo("./" + path)
            entry.mode, entry.size = (0o755 if path in executable else 0o644), len(data)
            entry.mtime = RELEASE_MTIME
            tar.addfile(entry, io.BytesIO(data))
    return gzip.compress(stream.getvalue(), mtime=0)


def build():
    out = ROOT / "dist" / f"StremioPL_{VERSION}_all.ipk"
    out.parent.mkdir(exist_ok=True)
    data = {PREFIX + f: (ROOT / "StremioPL" / f).read_bytes() for f in FILES}
    data["usr/lib/enigma2/python/Plugins/Extensions/WebInterface/WebChilds/External/StremioPLWebif.py"] = (ROOT / "packaging/StremioPLWebif.py").read_bytes()
    members = {"debian-binary": b"2.0\n", "control.tar.gz": archive({"control": CONTROL.encode(), "postinst": POSTINST}, executable=("postinst",)),
               "data.tar.gz": archive(data)}
    with out.open("wb") as target:
        target.write(b"!<arch>\n")
        for key, block in members.items():
            target.write(("%-16s%-12s%-6s%-6s%-8s%-10s`\n" %
                          (key, 0, 0, 0, "100644", len(block))).encode())
            target.write(block)
            if len(block) % 2:
                target.write(b"\n")
    print(hashlib.sha256(out.read_bytes()).hexdigest(), out.name)


if __name__ == "__main__":
    build()
