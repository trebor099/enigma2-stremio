# -*- coding: utf-8 -*-
"""User-configured Stremio stream resources; no credentials shared across providers."""
from __future__ import unicode_literals, print_function, division
from . import compat as C
from collections import OrderedDict
import json
import os
import re
import ssl
import time
from .compat import request
from .compat import HTTPError
from .compat import urlsplit, quote, unquote
from .client import Problem
from .i18n import tr
from .torrentio import save, NoFollow
from .version import VERSION

PATH = "/etc/enigma2/stremiopl.addons.json"
TORRENTIO_MANIFEST = "https://torrentio.strem.fun/manifest.json"
MAX_ADDONS = 12
LIMIT = 2 * 1024 * 1024
_retry = {}


def secure_url(value):
    if not isinstance(value,C.string_types) or not C.ascii_only(value) or len(value) > 8192 or any(ord(c) < 33 or ord(c) == 127 for c in value):
        return False
    try:
        u = urlsplit(value)
        return bool(u.scheme == "https" and u.hostname and not u.username and not u.password and not u.fragment and u.port in (None, 443) and "\\" not in value)
    except ValueError:
        return False


def manifest_url(value):
    value = value.strip()
    if value.startswith("stremio://"):
        value = "https://" + value[10:]
    if not secure_url(value) or not urlsplit(value).path.endswith("/manifest.json") or urlsplit(value).query:
        raise Problem(tr("Enter a secure Stremio manifest.json URL."))
    return value


def fetch(url):
    if not secure_url(url):
        raise Problem(tr("Unsupported add-on URL."))
    host = urlsplit(url).netloc
    wait = int(_retry.get(host, 0) - C.monotonic() + 0.999)
    if wait > 0:
        raise Problem(tr("Add-on rate limit. Try again in %d s.") % wait)
    try:
        op = request.build_opener(NoFollow(), request.HTTPSHandler(context=C.tls_context()))
        req = C.make_request(url, headers={"Accept": "application/json", "User-Agent": "StremioPL/" + VERSION})
        with C.closing(op.open(req, timeout=15)) as response:
            raw = response.read(LIMIT + 1)
        if len(raw) > LIMIT:
            raise Problem(tr("Add-on response too large."))
        data = json.loads(raw)
        if not isinstance(data, dict):
            raise ValueError()
        return data
    except HTTPError as error:
        if error.code == 429:
            try: delay = max(30, min(600, int(error.headers.get("Retry-After", "60"))))
            except (TypeError, ValueError): delay = 60
            _retry[host] = C.monotonic() + delay
        code = error.code
        error.close()
        raise Problem(tr("Add-on HTTP %d.") % code)
    except Problem:
        raise
    except Exception:
        raise Problem(tr("Could not contact add-on. Check HTTPS and configuration."))


def resource_types(data, kind=None, mid=None):
    if not isinstance(data.get("types"), list) or not isinstance(data.get("resources"), list):
        return []
    types = []
    for item in data["resources"]:
        if item == "stream":
            spec = {}
        elif isinstance(item, dict) and item.get("name") == "stream":
            spec = item
        else:
            continue
        prefixes = spec.get("idPrefixes", data.get("idPrefixes", []))
        if not isinstance(prefixes, list) or (prefixes and not any(isinstance(p,C.string_types) and (mid.startswith(p) if mid else ("tt".startswith(p) or p.startswith("tt"))) for p in prefixes)):
            continue
        supported = spec.get("types", data["types"])
        if isinstance(supported, list):
            types += [typ for typ in ("movie", "series") if typ in supported and (kind is None or typ == kind)]
    return sorted(set(types))


def inspect(value):
    url = manifest_url(value)
    data = fetch(url)
    types = resource_types(data)
    if not types:
        raise Problem(tr("Add-on does not provide compatible IMDb movie or series streams."))
    # Display only validated hostname; remote labels may include secret configuration.
    return {"url": url, "name": urlsplit(url).hostname, "enabled": True, "types": types}


