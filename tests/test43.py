from test42 import *
import xml.etree.ElementTree as ET
widgets=ET.fromstring(ui.Browser.skin).findall('widget')
assert len(set(i.attrib['backgroundColor'] for i in widgets if i.attrib['position'].endswith(',554')))==4
rects=[]
for i in widgets:
 a=i.attrib
 x,y=map(int,a['position'].split(','))
 w,h=map(int,a['size'].split(','))
 assert x+w<=1080 and y+h<=610
 for name,l,t,r,bot in rects:
  if {name,a['name']}!={'poster','note'}:
   assert l>=x+w or x>=r or t>=y+h or y>=bot,(name,a['name'])
 rects.append((a['name'],x,y,x+w,y+h))
ui.Label=lambda *args: MagicMock()
b=ui.Browser(MagicMock())
b.home()
assert '4097' in b['blueKey'].setText.call_args.args[0]
b.toggle()
assert '5001' in b['blueKey'].setText.call_args.args[0]
b.action=b.addon_play
b.footer()
assert 'Test linku' in b['redKey'].setText.call_args.args[0]
print('Layout and footer OK')
