# -*- coding: utf-8 -*-
"""Convert display strings at the old Enigma2 Python/C++ boundary."""
from . import compat as C
from Components.Label import Label as BaseLabel
from Components.MenuList import MenuList as BaseMenuList
from Screens.ChoiceBox import ChoiceBox as BaseChoiceBox
from Screens.MessageBox import MessageBox as BaseMessageBox
from Screens.VirtualKeyBoard import VirtualKeyBoard as BaseKeyboard

if not C.LEGACY:
    Label, MenuList, ChoiceBox, MessageBox, VirtualKeyBoard = BaseLabel, BaseMenuList, BaseChoiceBox, BaseMessageBox, BaseKeyboard
else:
    class Label(BaseLabel):
        def __init__(self, value=""):
            BaseLabel.__init__(self, C.native(value))
        def setText(self, value):
            BaseLabel.setText(self, C.native(value))

    class MenuList(BaseMenuList):
        def setList(self, rows):
            BaseMenuList.setList(self, [C.native(row) for row in rows])
        def getCurrent(self):
            value = BaseMenuList.getCurrent(self)
            return C.text(value) if value is not None else None

    class ChoiceBox(BaseChoiceBox):
        def __init__(self, session, title="", list=None, **kwargs):
            rows = [(C.native(row[0]),) + tuple(row[1:]) for row in (list or [])]
            BaseChoiceBox.__init__(self, session, title=C.native(title), list=rows, **kwargs)

    class MessageBox(BaseMessageBox):
        def __init__(self, session, text, *args, **kwargs):
            BaseMessageBox.__init__(self, session, C.native(text), *args, **kwargs)

    class VirtualKeyBoard(BaseKeyboard):
        def __init__(self, session, title="", text="", **kwargs):
            BaseKeyboard.__init__(self, session, title=C.native(title), text=C.native(text), **kwargs)
