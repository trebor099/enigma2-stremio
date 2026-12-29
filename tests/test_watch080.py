# -*- coding: utf-8 -*-
from __future__ import unicode_literals
import unittest, os, shutil, tempfile
from StremioPL import watchhistory as h, resume, metadata, i18n

class Watch(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        h.PATH=os.path.join(self.dir,"watched")
        resume.PATH=os.path.join(self.dir,"resume")
        i18n.PATH=os.path.join(self.dir,"language")
    def tearDown(self):
        shutil.rmtree(self.dir)
    def test_completion_and_resume(self):
        b=resume.Bookmark("tt1")
        b.title="Łódź"
        b.duration=1000
        b.position=899
        b.commit("EXIT")
        self.assertEqual(resume.read()["tt1"],899)
        self.assertFalse(h.read()["tt1"]["watched"])
        b.position=900
        b.commit("EXIT")
        self.assertTrue(h.read()["tt1"]["watched"])
        self.assertEqual(h.read()["tt1"]["title"],"Łódź")
        self.assertNotIn("tt1",resume.read())
        self.assertEqual(h.entries(True),[])
        self.assertEqual(os.stat(h.PATH).st_mode & 0o077,0)
    def test_episode_and_manual(self):
        a,b="tt2:1:1","tt2:1:2"
        self.assertTrue(h.toggle(a,"Serial S01E01"))
        resume.save(b,40)
        self.assertEqual(h.marker(a,h.read(),resume.read()),"[OK] ")
        self.assertEqual(h.marker(b,h.read(),resume.read()),"[>] ")
        self.assertEqual(h.entries(True)[0][0],b)
        self.assertFalse(h.toggle(a,"Serial S01E01"))
        self.assertFalse(h.read()[a]["watched"])
    def test_early_eof(self):
        b=resume.Bookmark("tt3")
        b.position=20
        b.commit("EOF")
        self.assertFalse(h.read()["tt3"]["watched"])
    def test_metadata(self):
        original=metadata.client.fetch
        calls=[]
        try:
            def fixture(base,path):
                calls.append((base,path))
                if base==metadata.TMDB:
                    return {"meta":{"name":"Łódź","description":"Opis testowy" if metadata.CONFIG["pl"] in path else "English fixture"}}
                return {"meta":{"name":"Original","description":"English fallback"}}
            metadata.client.fetch=fixture
            self.assertEqual(metadata.lookup("movie","tt4","pl")["description"],"Opis testowy")
            self.assertEqual(metadata.lookup("movie","tt4","en")["description"],"English fixture")
            metadata.lookup("movie","tt4","pl")
            self.assertEqual(len(calls),2)
            def fallback(base,path):
                if base==metadata.TMDB: raise ValueError()
                return {"meta":{"description":"English fallback"}}
            metadata.client.fetch=fallback
            result=metadata.lookup("movie","tt5","pl")
            self.assertEqual(result["description_source"],"Cinemeta (EN)")
            self.assertIn("English fallback",metadata.describe(result,"tt5"))
        finally:
            metadata.client.fetch=original

if __name__=="__main__":
    unittest.main(verbosity=2)
