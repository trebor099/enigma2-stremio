# -*- coding: utf-8 -*-
"""English is the default for new installations."""
from __future__ import unicode_literals, print_function, division
from . import compat as C
import os
from .pl import PL

PATH = "/etc/enigma2/stremiopl.language"


def language():
    try:
        with C.open_text(PATH, encoding="ascii") as f:
            return "pl" if f.read(16).strip() == "pl" else "en"
    except (IOError,OSError, UnicodeError):
        return "en"


def set_language(value):
    if value not in ("en", "pl"):
        raise ValueError("Invalid language")
    temp = PATH + "." + C.hexbytes(os.urandom(8))
    try:
        with os.fdopen(os.open(temp, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "wb") as f:
            C.write_private(f,value)
        C.replace(temp, PATH)
    finally:
        try: os.unlink(temp)
        except OSError as exc:
            if exc.errno != 2: raise


def tr(text):
    return PL.get(text, text) if language() == "pl" else text
