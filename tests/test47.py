"""Regression for a real stale-bytecode upgrade and installation verification."""
from test46 import *
import build
import io
import os
import subprocess
import sys
import tarfile

with TemporaryDirectory() as directory:
    root = Path(directory)
    plugin = root / build.PREFIX
    plugin.mkdir(parents=True)
    source = plugin / "version.py"
    source.write_text('VERSION = "0.4.7"\n')
    os.utime(source, (0, 0))
    command = [sys.executable, "-X", "pycache_prefix=" + str(plugin / "cache"),
               "-c", "import version; print(version.VERSION)"]
    env = dict(os.environ)
    env.pop("PYTHONDONTWRITEBYTECODE", None)

    def imported():
        return subprocess.check_output(command, cwd=plugin, env=env, text=True).strip()

    assert imported() == "0.4.7"
    source.write_text('VERSION = "0.4.9"\n')
    os.utime(source, (0, 0))
    assert imported() == "0.4.7", "Reproduce stale bytecode from old archives"
    # Same-size source with a new package timestamp must invalidate the cache.
    data = build.archive({build.PREFIX + "version.py": b'VERSION = "0.4.9"\n'})
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as archive:
        archive.extractall(root)
    assert source.stat().st_mtime == build.RELEASE_MTIME
    assert imported() == "0.4.9"
    assert list(plugin.rglob("*.pyc"))
    untouched = root / "outside.pyc"
    untouched.write_bytes(b"fixture")
    script = root / "postinst"
    script.write_bytes(build.POSTINST)
    subprocess.run(["sh", str(script)], env=dict(env, IPKG_INSTROOT=str(root)), check=True)
    assert not list(plugin.rglob("*.pyc"))
    assert untouched.exists()

with TemporaryDirectory() as directory:
    source = Path(directory) / "version.py"
    source.write_text('VERSION = "0.4.10"\n')
    with patch.object(updater, "__file__", str(Path(directory) / "updater.py")), \
         patch.object(updater.subprocess, "run") as process:
        process.return_value = MagicMock(returncode=0, stdout=b"Version: 0.4.10\nStatus: install ok installed\n")
        updater.verify_installed("/usr/bin/opkg", "0.4.10")
        for invalid in [b"Version: 0.4.9\nStatus: install ok installed\n",
                        b"Version: 0.4.10\nStatus: install ok unpacked\n"]:
            process.return_value.stdout = invalid
            try:
                updater.verify_installed("/usr/bin/opkg", "0.4.10")
                assert False
            except updater.Problem:
                pass
print("Stale bytecode reproduced and fixed; package postinst and version verification OK")
