from test33 import *
from threading import Event
b=ui.Browser(MagicMock())
b.home()
b['items'].getSelectedIndex.return_value=0
b.run=lambda fn,done:done(fn(Event()))
b.play=MagicMock()
r=[("movie.mkv",("a","4"))]
with patch.object(c,'files',return_value=r):
 b.files(('a',0))
 b.play.assert_called_once_with(('a','4'))
b.play.reset_mock()
with patch.object(c,'files',return_value=r+r):
 b.files(('a',0))
 b.play.assert_not_called()
stop=Event()
stop.wait=lambda t:False
msgs=[]
stop.progress=msgs.append
ready=dict(status="downloaded",links=["x"],files=[dict(id=4,selected=1)])
with patch.object(c,'fetch',side_effect=[{}]+[dict(status='downloading',progress=23,speed=1048576,seeders=2)]*24+[ready,dict(download='https://example.com/a')]):
 assert c.resolve(('a','4'),stop).endswith('/a')
assert '23.0%' in msgs[1] and '1.00 MiB' in msgs[1]
with patch.object(c,'fetch',side_effect=[{},ready,dict(filename='sample.rar')]):
 try:c.resolve(('a','4'),stop)
 except c.Problem as e:assert 'archiwum' in str(e)
 else:raise AssertionError
print("Auto / manual / polling / archive OK")
