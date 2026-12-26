from test34 import *
from StremioPL import torrentio as t
from tempfile import TemporaryDirectory
from pathlib import Path
from urllib.error import HTTPError
import io
def blocked(fn,expect):
 try:fn()
 except t.Problem as e:
  assert expect in str(e) and 'testsecret' not in str(e),str(e)
 else: raise AssertionError
with TemporaryDirectory() as d:
 t.ROOT=d+'/cfg'
 c.KEY=d+'/token'
 t.save(c.KEY,'testsecret')
 assert not t.enabled()
 t.activate(True)
 assert t.config()=='realdebrid=testsecret'
 assert t.import_url('stremio://torrentio.strem.fun/sort=seeders%7Clanguage=polish%7Crealdebrid=macfake/manifest.json')==2
 assert t.config()=='sort=seeders%7Clanguage=polish%7Crealdebrid=testsecret'
 assert 'macfake' not in Path(t.ROOT+'.filters').read_text()
 blocked(lambda:t.import_url('https://example.com/realdebrid=macfake/manifest.json'),'Torrentio')
 link=t.BASE+'/resolve/realdebrid/testsecret/01234/null/0/Test.mkv'
 final='https://xyz.download.real-debrid.com/d/abc/Test.mkv'
 streams=[{'name':'[RD+] Torrentio 1080p','url':link},{'name':'[RD download] Torrentio 4K','url':link+'2'},{'name':'Torrentio','infoHash':'0'*40},{'name':'[RD+] Torrentio','url':'https://example.com/private'}]
 with patch.object(t,'call',return_value={'streams':streams}) as call:
  rows=t.streams('tt123:2:1')
  assert len(rows)==2 and '/stream/series/tt123:2:1.json' in call.call_args.args[0]
  assert 'testsecret' not in rows[0][0]
  b=ui.Browser(MagicMock());b.home()
  b.run=lambda fn,cb:cb(fn(Event()))
  b['items'].getSelectedIndex.return_value=0
  b.sources('tt123')
  assert b.action==b.addon_play and len(b.rows)==2
  b.play=MagicMock()
  b['items'].getCurrent.return_value=b.rows[0][0]
  b.pick()
  b.play.assert_called_once_with(('tt123',link),True)
  b['items'].getCurrent.return_value=b.rows[1][0]
  b.addon_play(b.rows[1][1])
  assert b.play.call_count==1
  b.session.openWithCallback.call_args.args[0](True)
  assert b.play.call_count==2
 pair=rows[0][1]
 with patch.object(t.request,'build_opener') as op:
  def redirect(target):
   op.return_value.open.side_effect=HTTPError(link,302,'',{'Location':target},io.BytesIO(b''))
  redirect(final)
  assert t.resolve(pair,Event())==final
  redirect('/videos/downloading_v3.mp4')
  blocked(lambda:t.resolve(pair,Event()),'przygotowuje')
  redirect('/videos/failed_infringement_v3.mp4')
  blocked(lambda:t.resolve(pair,Event()),'autorskie')
  redirect('https://example.com/leak')
  blocked(lambda:t.resolve(pair,Event()),'HTTPS')
  redirect(final+'?key=testsecret')
  blocked(lambda:t.resolve(pair,Event()),'HTTPS')
  op.return_value.open.side_effect=HTTPError(link,451,'',{},io.BytesIO(b''))
  blocked(lambda:t.resolve(pair,Event()),'451')
 t.activate(False)
 blocked(lambda:t.resolve(pair,Event()),'Włącz')
 print('Torrentio RD OK')