def entries():
    try:
        with C.open_text(PATH, encoding="utf-8") as file:
            if os.fstat(file.fileno()).st_mode & 0o077:
                return []
            rows = json.load(file)
        if not isinstance(rows,list): return []
        return [r for r in rows[:MAX_ADDONS] if isinstance(r, dict) and secure_url(r.get("url"))
                and isinstance(r.get("name"), C.string_types)
                and urlsplit(r["url"]).path.endswith("/manifest.json") and isinstance(r.get("types"), list)]
    except (IOError,OSError, ValueError, TypeError):
        return []


def store(rows):
    save(PATH, json.dumps(rows, ensure_ascii=False))


def add(row):
    rows = entries()
    if any(item["url"] == row["url"] for item in rows):
        raise Problem(tr("Add-on already exists."))
    if len(rows) >= MAX_ADDONS:
        raise Problem(tr("Too many add-ons."))
    store(rows + [row])


def change(url, operation):
    rows = entries()
    for i, row in enumerate(rows):
        if row["url"] == url:
            if operation == "remove":
                rows.pop(i)
            elif operation == "toggle":
                row["enabled"] = not row.get("enabled")
            else:
                raise ValueError("Invalid add-on operation")
            store(rows)
            return
    raise Problem(tr("Add-on not found."))


def sources(row, mid):
    if not C.fullmatch(r"tt[0-9]+(?::[0-9]+:[0-9]+)?", mid):
        raise Problem(tr("Invalid identifier."))
    kind = "series" if ":" in mid else "movie"
    manifest = manifest_url(row["url"])
    if not resource_types(fetch(manifest), kind, mid):
        return []
    url = manifest[:-len("manifest.json")] + "stream/" + kind + "/" + quote(mid, safe=":") + ".json"
    raw = fetch(url).get("streams", [])
    result = []
    if not isinstance(raw, list):
        return result
    for item in raw[:100]:
        if not isinstance(item, dict) or not secure_url(item.get("url")):
            continue
        hints = item.get("behaviorHints") or {}
        if not isinstance(hints, dict) or hints.get("proxyHeaders"):
            continue
        target = item["url"]
        if unquote(urlsplit(target).path).lower().endswith((".rar", ".zip", ".7z")):
            continue
        # Do not expose configured path segments (often account tokens) to the player.
        config_parts = [unquote(p) for p in urlsplit(manifest).path.split("/")[:-1] if len(p) >= 12]
        # Configured add-ons may encode key=value fields in the manifest but
        # place only the key value in a resolver URL. Never pass those to Enigma.
        credentials = [field.partition("=")[2] for part in config_parts for field in part.split("|")
                       if "=" in field and len(field.partition("=")[2]) >= 6]
        if any(part in unquote(target) for part in config_parts + credentials):
            continue
        if urlsplit(target).netloc == urlsplit(manifest).netloc and urlsplit(target).path.startswith("/resolve/"):
            continue
        # Extract only recognised format tags, never display arbitrary strings or URLs.
        description = " ".join(C.text(item.get(k) or "") for k in ("name", "title", "description"))[:2000]
        tags = re.findall(r"(?<![A-Za-z0-9])(?:2160p|1080p|720p|480p|4K|HDR10\+?|HDR|Dolby Vision|HEVC|H\.?(?:264|265)|x26[45]|AV1|AAC|E-?AC3|DTS|WEB-DL|BluRay)(?![A-Za-z0-9])", description, re.I)
        label = tr("HTTPS source %d") % (len(result)+1)
        if tags: label += " • " + " / ".join(OrderedDict.fromkeys(tags))[:100]
        result.append((label, (mid, target)))
    if not result and any(isinstance(item,dict) and item.get("infoHash") for item in raw):
        raise Problem(tr("Torrent-only sources require a separate streaming engine."))
    return result
