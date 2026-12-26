"""Optional extension registration; never prevent OpenWebif startup."""
try:
    from Plugins.Extensions.WebInterface.WebChilds.Toplevel import addExternalChild
    from Plugins.Extensions.StremioPL import openwebif
    openwebif.registered=bool(addExternalChild(("stremiopl",openwebif.ConfigResource(),"StremioPL")))
except Exception:
    # Unsupported OpenWebif versions leave the independent SSH panel available.
    pass
