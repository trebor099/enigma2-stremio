from StremioPL import client as c
from unittest.mock import patch,MagicMock
from threading import Event
import tempfile, ast, pathlib, xml.etree.ElementTree as ET
for p in pathlib.Path('StremioPL').glob('*.py'):
    tree=ast.parse(p.read_text())
    for n in ast.walk(tree):
        if isinstance(n,ast.Constant) and isinstance(n.value,str) and n.value.startswith('<screen'): ET.fromstring(n.value)
with tempfile.NamedTemporaryFile() as f, patch.object(c.http,'build_opener') as op:
    f.write(b'fake');f.flush();c.KEY=f.name
    op.return_value.open.return_value.__enter__.return_value.read.return_value=b'{}'
    c.fetch(c.RD,'/test',{'files':'2'})
    req=op.return_value.open.call_args.args[0]
    assert req.data==b'files=2' and req.get_header('Authorization')=='Bearer fake'
    c.fetch(c.TO,'/test')
    assert not op.return_value.open.call_args.args[0].has_header('Authorization')
stop=Event()
stop.wait=lambda t:False
fs=[dict(id=1,path='1.mkv',selected=0),dict(id=2,path='2.mkv',selected=1)]
ready=dict(files=fs,status='downloaded',links=['second'])
with patch.object(c,'fetch',side_effect=[{'id':'abc'},dict(status='magnet_conversion'),dict(files=fs),{},dict(status='downloading'),ready,{'download':'https://example.org/2.mkv'}]) as mock:
    rows=c.files(('0'*40,1),stop)
    assert rows[0][1]==('abc','2')
    assert c.resolve(rows[0][1],stop).endswith('2.mkv')
    assert mock.call_args_list[3].args[2]=={'files':'2'} and mock.call_args.args[2]=={'link':'second'}
for info in [dict(status='error'),dict(status='downloading'),dict(ready,links=['a','b']),dict(ready,files=[dict(id=1,selected=1)])]:
    with patch.object(c,'fetch',return_value=info):
        try: c.resolve(('abc','2'),stop)
        except c.Problem: pass
        else: raise AssertionError
with patch.object(c,'fetch',return_value=dict(meta=dict(videos=[dict(season=2,episode=3)]))):
    assert c.episodes('tt1')[0][1]=='tt1:2:3'
with patch.object(c,'fetch',return_value={'streams':[{'infoHash':'A'*40,'fileIdx':0}]}) as m:
    assert c.streams('series','tt1:2:3')[0][1][1]==0 and m.call_args.args[1]=='/stream/series/tt1:2:3.json'
stop.set()
try: c.resolve(('abc','2'),stop)
except c.Problem: pass
else: raise AssertionError
print("OK")
handler=c.CatalogRedirect()
link='https://cinemeta-catalogs.strem.io/top/catalog/movie/top.json'
def redirect(src,target,headers={},data=None):
    return handler.redirect_request(c.http.Request(src,headers=headers,data=data),None,307,'',{},target)
assert redirect(c.CM,link).full_url==link
assert not redirect(c.RD,link)
assert not redirect(c.CM,link,{'Authorization':'fake'})
assert not redirect(c.CM,link.replace('https','http'))
assert not redirect(c.CM,link.replace('.io/','.io.example.com/'))
assert not redirect(c.CM,link,data=b'form')
print('redirects OK')
