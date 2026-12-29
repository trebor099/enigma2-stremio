from test33 import *
from StremioPL import resume as r
from StremioPL import watchhistory as h
from tempfile import TemporaryDirectory
with TemporaryDirectory() as d:
 r.PATH=d+'/state'
 h.PATH=d+"/watched"
 mid='tt123:1:2'
 session=MagicMock()
 seek=session.nav.getCurrentService.return_value.seek.return_value
 seek.getLength.return_value=(0,6000*r.PTS)
 def at(n):seek.getPlayPosition.return_value=(0,n*r.PTS)
 p=FilmPlayer(session,None,mid,5001)
 p.loading_stream=False
 p.close=MagicMock()
 at(1234)
 p.leavePlayerOnExit()
 assert r.read()=={mid:1234}
 p=FilmPlayer(session,None,mid,5001,1234)
 at(1)
 p.sample()
 seek.seekTo.assert_called_once_with(1234*r.PTS)
 at(1235)
 p.sample()
 at(1340)
 p.close=MagicMock()
 p.leavePlayer()
 assert r.read()[mid]==1340
 b=ui.Browser(MagicMock())
 b.open_video=MagicMock()
 b.play((mid,'different-url'),True)
 cb=b.session.openWithCallback.call_args.args[0]
 opts=b.session.openWithCallback.call_args.kwargs['list']
 assert opts[0][0]=='Resume from 00:22:20'
 cb(None)
 b.open_video.assert_not_called()
 for item in opts:
  cb(item)
  assert b.open_video.call_args.args[-1]==item[1]
 b.play(('tt123:1:3','other'),True)
 assert b.open_video.call_args.args[-1]==0
 m=r.Bookmark(mid,1340)
 at(1)
 m.started-=31
 assert m.observe(session)
 m.commit('EXIT')
 assert r.read()[mid]==1340
 n=r.Bookmark(mid)
 at(42)
 n.observe(session)
 n.commit('EXIT')
 assert r.read()[mid]==42
 at(5998)
 n.observe(session)
 n.commit('EOF')
 assert not r.read()
 at(65)
 n.written-=61
 n.observe(session)
 assert r.read()[mid]==65
 print('Resume, restart, cancel, expiry, EOF, checkpoint OK')
