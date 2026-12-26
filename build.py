"""Build an OpenPLi IPK from an explicit list of distribution files."""
from pathlib import Path
import gzip
import hashlib
import io
import tarfile

ROOT = Path(__file__).resolve().parent
from StremioPL.version import VERSION
FILES = ("__init__.py", "client.py", "player.py", "plugin.py", "resume.py",
         "subs.py", "i18n.py", "pl.py", "torrentio.py", "ui.py", "updater.py", "version.py", "test.mkv", "test.mp4")
PREFIX = "usr/lib/enigma2/python/Plugins/Extensions/StremioPL/"
CONTROL = f"""Package: enigma2-plugin-extensions-stremiopl
Version: {VERSION}
Architecture: all
Section: multimedia
Priority: optional
Maintainer: Stremio PL local build
Depends: enigma2, python3-core, python3-json, python3-twisted-core, python3-netclient, python3-crypt, python3-compression, ca-certificates
Recommends: enigma2-plugin-systemplugins-serviceapp, gstplayer, exteplayer3
Description: English and Polish Stremio catalogue and Real-Debrid client for Enigma2
"""


def archive(files):
    stream = io.BytesIO()
    with tarfile.open(fileobj=stream, mode="w", format=tarfile.USTAR_FORMAT) as tar:
        for path, data in files.items():
            entry = tarfile.TarInfo("./" + path)
            entry.mode, entry.size = 0o644, len(data)
            tar.addfile(entry, io.BytesIO(data))
    return gzip.compress(stream.getvalue(), mtime=0)


def build():
    out = ROOT / "dist" / f"StremioPL_{VERSION}_all.ipk"
    out.parent.mkdir(exist_ok=True)
    data = {PREFIX + f: (ROOT / "StremioPL" / f).read_bytes() for f in FILES}
    members = {"debian-binary": b"2.0\n", "control.tar.gz": archive({"control": CONTROL.encode()}),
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
