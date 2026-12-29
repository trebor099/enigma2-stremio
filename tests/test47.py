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
    timestamp = 1700004009
    data = build.archive({build.PREFIX + "version.py": b'VERSION = "0.4.9"\n'}, timestamp)
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as archive:
        archive.extractall(root)
    assert source.stat().st_mtime == timestamp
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

# Version display must be independent of the update menu label, across pages.
with TemporaryDirectory() as directory, patch.object(i18n, "PATH", directory+"/language"):
    for code, update_label, restart_label in [
        ("en", "Check for updates", "Restart required"),
        ("pl", "Sprawdź aktualizacje", "Wymagany restart"),
    ]:
        i18n.set_language(code)
        screen = ui.Browser(MagicMock())
        screen["items"].getSelectedIndex.return_value = 0
        screen.home()
        assert screen["version"].setText.call_args.args[0] == "v"+VERSION
        screen.choose("settings")
        assert next(row[0] for row in screen.rows if row[1] == "update") == update_label
        assert screen["version"].setText.call_args.args[0] == "v"+VERSION
        with patch.object(updater, "pending_restart", "0.4.11"):
            screen.refresh_version()
            assert screen["version"].setText.call_args.args[0] == "v0.4.11\n"+restart_label
            screen.back()
            assert screen["version"].setText.call_args.args[0] == "v0.4.11\n"+restart_label
        screen.refresh_version()
        assert screen["version"].setText.call_args.args[0] == "v"+VERSION
print("Version header, localized update label and pending restart display OK")

# Native restart must occur only after explicit confirmation.
with patch.dict(sys.modules, {"Screens.MessageBox": MagicMock(), "Screens.Standby": MagicMock()}):
    for code, expected in [("en", "Restart Enigma2 now?"), ("pl", "Czy zrestartować teraz Enigmę2?")]:
        with TemporaryDirectory() as directory, patch.object(i18n, "PATH", directory+"/language"):
            i18n.set_language(code)
            screen = ui.Browser(MagicMock())
            screen.ask_restart("0.4.11")
            args, kwargs = screen.session.openWithCallback.call_args
            assert expected in args[2]
            assert kwargs["default"] is False
            args[0](False)
            screen.session.open.assert_not_called()
            args[0](True)
            screen.session.open.assert_called_once_with(sys.modules["Screens.Standby"].TryQuitMainloop, 3, default_yes=False)
            screen.session.reset_mock()
            with patch.object(updater, "pending_restart", "0.4.11"):
                screen.check_update()
                assert expected in screen.session.openWithCallback.call_args.args[2]
print("Native restart prompt in both languages; decline and confirm paths OK")
