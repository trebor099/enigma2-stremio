from .i18n import tr
from Plugins.Plugin import PluginDescriptor

def main(session, **kwargs):
    from .ui import Browser
    session.open(Browser)

def session_start(reason, **kwargs):
    if reason == 0 and kwargs.get("session") is not None:
        from .webconfig import bind_receiver
        bind_receiver(kwargs["session"])


def Plugins(**kwargs):
    return [PluginDescriptor(name="Stremio PL",description=tr('Movies and series • Real-Debrid'),where=PluginDescriptor.WHERE_PLUGINMENU,fnc=main),
            PluginDescriptor(where=PluginDescriptor.WHERE_SESSIONSTART,fnc=session_start)]
