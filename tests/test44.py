from test43 import *
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import patch
import importlib
from StremioPL import torrentio

with TemporaryDirectory() as d:
    root = d + "/config"
    token = d + "/token"
    Path(token).write_text("testsecret")
    Path(token).chmod(0o600)
    with patch.object(torrentio, "ROOT", root), patch.object(torrentio.api, "KEY", token):
        torrentio.activate(True)
        assert torrentio.enabled()
        assert Path(root + ".enabled").read_text() == "yes"
        browser = ui.Browser(MagicMock())
        browser.home()
        browser.choose("settings")
        assert any("Disconnect" in r[0] for r in browser.rows)
        torrentio.activate(False)
        assert not torrentio.enabled()
        assert Path(token).exists()
        browser.sources("tt123")
        assert "Settings" in browser["detail"].setText.call_args.args[0]
print("Settings and persistent connection marker OK")
