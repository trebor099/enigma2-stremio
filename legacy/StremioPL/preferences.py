# -*- coding: utf-8 -*-
"""Receiver language preferences, independent of the plugin UI language."""
from __future__ import unicode_literals, print_function, division
from . import compat as C
import json
import os
import re
from .i18n import tr
from .torrentio import save

PATH = "/etc/enigma2/stremiopl.media.json"
# ISO 639-1, common ISO 639-2 aliases, English display name.
LANGUAGES = (
    ("pl", "pol", "Polish"), ("en", "eng", "English"), ("de", "deu ger", "German"),
    ("fr", "fra fre", "French"), ("es", "spa", "Spanish"), ("it", "ita", "Italian"),
    ("pt", "por", "Portuguese"), ("nl", "nld dut", "Dutch"), ("cs", "ces cze", "Czech"),
    ("sk", "slk slo", "Slovak"), ("uk", "ukr", "Ukrainian"), ("ru", "rus", "Russian"),
    ("hu", "hun", "Hungarian"), ("ro", "ron rum", "Romanian"), ("sv", "swe", "Swedish"),
    ("da", "dan", "Danish"), ("no", "nor nob nno nb nn", "Norwegian"),
    ("fi", "fin", "Finnish"), ("el", "ell gre", "Greek"), ("tr", "tur", "Turkish"),
    ("ar", "ara", "Arabic"), ("he", "heb", "Hebrew"), ("ja", "jpn", "Japanese"),
    ("ko", "kor", "Korean"), ("zh", "zho chi cmn", "Chinese"), ("hi", "hin", "Hindi"),
    ("bg", "bul", "Bulgarian"), ("hr", "hrv", "Croatian"), ("sr", "srp", "Serbian"),
    ("sl", "slv", "Slovenian"), ("lt", "lit", "Lithuanian"), ("lv", "lav", "Latvian"),
    ("et", "est", "Estonian"), ("id", "ind", "Indonesian"), ("th", "tha", "Thai"),
    ("vi", "vie", "Vietnamese")
)
NAMES = {code: name for code, _, name in LANGUAGES}
ALIASES = {alias: code for code, aliases, name in LANGUAGES
           for alias in (code,) + tuple(aliases.split()) + (name.lower(),)}
ALIASES.update({"polski":"pl", "deutsch":"de", "français":"fr", "español":"es", "italiano":"it", "português":"pt"})


def normalize(value):
    value = C.text(value or "").strip().lower().replace("_", "-")
    value = value.split("-")[0]
    return ALIASES.get(value, value if C.fullmatch(r"[a-z]{2,3}", value) and value != "und" else "")


def decoder_language():
    try:
        from Components.Language import language
        return normalize(language.getLanguage())
    except (ImportError, AttributeError, TypeError):
        return ""


def get(kind):
    try:
        with C.open_text(PATH, encoding="utf-8") as file:
            value = json.load(file).get(kind)
        if value in ("auto", "all") + tuple(NAMES):
            return value
    except (IOError,OSError, ValueError, AttributeError, TypeError):
        pass
    return "auto"


def set_value(kind, value):
    if kind not in ("audio", "subtitles") or value not in ("auto", "all") + tuple(NAMES):
        raise ValueError("Invalid media language")
    data = {key: get(key) for key in ("audio", "subtitles")}
    data["player"] = player()
    data[kind] = value
    save(PATH, json.dumps(data))


def effective(kind):
    value = get(kind)
    return decoder_language() if value == "auto" else "" if value == "all" else value


def label(code, kind="subtitles"):
    from .pl import PL
    from .i18n import language
    if code == "auto":
        return tr("Automatic (decoder language)")
    if code == "all":
        return tr("All languages") if kind == "subtitles" else tr("No preference")
    name = NAMES.get(code, code.upper())
    return PL.get(name, name) if language() == "pl" else name


def choices(kind):
    return [(label(code, kind), code) for code in ("auto",) + tuple(row[0] for row in LANGUAGES) + ("all",)]


def matches(value, code):
    return bool(code and any(normalize(part) == code for part in re.split(r"[/,; ]+", C.text(value))))

def player():
    try:
        with C.open_text(PATH, encoding="utf-8") as file:
            value = json.load(file).get("player")
        if type(value) is int and value in (4097,5001,5002):
            return value
    except (IOError,OSError,ValueError,AttributeError,TypeError):
        pass
    return 4097


def set_player(value):
    mode=int(value)
    if mode not in (4097,5001,5002): raise ValueError("Invalid player")
    data={key:get(key) for key in ("audio","subtitles")}
    data["player"]=mode
    save(PATH,json.dumps(data))
