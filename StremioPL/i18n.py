"""English is the default for new installations."""
import os
from .pl import PL

PATH = "/etc/enigma2/stremiopl.language"


def language():
    try:
        with open(PATH, encoding="ascii") as f:
            return "pl" if f.read(16).strip() == "pl" else "en"
    except (OSError, UnicodeError):
        return "en"


def set_language(value):
    if value not in ("en", "pl"):
        raise ValueError("Invalid language")
    temp = PATH + "." + os.urandom(8).hex()
    try:
        with os.fdopen(os.open(temp, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "w") as f:
            f.write(value)
        os.replace(temp, PATH)
    finally:
        try: os.unlink(temp)
        except FileNotFoundError: pass


def tr(text):
    return PL.get(text, text) if language() == "pl" else text
