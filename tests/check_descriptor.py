# -*- coding: utf-8 -*-
from __future__ import print_function
import types,sys
class Descriptor(object):
    WHERE_PLUGINMENU=1
    def __init__(self, **kw): self.__dict__.update(kw)
    def __lt__(self,other): return self.name < other.name
sys.modules['Plugins']=types.ModuleType('Plugins')
sys.modules['Plugins.Plugin']=types.ModuleType('Plugins.Plugin')
sys.modules['Plugins.Plugin'].PluginDescriptor=Descriptor
from StremioPL import compat,plugin,i18n
compat.LEGACY=True
for lang in ('pl','en'):
    i18n.language=lambda:lang
    item,=plugin.Plugins()
    assert type(item.name) is bytes and type(item.description) is bytes
    assert item.name==b'Stremio PL Legacy'
    for first in (True,False):
        rows=[item,Descriptor(name=b'\x86Other\x87')]
        if first: rows.reverse()
        assert sorted(rows)[0] is item
print("Simulated byte-string menu sort passed PL and EN")
