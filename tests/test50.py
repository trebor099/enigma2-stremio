"""Media language, native tracks and compatible manifest stream resources."""
from test47 import *
from StremioPL import preferences as pref, addons, subs
from StremioPL.player import FilmPlayer
from threading import Event
import json


with TemporaryDirectory() as d, patch.object(pref, "PATH", d+"/media.json"), \
     patch.object(addons, "PATH", d+"/addons.json"), \
     patch.object(pref, "decoder_language", return_value="de"):
    assert pref.get("audio") == pref.get("subtitles") == "auto"
    assert pref.effective("audio") == "de"
    assert pref.normalize("de_DE") == "de"
    assert pref.matches("ger/eng", "en")
    assert pref.matches("polski", "pl")
    pref.set_value("audio", "pl")
    assert pref.effective("audio") == "pl" and pref.effective("subtitles") == "de"
    assert os.stat(pref.PATH).st_mode & 0o777 == 0o600

    rows = [{"lang": lang, "url": "https://subs.strem.io/"+lang, "movieReleaseName": lang}
            for lang in ("ger", "pol", "eng")]
    with patch.object(subs, "get", return_value=json.dumps({"subtitles": rows}).encode()):
        assert [r[0] for r in subs.online("tt123")] == ["ger"]
        pref.set_value("subtitles", "all")
        assert len(subs.online("tt123")) == 3
        pref.set_value("subtitles", "en")
        assert [r[0] for r in subs.online("tt123")] == ["eng"]

    player = MagicMock()
    player.dead = player.ending = player.manual = False
    player.preference_attempts = 6
    player.audio_pending = player.subtitle_pending = True
    tracks = player.session.nav.getCurrentService.return_value.audioTracks.return_value
    tracks.getNumberOfTracks.return_value = 2
    tracks.getCurrentTrack.return_value = 0
    tracks.getTrackInfo.side_effect = lambda i: MagicMock(getLanguage=MagicMock(return_value=("eng","pol")[i]))
    player.getCurrentServiceSubtitle.return_value.getSubtitleList.return_value = [(0,0,0,0,"pol"), (0,1,0,0,"eng")]
    FilmPlayer.prefer_tracks(player)
    tracks.selectTrack.assert_called_once_with(1)
    player.enableSubtitle.assert_called_once_with((0,1,0,0,"eng"))
    FilmPlayer.prefer_tracks(player)
    assert tracks.selectTrack.call_count == player.enableSubtitle.call_count == 1
    player.audio_pending = player.subtitle_pending = True
    player.manual = True
    pref.set_value("audio","all")
    FilmPlayer.prefer_tracks(player)
    assert tracks.selectTrack.call_count == player.enableSubtitle.call_count == 1

    manifest = "https://example.org/private-config-secret/manifest.json"
    assert addons.manifest_url("stremio://example.org/manifest.json") == "https://example.org/manifest.json"
    assert not addons.secure_url("https://user:pass@example.org/file")
    assert not addons.secure_url("http://example.org/file")
    assert not addons.secure_url("https://example.org/a\\b")
    spec = {"types":["movie","series"],"resources":[{"name":"stream","types":["movie","series"],"idPrefixes":["tt"]}]}
    with patch.object(addons, "fetch", return_value=spec):
        row = addons.inspect(manifest)
    addons.add(row)
    assert addons.entries()[0]["enabled"]
    assert os.stat(addons.PATH).st_mode & 0o777 == 0o600
    assert row["name"] == "example.org"
    addons.change(manifest, "toggle")
    assert not addons.entries()[0]["enabled"]
    addons.change(manifest, "toggle")
    streams = {"streams":[
        {"url":"https://media.example.org/sample.mp4", "name":"1080p", "behaviorHints":{"notWebReady":True}},
        {"url":"https://example.org/private-config-secret/resolve"},
        {"url":"https://media.example.org/sample.mkv", "behaviorHints":{"proxyHeaders":{"request":{"Authorization":"fake"}}}},
        {"infoHash":"0"*40}, {"url":"https://media.example.org/archive.rar"},
        {"url":"http://media.example.org/file.mp4"},
    ]}
    with patch.object(addons, "fetch", side_effect=[spec, streams]) as fetch:
        result = addons.sources(row,"tt123:1:2")
        assert result == [("HTTPS source 1 • 1080p",("tt123:1:2","https://media.example.org/sample.mp4"))]
        assert fetch.call_args.args[0].endswith("/stream/series/tt123:1:2.json")
    with patch.object(addons, "fetch", return_value={"types":["movie"],"resources":["catalog"]}):
        try: addons.inspect(manifest)
        except addons.Problem: pass
        else: raise AssertionError("Incompatible manifest accepted")
    browser = ui.Browser(MagicMock())
    browser["items"].getSelectedIndex.return_value = 0
    browser.home()
    browser.choose("settings")
    assert {"audio_language","subtitle_language","addons"} <= {r[1] for r in browser.rows}
    browser.choose("addons")
    assert len(browser.rows) == 2
    browser.sources("tt123")
    assert browser.action == browser.provider_sources
    with patch.object(addons, "sources", return_value=result):
        browser.run=lambda fn,cb:cb(fn(Event()))
        browser.provider_sources(("tt123",row))
        assert browser.action == browser.external_play
        browser.play=MagicMock()
        browser.external_play(result[0][1])
        browser.play.assert_called_once_with(result[0][1],"external")
    addons.change(manifest,"remove")
    assert addons.entries() == []
