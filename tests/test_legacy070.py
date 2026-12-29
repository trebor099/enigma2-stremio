# -*- coding: utf-8 -*-
"""Run with PYTHONPATH=legacy on Python 2.7.18 and Python 3."""
from __future__ import print_function, unicode_literals
import os
import shutil
import stat
import tempfile
import unittest
from StremioPL import compat as C, i18n, client, torrentio, addons, preferences, resume, subs

class LegacyTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.originals = []
        for mod, key in [(i18n,"PATH"), (client,"KEY"), (torrentio,"ROOT"),
                         (addons,"PATH"), (preferences,"PATH"), (resume,"PATH")]:
            self.originals.append((mod,key,getattr(mod,key)))
            setattr(mod,key,os.path.join(self.folder, mod.__name__.split(".")[-1]))
    def tearDown(self):
        for mod,key,value in self.originals:
            setattr(mod,key,value)
        shutil.rmtree(self.folder)
    def test_language_and_state(self):
        self.assertEqual(i18n.language(),"en")
        i18n.set_language("pl")
        self.assertEqual(i18n.tr("Settings"),"Ustawienia")
        preferences.set_value("audio","pl")
        preferences.set_player(5001)
        self.assertEqual(preferences.get("audio"),"pl")
        self.assertEqual(preferences.player(),5001)
        resume.save("tt123",100)
        self.assertEqual(resume.read()["tt123"],100)
        self.assertEqual(stat.S_IMODE(os.stat(i18n.PATH).st_mode),0o600)
    def test_verified_tls_and_text(self):
        self.assertEqual(C.quote("Łódź",safe=""),"%C5%81%C3%B3d%C5%BA")
        self.assertTrue(C.fullmatch(r"tt[0-9]+","tt123"))
        self.assertFalse(C.fullmatch(r"tt[0-9]+","tt123\n"))
        self.assertTrue(C.tls_context().check_hostname)
        self.assertGreater(C.monotonic(),0)
    def test_catalog_unicode(self):
        original = client.fetch
        client.fetch = lambda base,path: {"metas":[{"id":"tt123","name":"Łódź","year":2024}]}
        try:
            self.assertEqual(client.titles("movie","Łódź")[0][0],"Łódź  2024")
        finally: client.fetch = original
    def test_subtitles(self):
        rows=subs.parse("1\n00:00:01,000 --> 00:00:02,000\nŻółć\n\n".encode("utf-8"))
        self.assertEqual(rows,[(1000,2000,"Żółć")])
    def test_account_and_addon(self):
        torrentio.save(client.KEY,"fixture-key")
        torrentio.activate(True)
        self.assertTrue(torrentio.enabled())
        self.assertTrue(torrentio.check_target("https://cdn.real-debrid.com/video.mp4",torrentio.token()))
        self.assertFalse(torrentio.check_target("https://evil.example/fixture-key",torrentio.token()))
        torrentio.activate(False)
        with self.assertRaises(client.Problem): torrentio.test_account()
        row={"url":"https://example.org/private-test-key/manifest.json","name":"example.org","enabled":True,"types":["movie"]}
        addons.add(row)
        self.assertEqual(addons.entries(),[row])
        old=addons.fetch
        def fixture(url):
            if url.endswith("manifest.json"): return {"types":["movie"],"resources":["stream"]}
            return {"streams":[{"url":"https://media.example/private-test-key/file.mp4"},
                               {"url":"https://media.example/sample.mp4"}]}
        addons.fetch=fixture
        try:
            self.assertEqual(len(addons.sources(row,"tt123")),1)
            self.assertEqual(addons.sources(row,"tt123")[0][1][1],"https://media.example/sample.mp4")
        finally: addons.fetch=old

if __name__ == "__main__":
    unittest.main()
