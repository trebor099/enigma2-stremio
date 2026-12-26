"""Regression tests for the GitHub updater without network or a real opkg."""
from test45 import *
from StremioPL import updater
from StremioPL.version import VERSION
import hashlib

def release(tag, prerelease=False):
    package = "StremioPL_" + tag[1:] + "_all.ipk"
    return {"tag_name": tag, "published_at": "2026-01-01",
            "prerelease": prerelease, "draft": False,
            "assets": [{"name": name, "state": "uploaded",
                        "browser_download_url": updater.DOWNLOAD + tag + "/" + name}
                       for name in (package, "SHA256SUMS")]}

installed = updater.version_tuple(VERSION)
next_tag = "v%d.%d.%d" % (installed[0], installed[1], installed[2] + 1)
higher_tag = "v%d.%d.%d" % (installed[0], installed[1], installed[2] + 3)
old = release("v" + VERSION)
new = release(next_tag, True)
newer = release(higher_tag)
invalid = release("v9.0.0")
invalid["assets"][0]["browser_download_url"] = "https://example.com/file"
draft = release("v10.0.0")
draft["draft"] = True
assert updater.select_release([old, new, newer, invalid, draft]) == (higher_tag, False)
assert updater.select_release([old, new]) == (next_tag, True)
assert updater.select_release([old]) is None
assert not updater.allowed("https://github.com.example.com/file")
assert not updater.allowed("http://github.com/file")
assert updater.allowed("https://release-assets.githubusercontent.com/file")

payload = b"synthetic package"
checksum = (hashlib.sha256(payload).hexdigest() + "  StremioPL_" + next_tag[1:] + "_all.ipk\n").encode()
with patch.object(updater, "save_log"), patch.object(updater, "verify_installed") as verify, \
     patch.object(updater.shutil, "which", return_value="/usr/bin/opkg"), \
     patch.object(updater, "fetch", side_effect=[checksum, payload]), \
     patch.object(updater.subprocess, "run") as process:
    def inspected(args, **kwargs):
        if args == ["/usr/bin/opkg", "update"]:
            return MagicMock(returncode=1, stdout=b"fixture")  # Cached package lists can still work.
        assert args[:2] == ["/usr/bin/opkg", "install"]
        assert Path(args[2]).read_bytes() == payload
        process.path = args[2]
        return MagicMock(returncode=0, stdout=b"fixture")
    process.side_effect = inspected
    updater.install(next_tag, MagicMock())
    assert process.call_args_list[0].args[0] == ["/usr/bin/opkg", "update"]
    assert process.call_count == 2
    verify.assert_called_once_with("/usr/bin/opkg", next_tag[1:])
    assert not Path(process.path).exists()
    assert updater.pending_restart
    updater.pending_restart = False

with patch.object(updater, "save_log"), patch.object(updater, "verify_installed") as verify, \
     patch.object(updater.shutil, "which", return_value="/usr/bin/opkg"), \
     patch.object(updater, "fetch", side_effect=[checksum, b"corrupted"]), \
     patch.object(updater.subprocess, "run") as process:
    try:
        updater.install(next_tag, MagicMock())
        assert False
    except updater.Problem as error:
        assert "checksum mismatch" in str(error)
    process.assert_not_called()

with patch.object(updater, "save_log"), patch.object(updater, "verify_installed") as verify, \
     patch.object(updater.shutil, "which", return_value="/usr/bin/opkg"), \
     patch.object(updater, "fetch", side_effect=[checksum, payload]), \
     patch.object(updater.subprocess, "run", return_value=MagicMock(returncode=1, stdout=b"fixture")):
    try:
        updater.install(next_tag, MagicMock())
        assert False
    except updater.Problem:
        assert not updater.pending_restart

browser = ui.Browser(MagicMock())
browser.home()
browser.choose("settings")
assert any(row[1] == "update" for row in browser.rows)
browser.installing = True
browser.job = MagicMock()
browser.back()
browser.job.set.assert_not_called()
print("GitHub update selection, checksum, install failures and UI guard OK")
