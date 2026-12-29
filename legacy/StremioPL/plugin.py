# -*- coding: utf-8 -*-
from __future__ import unicode_literals, print_function, division
from . import compat as C
from .i18n import tr
from Plugins.Plugin import PluginDescriptor

def main(session, **kwargs):
    from .ui import Browser
    session.open(Browser)

def Plugins(**kwargs):
    # Python 2 must compare native byte names even with non-UTF8 DVB markers.
    return [PluginDescriptor(name=C.native("Stremio PL Legacy"), description=C.native(tr("Movies and series • Real-Debrid")),
                             where=PluginDescriptor.WHERE_PLUGINMENU, fnc=main)]
