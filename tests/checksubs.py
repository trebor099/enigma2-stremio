from StremioPL import subs
from unittest.mock import MagicMock
import sys
text='1\r\n00:00:02,000 --> 00:00:03,000\r\n<i>Łódź</i>\r\n\r\n2\r\n00:00:05,000 --> 00:00:08,123\r\nTest'
cues=subs.parse(text.encode('cp1250'))
assert cues==[(2000,3000,'Łódź'),(5000,8123,'Test')]
assert subs.parse(b'WEBVTT\n\n00:01.100 --> 00:02.321\nABC')==[(1100,2321,'ABC')]
assert not subs.allowed("https://subs5.strem.io.example.org/file")
for m in ['Screens.ChoiceBox','Screens.MessageBox','Screens.Screen','Screens.InfoBar','Components.ActionMap','Components.Label','enigma','twisted.internet.threads']:
 sys.modules[m]=MagicMock()
class Base(dict):
 def __init__(self,session,ref):
  self.session=session
  self.onClose=[]
  self.subtitle_window=MagicMock()
 def enableSubtitle(self,item): self.selected_subtitle=item
sys.modules['Screens.InfoBar'].MoviePlayer=Base
sys.modules['Screens.Screen'].Screen=Base
from StremioPL.player import FilmPlayer
p=FilmPlayer(MagicMock(),None,'tt1234')
p.begin(cues)
p.msg=MagicMock()
def seek(ms,expected):
 p.session.nav.getCurrentService().seek().getPlayPosition.return_value=(0,ms*90)
 p.update_caption()
 assert p.last==expected,(p.last,expected)
seek(2000,'Łódź')
seek(4000,'')
seek(8000,'Test')
seek(2010,'Łódź')
p.choose_sub(('','later'))
seek(2010,'')
seek(2510,'Łódź')
p.choose_sub(('','earlier'))
seek(2010,'Łódź')
p.choose_sub(('','off'))
assert not p.cues and p.selected_subtitle is None
p.enableSubtitle((1,2))
assert p.selected_subtitle is None
p.cleanup_subs()
print("subtitles OK")
