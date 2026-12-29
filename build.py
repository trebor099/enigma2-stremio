"""Build an OpenPLi IPK from an explicit list of distribution files."""
from pathlib import Path
import gzip
import hashlib
import io
import tarfile

ROOT = Path(__file__).resolve().parent
from legacy.StremioPL.version import VERSION as LEGACY_VERSION
from StremioPL.version import VERSION as MODERN_VERSION


FILES = ("__init__.py", "client.py", "player.py", "plugin.py", "resume.py", "watchhistory.py", "metadata.py", "infocard.py",
         "subs.py", "preferences.py", "addons.py", "i18n.py", "pl.py", "torrentio.py", "ui.py", "updater.py", "webconfig.py", "openwebif.py", "version.py", "test.mkv", "test.mp4")
PREFIX = "usr/lib/enigma2/python/Plugins/Extensions/StremioPL/"
CONTROL = """Package: enigma2-plugin-extensions-stremiopl
Version: {version}
Architecture: all
Section: multimedia
Priority: optional
Maintainer: Stremio PL local build
Depends: enigma2, python3-core, python3-json, python3-twisted-core, python3-netclient, python3-netserver, python3-crypt, python3-compression, ca-certificates
Recommends: enigma2-plugin-systemplugins-serviceapp, gstplayer, exteplayer3, python3-twisted-web
Description: English and Polish Stremio catalogue and Real-Debrid client for Enigma2
"""


POSTINST = br"""#!/bin/sh
plugin_dir="${IPKG_INSTROOT:-}/usr/lib/enigma2/python/Plugins/Extensions/StremioPL"
if [ -d "$plugin_dir" ]; then
    find "$plugin_dir" -type f \( -name '*.pyc' -o -name '*.pyo' \) -exec rm -f {} \; || exit 1
fi
exit 0
"""
def archive(files, timestamp, executable=()):
    stream = io.BytesIO()
    with tarfile.open(fileobj=stream, mode="w", format=tarfile.USTAR_FORMAT) as tar:
        for path, data in files.items():
            entry = tarfile.TarInfo("./" + path)
            entry.mode, entry.size = (0o755 if path in executable else 0o644), len(data)
            entry.mtime = timestamp
            tar.addfile(entry, io.BytesIO(data))
    return gzip.compress(stream.getvalue(), mtime=0)


def build(legacy=True):
    version = LEGACY_VERSION if legacy else MODERN_VERSION
    major, minor, patch = (int(part) for part in version.split("."))
    assert all(0 <= part < 1000 for part in (major, minor, patch))
    timestamp = 1700000000 + major * 1000000 + minor * 1000 + patch
    suffix = "_py2_all.ipk" if legacy else "_all.ipk"
    out = ROOT / "dist" / ("legacy" if legacy else "") / f"StremioPL_{version}{suffix}"
    out.parent.mkdir(parents=True,exist_ok=True)
    files = FILES
    control = CONTROL.format(version=version)
    if legacy:
        files = tuple(f for f in files if f not in ("webconfig.py", "openwebif.py", "updater.py")) + ("legacy_updater.py", "compat.py", "gui_compat.py")
        control = control.replace("python3-", "python-").replace(", python-netserver", "").replace(", python-twisted-web", "")
    source = ROOT / ("legacy/StremioPL" if legacy else "StremioPL")
    data = {PREFIX + f: ((ROOT / "StremioPL" / f) if f.startswith("test.") else (source / f)).read_bytes() for f in files}
    if not legacy:
        data["usr/lib/enigma2/python/Plugins/Extensions/WebInterface/WebChilds/External/StremioPLWebif.py"] = (ROOT / "packaging/StremioPLWebif.py").read_bytes()
    preinst = b"#!/bin/sh\n" + (ROOT / "packaging/detect-python.sh").read_bytes() + (
        f'\n[ "$(detect_enigma_python)" = "{2 if legacy else 3}" ] || {{ echo "Wrong Enigma2 Python runtime"; exit 1; }}\nexit 0\n'.encode())
    members = {"debian-binary": b"2.0\n", "control.tar.gz": archive({"control": control.encode(), "postinst": POSTINST, "preinst": preinst}, timestamp, executable=("postinst", "preinst")),
               "data.tar.gz": archive(data, timestamp)}
    with out.open("wb") as target:
        target.write(b"!<arch>\n")
        for key, block in members.items():
            target.write(("%-16s%-12s%-6s%-6s%-8s%-10s`\n" %
                          (key, 0, 0, 0, "100644", len(block))).encode())
            target.write(block)
            if len(block) % 2:
                target.write(b"\n")
    return out


if __name__ == "__main__":
    for path in (build(legacy=False), build(legacy=True)):
        line = f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.name}\n"
        (path.parent / "SHA256SUMS").write_text(line)
        print(line, end="")
