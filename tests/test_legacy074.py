# -*- coding: utf-8 -*-
"""Exercise the installed plugin with strict Enigma2 stand-ins, offline."""
from __future__ import print_function
import os, sys, tempfile, types, unittest, shutil, json, time
from collections import OrderedDict
from email.utils import formatdate
from threading import Event
import StremioPL
from StremioPL import compat as C, preferences, client, i18n, resume, torrentio, addons, subs

def native(s):
    if type(s) is not str:
        raise TypeError("expected native str")
    return s

class Screen(dict):
    def __init__(self, session):
        self.session = session
        self.onClose, self.onLayoutFinish = [], []
        self.closed = False
    def close(self):
        self.closed = True
        for cb in self.onClose:
            cb()

class Widget(object):
    def __init__(self, *args, **kw):
        self.onSelectionChanged, self.callback = [], []
        self.PictureData = self
        self.index = 0
    def setText(self, s): self.text = native(s)
    def setList(self, rows): self.rows = [native(s) for s in rows]
    def getCurrent(self): return self.rows[self.index]
    def getSelectedIndex(self): return self.index
    def moveToIndex(self, i): self.index = i
    def get(self): return []
    def stop(self): pass
    hide = up = down = pageUp = pageDown = stop
    def setPara(self, args): self.color = native(args[-1])
    def startDecode(self, path):
        self.path = native(path)
        return 1
    def openWithCallback(self, done, player, ref, mid, mode):
        self.ref = ref

class Ref(object):
    def __init__(self, mode, flags, path): self.path = native(path)
    def setName(self, value): self.name = native(value)

def actions(contexts, mapping, priority):
    for ctx in contexts: native(ctx)
    return mapping

def stub(name, **values):
    mod = types.ModuleType(name)
    mod.__dict__.update(values)
    sys.modules[name] = mod
    if '.' in name:
        parent, child = name.rsplit('.',1)
        setattr(sys.modules[parent],child,mod)

for name in ['Components','Screens','twisted','twisted.internet']:
    stub(name)
for name in ['Components.Label','Components.MenuList','Components.Pixmap',
             'Screens.ChoiceBox','Screens.MessageBox','Screens.VirtualKeyBoard']:
    stub(name, **{name.split('.')[-1]: Widget})
stub('Components.ActionMap', ActionMap=actions)
stub('Screens.Screen', Screen=Screen)
stub('Screens.InfoBar', MoviePlayer=Screen)
stub('twisted.internet.threads', deferToThread=None)
stub('enigma', eTimer=Widget, ePicLoad=Widget, eServiceReference=Ref, getDesktop=None)
from StremioPL import ui, player, gui_compat

class Regression(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        from StremioPL import watchhistory
        watchhistory.PATH = os.path.join(self.tmp,'watched.json')
        for mod in (i18n, preferences, resume, addons):
            mod.PATH = os.path.join(self.tmp, mod.__name__)
        torrentio.ROOT = os.path.join(self.tmp, 'torrentio')
        self.b = ui.Browser(Widget())
        self.b.home()
    def tearDown(self):
        shutil.rmtree(self.tmp)
    def test_exit(self):
        b = self.b
        back = b['actions']['cancel']
        for lang in ('en', 'pl'):
            i18n.set_language(lang)
            b.choose('settings')
            b.choose('addons')
            back()
            self.assertEqual(len(b.history),1)
            job = b.job = Event()
            back()
            self.assertTrue(job.is_set())
            self.assertEqual(len(b.history),1)
            back()
            self.assertEqual(b.history,[])
            self.assertEqual(b['items'].index,len(b.rows)-1)
            self.assertFalse(b.closed)
        back()
        self.assertTrue(b.closed)
    def test_local_player(self):
        for ext in ('mkv','mp4'):
            self.b.localtest((5001,ext))
            self.assertTrue(os.path.isfile(self.b.session.ref.path))
            self.assertIn(ext.upper(),self.b.session.ref.name)
    def test_cover(self):
        b = self.b
        b.wanted = b.active_id = 'tt123'
        b.got_cover(C.fromhex(u'ffd8ff'))
        self.assertFalse(os.path.exists(b.decoder.path))
        self.assertTrue(b.decoder.path.endswith('.jpg'))
    def test_bookmarks(self):
        with open(resume.PATH,'wb') as out:
            C.write_private(out,json.dumps(OrderedDict(('tt%d'%i, 42) for i in range(300))))
        resume.save('tt301', 55)
        saved = resume.read()
        self.assertEqual(len(saved),300)
        self.assertNotIn('tt0',saved)
        self.assertEqual(saved['tt301'],55)
    def test_text(self):
        self.assertEqual(C.text(client.Problem(u'Błąd')),u'Błąd')
        self.assertEqual(subs.parse(u'00:01.000 --> 00:02.000\nŁódź'.encode('cp1250'))[0][2],u'Łódź')
        self.assertEqual([x[1] for x in preferences.choices('audio')][1:3],['pl','en'])
    def test_retry_after(self):
        delay = client.pause_rd(formatdate(time.time()+120, usegmt=True))
        self.assertTrue(115 <= delay <= 122)

if __name__ == '__main__':
    root = os.path.dirname(StremioPL.__file__)
    for name in sorted(os.listdir(root)):
        if name.endswith('.py'):
            with open(os.path.join(root,name),'rb') as src:
                compile(src.read(), name, 'exec', 0, True)
    unittest.main(verbosity=2)
