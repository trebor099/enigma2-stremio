# -*- coding: utf-8 -*-
"""Local, account-independent watch state. Keys are IMDb movie/episode IDs."""
from __future__ import unicode_literals
import io
import json
import os
import time
from tempfile import mkstemp
from threading import RLock
from . import resume

PATH = "/etc/enigma2/stremiopl.watched.json"
_lock = RLock()

def read():
    try:
        with io.open(PATH, encoding="utf-8") as f:
            data = json.load(f)
        return dict((key, value) for key, value in data.items()
                    if resume.valid(key) and isinstance(value, dict))
    except (IOError, OSError, ValueError, AttributeError, TypeError):
        return {}

def _write(data):
    fd, path = mkstemp(prefix=".stremiopl-watched-", dir=os.path.dirname(PATH))
    try:
        with os.fdopen(fd, "wb") as out:
            out.write(json.dumps(data, ensure_ascii=True).encode("ascii"))
        os.rename(path, PATH)
    finally:
        if os.path.exists(path):
            os.unlink(path)

def record(mid, title="", watched=False, position=0, duration=0, manual=False):
    if not resume.valid(mid):
        return
    with _lock:
        rows = read()
        old = rows.get(mid, {})
        rows[mid] = {"title": (title or old.get("title") or mid)[:250],
                     "watched": bool(watched or (old.get("watched") and not manual)),
                     "position": int(position), "duration": int(duration),
                     "updated": int(time.time())}
        _write(rows)

def toggle(mid, title):
    previous = read().get(mid, {})
    watched = not previous.get("watched")
    record(mid, title, watched, manual=True)
    if watched:
        resume.save(mid, 0)
    return watched

def entries(continuing=False):
    saved = read()
    bookmarks = resume.read()
    ids = list(set(saved) | set(bookmarks))
    ids.sort(key=lambda mid: (saved.get(mid, {}).get("updated", 0), mid), reverse=True)
    return [(mid, saved.get(mid, {}).get("title") or mid, saved.get(mid, {}))
            for mid in ids if not continuing or (mid in bookmarks and not saved.get(mid, {}).get("watched"))]

def marker(mid, saved, bookmarks):
    if saved.get(mid, {}).get("watched"):
        return "[OK] "
    if mid in bookmarks:
        return "[>] "
    return "    "
