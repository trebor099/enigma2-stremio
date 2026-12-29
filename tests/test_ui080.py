# -*- coding: utf-8 -*-
from __future__ import unicode_literals
import unittest, tempfile, shutil, os
from test_legacy074 import ui, Widget, stub, i18n, preferences, torrentio
from StremioPL import watchhistory as h, resume, metadata

Widget.start=lambda self,*args:None
class Label(Widget):
    pageUp=Widget.pageUp
    pageDown=Widget.pageDown
    def __init__(self,text):
        Widget.__init__(self)
        self.setText(text)
stub(str("Components.ScrollLabel"),ScrollLabel=Label)
from StremioPL.infocard import InfoCard
class Dialog(object):
    def openWithCallback(self,cb,cls,*args):
        self.callback=cb
        self.card=cls(self,*args)
class UI(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.mkdtemp()
        for mod in (i18n,preferences,h,resume):
            mod.PATH=os.path.join(self.tmp,mod.__name__)
        torrentio.ROOT=os.path.join(self.tmp,"torrentio")
        self.dialog=Dialog()
        self.browser=ui.Browser(self.dialog)
        self.browser.home()
        self.browser.run=lambda fn,done:done(fn(None))
    def tearDown(self):
        shutil.rmtree(self.tmp)
    def test_titles_info(self):
        b=self.browser
        self.assertIn(("Watch history","watchhistory"),b.rows)
        original=metadata.lookup
        metadata.lookup=lambda *args:{"name":"Film","description":"Opis testowy","description_source":"TMDB"}
        try:
            b.show_page("Movies",[("Film",("movie","tt5"),{"id":"tt5"})],b.open_title)
            b["actions"]["yellow"]()
            self.assertIn("Opis testowy",metadata.text(self.dialog.card["info"].text))
            self.dialog.callback("mark")
            self.assertTrue(h.read()["tt5"]["watched"])
            self.dialog.callback("mark")
            self.assertFalse(h.read()["tt5"]["watched"])
        finally: metadata.lookup=original
    def test_episodes(self):
        b=self.browser
        h.toggle("tt6:1:1","One")
        old=ui.api.episodes
        ui.api.episodes=lambda mid:[("One","tt6:1:1"),("Two","tt6:1:2")]
        try:
            b.series("tt6")
            self.assertEqual(b["items"].getSelectedIndex(),1)
            self.assertIn("1/2",b.title_text)
            b["items"].moveToIndex(0)
            b.probe()
            self.assertEqual(b["items"].getSelectedIndex(),1)
        finally:ui.api.episodes=old

if __name__=="__main__":
    unittest.main(verbosity=2)
