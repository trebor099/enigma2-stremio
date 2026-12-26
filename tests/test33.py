from test31 import *
b=ui.Browser(MagicMock())
b.home()
b['items'].getSelectedIndex.return_value=4
b.pick()
assert len(b.rows)==6
for name,item in b.rows:
 b.localtest(item)
 mode,zero,path=ui.eServiceReference.call_args.args
 assert (mode,path[-3:])==item and os.path.isfile(path)
 b.session.openWithCallback.call_args.args[0]("EOF")
b.back()
assert b.action==b.choose
print("6 tests OK")
