# -*- coding: utf-8 -*-
"""Fetch localized Stremio metadata on demand, with Cinemeta as fallback."""
from __future__ import unicode_literals
from collections import OrderedDict
import json
import re
import time
from threading import Lock
from . import client, resume
from .i18n import tr
try:
    from . import compat as C
    text = C.text
except ImportError:
    text = str

# Configurations encode {"language":"pl-PL"} / {"language":"en-US"}
# using LZ-string compressToEncodedURIComponent, as supported by tmdb-addon.
TMDB = "https://tmdb.elfhosted.com"
CONFIG = {"pl": "N4IgNghgdg5grhGBTEAuEAHMBaACgGRAF8g", "en": "N4IgNghgdg5grhGBTEAuESoFoCqBlEAXyA"}
_cache = OrderedDict()
_lock = Lock()

def lookup(kind, mid, lang, fallback=None):
    if kind not in ("movie", "series") or not resume.valid(mid):
        raise ValueError("Invalid metadata ID")
    lang = "pl" if lang == "pl" else "en"
    base = mid.split(":")[0]
    key = (kind, base, lang)
    with _lock:
        cached = _cache.get(key)
        if cached and time.time() - cached[0] < 1800:
            return dict(cached[1])
    path = "/meta/%s/%s.json" % (kind, base)
    local = {}
    try:
        result = client.fetch(TMDB, "/" + CONFIG[lang] + path)
        local = result.get("meta", {})
        if not isinstance(local, dict):
            local = {}
    except Exception:
        pass
    original = dict(fallback or {})
    if not local.get("description"):
        try:
            result = client.fetch(client.CM, path).get("meta", {})
            if isinstance(result, dict):
                original.update(result)
        except Exception:
            pass
    result = dict(original)
    result.update((k, v) for k, v in local.items() if v)
    result["description_source"] = "TMDB (%s)" % ("pl-PL" if lang == "pl" else "en-US") if local.get("description") else "Cinemeta (EN)"
    result["id"] = base
    with _lock:
        if local.get("description"):
            _cache[key] = (time.time(), result)
            while len(_cache) > 12:
                _cache.popitem(last=False)
    return dict(result)

def clean(value):
    if isinstance(value, (tuple, list)):
        return ", ".join(clean(x) for x in value[:12] if x)
    if isinstance(value, dict):
        return clean(value.get("name", ""))
    return text(value or "")

def describe(meta, mid):
    title = clean(meta.get("name")) or mid
    if ":" in mid:
        _, season, episode = mid.split(":")
        title += " • S%02dE%02d" % (int(season), int(episode))
    lines = [title, ""]
    for label, value in (
        ("Year", meta.get("releaseInfo") or meta.get("year")),
        ("Genre", meta.get("genres") or meta.get("genre")),
        ("Runtime", meta.get("runtime")),
        ("Rating", meta.get("imdbRating")),
        ("Director", meta.get("director")),
        ("Cast", meta.get("cast") or meta.get("actors")),
    ):
        if value:
            lines.append(tr(label) + " — " + clean(value)[:500])
    overview = clean(meta.get("description"))
    if ":" in mid:
        for ep in meta.get("videos") or []:
            if isinstance(ep,dict) and (ep.get("id")==mid or
                (text(ep.get("season"))==season and text(ep.get("episode"))==episode)):
                episode_name=clean(ep.get("title") or ep.get("name"))
                if episode_name: lines.append(tr("Episode")+" — "+episode_name)
                episode_overview=clean(ep.get("overview") or ep.get("description"))
                if episode_overview: overview=episode_overview
                break
    lines.extend(["", tr("Synopsis"), overview[:12000] or tr("No description available."),
                  "", tr("Metadata source") + " — " + clean(meta.get("description_source"))])
    return "\n".join(lines)
