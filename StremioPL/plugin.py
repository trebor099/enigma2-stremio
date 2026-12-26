from .i18n import tr
from Plugins.Plugin import PluginDescriptor

def main(session, **kwargs):
    from .ui import Browser
    session.open(Browser)

def Plugins(**kwargs):
    return [PluginDescriptor(name="Stremio PL",description=tr('Movies and series • Real-Debrid'),where=PluginDescriptor.WHERE_PLUGINMENU,fnc=main)]
