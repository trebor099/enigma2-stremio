"""Remote control regressions using the packaged FilmPlayer and mock navigation."""
import unittest
import types, sys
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
from StremioPL import player, i18n, resume
import tempfile, os, shutil

class Service(object):
    def __init__(self):
        self.current = self
        self.position = 0
        self.stops = self.queries = self.tracks = 0
    def toString(self): return '5001:fixture'
    def getCurrentlyPlayingServiceReference(self): return self.current
    def stopService(self):
        self.stops += 1
        self.movie.doEofInternal(True)
    def getCurrentService(self):
        self.queries += 1
        return self
    def seek(self): return self
    def getPlayPosition(self): return (0, self.position)
    def audioTracks(self):
        self.tracks += 1

class Controls(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        from StremioPL import watchhistory
        watchhistory.PATH = os.path.join(self.tmp,'watched.json')
        i18n.PATH = os.path.join(self.tmp,'lang')
        resume.PATH = os.path.join(self.tmp,'resume')
        self.nav = Service()
        self.session = Widget()
        self.session.nav = self.nav
        self.closed = []
        self.audio = []
        self.old = Screen.__dict__["__init__"]
        old = self.old
        def init_player(screen, session, ref):
            old(screen,session)
            screen.execing = True
        Screen.__init__ = init_player
        Screen.audioSelection = lambda screen: self.audio.append(screen.mid)
        self.oldclose = Screen.__dict__["close"]
        oldclose = self.oldclose
        def finish(screen, report):
            self.closed.append(report)
            oldclose(screen)
        Screen.close = finish
        Widget.start = lambda timer, ms, once: setattr(timer,'interval',ms)
    def tearDown(self):
        Screen.__init__ = self.old
        Screen.close = self.oldclose
        del Screen.audioSelection
        del Widget.start
        shutil.rmtree(self.tmp)
    def open(self, mode=5001):
        m = player.FilmPlayer(self.session,self.nav,'tt123',mode)
        self.nav.movie = m
        return m
    def test_yellow(self):
        for mode in (4097,5001,5002):
            m = self.open(mode)
            m['StremioText']['yellow']()
            self.assertFalse(m.audio_pending)
        self.assertEqual(self.audio,['tt123']*3)
    def test_loading_exit(self):
        i18n.set_language('pl')
        resume.save('tt123',97)
        m = self.open()
        m.sample()
        self.assertEqual(m.preference_timer.interval,6000)
        before = self.nav.queries
        m['StremioText']['cancel']()
        m['StremioText']['leavePlayerOnExit']()
        m.sample()
        self.assertEqual(self.nav.queries,before)
        self.assertEqual(self.nav.stops,1)
        self.assertEqual(self.closed,[u'Anulowano wczytywanie filmu.'])
        self.assertEqual(resume.read()['tt123'],97)
    def test_other_service(self):
        m = self.open()
        self.nav.current = Widget()
        self.nav.current.toString = lambda: 'other'
        m['StremioText']['leavePlayer']()
        self.assertEqual(self.nav.stops,0)
        self.assertTrue(m.closed)
    def test_normal_exit(self):
        m = self.open()
        self.nav.position = 30*90000
        m.sample()
        self.assertEqual(m.preference_timer.interval,500)
        m['StremioText']['leavePlayerOnExit']()
        self.assertEqual(self.nav.stops,0)
        self.assertEqual(resume.read()['tt123'],30)
    def test_normal_other_modes(self):
        for mode in (4097,5002):
            m = self.open(mode)
            self.nav.position = mode*90000
            m.sample()
            m['StremioText']['leavePlayer']()
            self.assertEqual(resume.read()['tt123'],mode)
        self.assertEqual(self.nav.stops,0)
    def test_other_modes(self):
        for mode in (4097,5002):
            m = self.open(mode)
            m['StremioText']['cancel']()
            self.assertTrue(m.closed)
        self.assertEqual(self.nav.stops,2)

if __name__ == '__main__':
    unittest.main(verbosity=2)
