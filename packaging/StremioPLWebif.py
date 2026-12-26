"""Optional extension registration; never prevent OpenWebif startup."""
try:
    from Plugins.Extensions.WebInterface.WebChilds.Toplevel import addExternalChild
    from Plugins.Extensions.StremioPL import openwebif
    # OpenWebif's external menu reads (path, resource, name, API version,
    # has GUI, target). Open our full configuration page in a separate tab.
    openwebif.registered=bool(addExternalChild(("stremiopl",openwebif.ConfigResource(),"StremioPL",1,True,"_blank")))
except Exception:
    # Unsupported OpenWebif versions leave the independent SSH panel available.
    pass
