# -*- coding: utf-8 -*-
from __future__ import unicode_literals
from Screens.Screen import Screen
from Components.ScrollLabel import ScrollLabel
from Components.ActionMap import ActionMap
from .metadata import describe
from .i18n import tr
try:
    from .compat import native
except ImportError:
    native = str

class InfoCard(Screen):
    skin = """<screen name="StremioPLInfo" position="center,center" size="1080,610" title="StremioPL" backgroundColor="#101827">
        <widget name="info" position="24,24" size="1032,485" font="Regular;24" foregroundColor="#eff3fa"/>
        <widget name="keys" position="24,530" size="1032,62" font="Regular;20" foregroundColor="#79e4c4"/>
    </screen>"""
    def __init__(self, session, mid, meta, can_mark):
        Screen.__init__(self, session)
        self["info"] = ScrollLabel(native(describe(meta,mid)))
        self["keys"] = ScrollLabel(native(tr("UP/DOWN scroll • OK play/select • EXIT back") +
                 ("\nRED: " + tr("Mark watched / unwatched") if can_mark else "")))
        self["actions"] = ActionMap([str("OkCancelActions"), str("DirectionActions"), str("ColorActions")],
            {"ok": lambda: self.close("play"), "cancel": lambda: self.close(None),
             "up": self["info"].pageUp, "down": self["info"].pageDown,
             "left": self["info"].pageUp, "right": self["info"].pageDown,
             "red": lambda: self.close("mark") if can_mark else None}, -2)