print("Media language defaults, persistence, track selection, manifest settings and HTTPS sources OK")

# Disconnect is a network gate, not a deletion of the stored account token.
from StremioPL import torrentio
with TemporaryDirectory() as d, patch.object(torrentio,"ROOT",d+"/rd"), \
     patch.object(torrentio.api,"KEY",d+"/token"), patch.object(addons,"PATH",d+"/addons"):
    torrentio.save(torrentio.api.KEY,"testsecret")
    torrentio.activate(True)
    with patch.object(torrentio.api,"fetch",return_value={"type":"premium"}) as fetch:
        assert torrentio.test_account()["type"] == "premium"
        fetch.assert_called_once_with(torrentio.api.RD,"/user")
        torrentio.activate(False)
        fetch.reset_mock()
        try: torrentio.test_account()
        except torrentio.Problem as error: assert "disconnected" in str(error)
        else: raise AssertionError("Disconnected account contacted")
        assert Path(torrentio.api.KEY).exists()
        browser=ui.Browser(MagicMock())
        browser["items"].getSelectedIndex.return_value=0
        browser.home()
        assert browser.title_text == "Stremio PL"
        with patch.object(torrentio,"enabled",return_value=True):
            browser.home()
            assert browser.title_text == "Stremio PL"
        browser.choose("settings")
        browser.run=MagicMock()
        browser.choose("test")
        browser.run.assert_not_called()
        assert "disconnected" in browser["detail"].setText.call_args.args[0]
        browser.sources("tt123")
        assert "No active provider" in browser["detail"].setText.call_args.args[0]
        assert browser.session.openWithCallback.call_args.kwargs["list"][0][1] == "addons"
        browser.provider_sources(("tt123",None))
        browser.run.assert_not_called()
        browser.addon_play(("tt123","https://example.org/rd"))
        browser.run.assert_not_called()
        fetch.assert_not_called()
    addons.add({"url":"https://example.org/manifest.json","name":"example.org","enabled":True,"types":["movie"]})
    browser.sources("tt123")
    assert len(browser.rows) == 1 and browser.rows[0][1][1]["name"]=="example.org"
    addons.change("https://example.org/manifest.json","toggle")
    browser.provider_sources(browser.rows[0][1])
    assert "disabled" in browser["detail"].setText.call_args.args[0]
    browser.run.assert_not_called()
print("RD disconnect blocks account test, RD playback and stale provider; independent add-ons remain available")
