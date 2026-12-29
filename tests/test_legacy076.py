# -*- coding: utf-8 -*-
"""Offline Legacy updates using fake GitHub responses and a local opkg stand-in."""
from __future__ import print_function
import os, tempfile, shutil, json, hashlib, unittest
from test_legacy074 import ui, Widget, stub, i18n, preferences, torrentio
from StremioPL import legacy_updater as u, gui_compat

TAG = 'legacy-v0.8.1'
PACKAGE = 'StremioPL_0.8.1_py2_all.ipk'
DATA = b'fixture'
SUM = (hashlib.sha256(DATA).hexdigest() + '  ' + PACKAGE + '\n').encode('ascii')

def release(version):
    tag = 'legacy-v' + version
    names = ['StremioPL_' + version + '_py2_all.ipk', 'SHA256SUMS']
    return dict(tag_name=tag, prerelease=True, published_at='today',
                assets=[dict(name=n, state='uploaded', browser_download_url=u.DOWNLOAD+tag+'/'+n) for n in names])

class Dialog(object):
    def openWithCallback(self, cb, screen, text, kind, **kw):
        self.answer, self.text, self.options = cb, text, kw
    def open(self, *args, **kw):
        self.opened = args

class Updates(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        from StremioPL import watchhistory
        watchhistory.PATH = os.path.join(self.tmp,'watched.json')
        self.original = (u.fetch,u.find_opkg,u.VERSION_PATH,u.LOG_PATH)
        u.VERSION_PATH = os.path.join(self.tmp,'version.py')
        u.LOG_PATH = os.path.join(self.tmp,'update.log')
        i18n.PATH = os.path.join(self.tmp,'language')
        preferences.PATH = os.path.join(self.tmp,'media')
        torrentio.ROOT = os.path.join(self.tmp,'addon')
        self.opkg = os.path.join(self.tmp,'opkg')
        self.payload = DATA
        self.releases = [release('0.8.1')]
        def fetch(url,limit):
            if url == u.RELEASES: return json.dumps(self.releases).encode('ascii')
            self.assertTrue(url.startswith(u.DOWNLOAD+TAG+'/'))
            if url.endswith('SHA256SUMS'): return SUM
            self.assertTrue(url.endswith(PACKAGE))
            return self.payload
        u.fetch = fetch
        u.find_opkg = lambda: self.opkg
        self.script(0)
    def tearDown(self):
        u.fetch,u.find_opkg,u.VERSION_PATH,u.LOG_PATH = self.original
        u.pending_restart = False
        shutil.rmtree(self.tmp)
    def script(self, code, version='0.8.1'):
        with open(self.opkg,'w') as f:
            f.write("""#!/bin/sh
case "$1" in
 update) exit 1 ;;
 install) test "$(cat "$2")" = fixture || exit 2
 echo 'VERSION = "%s"' > "$(dirname "$0")/version.py"
 exit %d ;;
 status) echo 'Version: 0.8.1'
 echo 'Status: install ok installed' ;;
 *) exit 5 ;;
esac
""" % (version,code))
        os.chmod(self.opkg,0o700)
    def test_select(self):
        draft = release('1.0.0')
        draft['draft'] = True
        bad = release('2.0.0')
        bad['assets'].pop()
        self.releases = [release('0.8.0'),draft,bad,dict(release('4.0.0'),tag_name='v4.0.0')]
        self.assertIsNone(u.check())
        self.releases.extend([release('0.8.10'),release('0.8.9')])
        self.assertEqual(u.check(),('legacy-v0.8.10',True))
        self.assertFalse(u.allowed('https://github.com.invalid/'))
        self.assertFalse(u.allowed('http://github.com/'))
    def test_reject(self):
        for tag in ('v0.8.1','legacy-v0.8.0','legacy-v0.7.5','legacy-v0.8.1/extra'):
            self.assertRaises(u.Problem,u.install,tag,lambda x:None)
        self.assertRaises(u.Problem,u.expected_hash,SUM+SUM,PACKAGE)
        self.payload = b'corrupt'
        self.assertRaises(u.Problem,u.install,TAG,lambda x:None)
        self.assertFalse(os.path.exists(u.VERSION_PATH))
        self.assertFalse(u.installing())
    def test_opkg_failure(self):
        self.script(255)
        with self.assertRaises(u.Problem) as e:
            u.install(TAG,lambda x:None)
        self.assertIn('255',u.C.text(e.exception))
        self.assertFalse(u.pending_restart)
        self.assertEqual(os.stat(u.LOG_PATH).st_mode & 0o077,0)
    def test_stale(self):
        self.script(0,'0.8.0')
        self.assertRaises(u.Problem,u.install,TAG,lambda x:None)
        self.assertFalse(u.pending_restart)
    def test_update_menu(self):
        gui_compat.MessageBox.TYPE_YESNO = 1
        gui_compat.MessageBox.TYPE_INFO = 2
        stub('Screens.Standby',TryQuitMainloop=Widget)
        d = Dialog()
        b = ui.Browser(d)
        b.home()
        def run(fn,done):
            job = Widget()
            job.progress = lambda text:None
            done(fn(job))
            b.installing = False
        b.run = run
        for lang,label in [('en',u'Check for updates'),('pl',u'Sprawdź aktualizacje')]:
            i18n.set_language(lang)
            b.settings()
            self.assertIn((label,'update'),b.rows)
            b.choose('update')
            self.assertIn('0.8.1',d.text)
            self.assertFalse(d.options['default'])
            d.answer(False)
            self.assertFalse(os.path.exists(u.VERSION_PATH))
        b.choose('update')
        d.answer(True)
        self.assertEqual(u.pending_restart,'0.8.1')
        self.assertIn('0.8.1',u.C.text(b['version'].text))
        d.answer(False)
        self.assertFalse(hasattr(d,'opened'))
        self.assertRaises(u.Problem,u.check)
        b.choose('update')
        d.answer(True)
        self.assertEqual(d.opened,(Widget,3))

if __name__ == '__main__':
    unittest.main(verbosity=2)
