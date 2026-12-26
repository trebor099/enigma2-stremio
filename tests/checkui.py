from unittest.mock import MagicMock
import sys,os
for m in ['Components.Pixmap','Screens.Screen','Screens.VirtualKeyBoard','Screens.InfoBar','Components.ActionMap','Components.Label','Components.MenuList','enigma','twisted.internet.threads']:
    sys.modules[m]=MagicMock()
class Screen(dict):
    def __init__(self,session):
        self.onClose=[]
        self.onLayoutFinish=[]
        self.session=session
sys.modules['Screens.Screen'].Screen=Screen
from StremioPL import ui
b=ui.Browser(MagicMock())
b['items'].getSelectedIndex.return_value=0
b.home()
assert b.rows[0][1]=='movie'
b.run=lambda fn,done:done(fn(None))
ui.api.titles=lambda k,q:[('Test','tt1',{'id':'tt1'}),('Test2','tt2',{'id':'tt2'})]
b.pick()
assert b.rows[0][1]==('movie',None)
b.search()
assert b.session.openWithCallback.call_args.kwargs['title']=='Tytuł filmu'
b['items'].getSelectedIndex.return_value=1
b.detail()
assert b.wanted=='tt1'
b.active_id='tt1'
b.got_cover(b'abc')
b['items'].getSelectedIndex.return_value=2
b.detail()
b.finished(ptr='old')
assert not b['poster'].instance.setPixmap.called
b.active_id='tt2'
b.decoder.startDecode.return_value=0
b.got_cover(b'abc')
path=b.image_path
b.finished(ptr='new')
assert not os.path.exists(path)
b['poster'].instance.setPixmap.assert_called_once_with('new')
b.end_covers()
print('UI OK')
