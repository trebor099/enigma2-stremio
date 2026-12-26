from StremioPL import client as c
from unittest.mock import patch
import tempfile,io
def error(status,n,headers):
 return c.HTTPError('https://example.org',status,'',headers,io.BytesIO(('{"error_code":%d}'%n).encode()))
def run(expected):
 try: c.fetch(c.RD,'/torrents/addMagnet',{'magnet':'test'})
 except c.Problem as e: print(e); assert expected in str(e)
 else: raise AssertionError
with tempfile.NamedTemporaryFile() as f, patch.object(c.http,'build_opener') as op,patch.object(c.time,'monotonic') as clock:
 f.write(b'fake');f.flush();c.KEY=f.name
 clock.return_value=1
 send=op.return_value.open
 send.side_effect=[error(429,34,{}),error(429,34,{}),error(429,34,{'Retry-After':'90'}),error(451,35,{})]
 run('60 s')
 clock.return_value=11
 run('50 s')
 assert send.call_count==1
 clock.return_value=61
 run('120 s')
 clock.return_value=181
 run('90 s')
 clock.return_value=271
 run('RD 35')
 assert c.remaining()==0 and send.call_count==4
