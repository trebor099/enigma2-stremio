from checkui import *
from checksubs import FilmPlayer
from unittest.mock import patch
from StremioPL import client as c
b=ui.Browser(MagicMock())
b.home()
for expected in [5001,5002,4097]:
 b.toggle()
 assert b.mode==expected
for why in ['doEofInternal','leavePlayerOnExit','leavePlayer']:
 p=FilmPlayer(MagicMock(),None,'tt123',5002)
 p.execing=True
 p.loading_stream=False
 p.close=MagicMock()
 if why=='doEofInternal':p.doEofInternal(True)
 else:getattr(p,why)()
 p.doEofInternal(True)
 assert p.close.call_count==1 and '5002' in p.close.call_args.args[0]
with patch.object(c.http,'build_opener') as op:
 r=op.return_value.open.return_value.__enter__.return_value
 r.status=206
 for sig,fmt in [(b'\x1aE\xdf\xa3','MKV'),(b'<html>','HTML'),(b'','empty')]:
  r.read.return_value=sig
  result=c.probe('https://example.com/private')
  assert fmt in result and 'private' not in result
  req=op.return_value.open.call_args.args[0]
  assert req.get_header('Range')=='bytes=0-31' and not req.has_header('Authorization')
print('OK')
