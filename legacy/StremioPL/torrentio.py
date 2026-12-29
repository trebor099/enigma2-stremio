# -*- coding: utf-8 -*-
"""Torrentio RD. Never hand a resolve URL containing credentials to Enigma."""
from __future__ import unicode_literals, print_function, division
from . import compat as C
from .i18n import tr
from .version import VERSION
import os, re, json, ssl, time
from .compat import request
from .compat import HTTPError
from .compat import urlsplit, unquote, quote, urljoin
from . import client as api

Problem=api.Problem
HOST="torrentio.strem.fun"
BASE="https://"+HOST
ROOT="/etc/enigma2/stremiopl.torrentio"
OPTIONS=("providers","sort","language","qualityfilter","limit","minseeders","sizefilter","debridoptions")
UA="StremioPL/" + VERSION + " (Enigma2)"
_next={}
class NoFollow(request.HTTPRedirectHandler):
    def redirect_request(self,*args): return None

def save(path,data):
    temp=path+"."+C.hexbytes(os.urandom(8))
    try:
        with os.fdopen(os.open(temp,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600),"wb") as f:
            C.write_private(f,data)
        C.replace(temp,path)
    finally:
        try: os.unlink(temp)
        except OSError as exc:
            if exc.errno != 2: raise

def enabled():
    return os.path.isfile(ROOT+".enabled")

def activate(on):
    if on:
        token()
        save(ROOT+".enabled","yes")
    elif enabled(): os.unlink(ROOT+".enabled")

def test_account():
    """A retained key is not an active connection; do not contact RD when disabled."""
    if not enabled():
        raise Problem(tr("Real-Debrid is disconnected. Connect it in Settings first."))
    token()
    return api.fetch(api.RD, "/user")


def token():
    try:
        with C.open_text(api.KEY,encoding="ascii") as f:
            if os.fstat(f.fileno()).st_mode & 0o077: raise Problem(tr('Set permissions on the RD token file to 600.'))
            val=f.read(1024).strip()
            if C.fullmatch(r"[a-zA-Z0-9._~-]{6,512}",val): return val
    except (IOError,OSError,ValueError): pass
    raise Problem(tr('Check the stremiopl.token file.'))

def filters(path):
    parts=[]
    for field in path.split("|"):
        if not field: continue
        k,sep,v=field.partition("=")
        if k not in OPTIONS or not sep or not C.fullmatch(r"[a-zA-Z0-9_,. +~-]{1,2048}",v):
            raise Problem(tr('Unsupported Torrentio filter.'))
        parts.append(k+"="+v)
    return "|".join(parts)

def import_url(value):
    u=urlsplit(value.strip())
    if u.scheme not in ("stremio","https") or u.netloc!=HOST or u.query or u.fragment:
        raise Problem(tr('Torrentio RD link required.'))
    path=unquote(u.path).strip("/").split("/")
    if len(path)!=2 or path[1] not in ("manifest.json","configure"):
        raise Problem(tr('Copy the Torrentio RD installation link.'))
    fields=path[0].split("|")
    keys=[part[11:] for part in fields if part.startswith("realdebrid=")]
    if len(keys)!=1 or not keys[0]: raise Problem(tr('Missing Real-Debrid configuration.'))
    profile=filters("|".join(f for f in fields if not f.startswith("realdebrid=")))
    save(ROOT+".filters",profile)
    return len(profile.split("|")) if profile else 0

def config():
    if not enabled(): raise Problem(tr('Enable Torrentio RD in Settings.'))
    profile=""
    if os.path.exists(ROOT+".filters"):
        with open(ROOT+".filters") as f: profile=filters(f.read().strip())
    return quote((profile+"|" if profile else "")+"realdebrid="+token(),safe="=,")

def is_rd(u):
    return u.scheme=="https" and bool(C.fullmatch(r"(?:[a-zA-Z0-9-]+\.)*real-debrid\.(?:com|net)(?::443)?",u.netloc))

def check_target(url,key):
    if not isinstance(url,C.string_types) or not C.ascii_only(url) or any(ord(x)<33 or ord(x)==127 for x in url): return False
    try: u=urlsplit(url)
    except ValueError: return False
    if is_rd(u): return key not in unquote(url)
    return u.scheme=="https" and u.netloc==HOST and unquote(u.path).startswith("/resolve/realdebrid/"+key+"/")

def call(url,resolve=False):
    if not enabled(): raise Problem(tr('Torrentio RD is disabled.'))
    pending=max(api.remaining(),int(_next.get("until",0)-C.monotonic()+.999))
    if pending>0: raise Problem(tr('Rate limit. Try again in %d s.')%pending)
    try:
        op=request.build_opener(NoFollow(),request.HTTPSHandler(context=C.tls_context()))
        req=C.make_request(url,headers={"User-Agent":UA,"Accept":"*/*" if resolve else "application/json"})
        with C.closing(op.open(req,timeout=30)) as r:
            if resolve: raise Problem(tr('Torrentio did not return an RD redirect.'))
            raw=r.read(8388609)
            if len(raw)>8388608: raise Problem(tr('Torrentio response too large.'))
            return json.loads(raw)
    except HTTPError as e:
        try:
            if resolve and e.code in (301,302,303,307,308):
                return urljoin(BASE+"/",e.headers.get("Location",""))
            if e.code==429:
                with api._rd_lock: delay=api.pause_rd(e.headers.get("Retry-After"))
                _next["until"]=C.monotonic()+delay
                raise Problem(tr('Torrentio • HTTP 429 • try again in %d s.')%delay)
            if e.code==451: raise Problem(tr('Torrentio • HTTP 451 • legal restriction.'))
            raise Problem("Torrentio • HTTP %d"%e.code)
        finally: e.close()
    except Problem: raise
    except Exception: raise Problem(tr('Torrentio • check your connection, TLS or settings.'))

def streams(mid):
    if not C.fullmatch(r"tt[0-9]+(?::[0-9]+:[0-9]+)?",mid): raise Problem(tr('Invalid identifier.'))
    kind="series" if ":" in mid else "movie"
    key=token()
    response=call(BASE+"/"+config()+"/stream/"+kind+"/"+mid+".json")
    items=response.get("streams") if isinstance(response,dict) else None
    if not isinstance(items,list): raise Problem(tr('Invalid Torrentio sources list.'))
    rows=[]
    for item in items:
        if not isinstance(item,dict): continue
        name=C.text(item.get("name") or "")
        desc=C.text(item.get("title") or item.get("description") or "")
        label=" ".join((name+" "+desc).split()).replace(key,"***")
        url=item.get("url")
        if not re.search(r"\[RD(?:\+| download)\]",label,re.I): continue
        if not check_target(url,key): continue
        if key in unquote(label) or "https://" in label.lower(): label=name.replace(key,"***") if key not in unquote(name) and "https://" not in name.lower() else "[RD] Film"
        rows.append((label[:360],(mid,url)))
    if not rows: raise Problem(tr('No RD links for this title. Check Torrentio filters and account.'))
    return rows

def resolve(pair,stop):
    mid,url=pair
    if stop.is_set(): raise Problem(tr('Cancelled'))
    if not enabled(): raise Problem(tr('Enable Torrentio RD.'))
    key=token()
    if not check_target(url,key): raise Problem(tr('Refresh the sources list.'))
    if is_rd(urlsplit(url)): return url
    dest=call(url,True)
    u=urlsplit(dest)
    if u.netloc==HOST and u.path.startswith("/videos/"):
        messages={"downloading":tr('RD is preparing the file. Return to the list and try later.'),
          "failed_infringement":tr('RD blocked this file for copyright reasons.'),
          "failed_access":tr('Check your RD key and account status.'),"failed_rar":tr('RD returned a RAR archive.'),
          "limits_exceeded":tr('Service limit reached.'),"blocked_access":tr('Access blocked.'),
          "failed_unavailable":tr('File unavailable.'),"failed_too_big":tr('File is too large.')}
        raise Problem(next((v for k,v in messages.items() if u.path.startswith("/videos/"+k)), tr('Torrentio cannot open the file.')))
    if not is_rd(u) or not check_target(dest,key): raise Problem(tr('No secure Real-Debrid HTTPS URL received.'))
    if unquote(u.path).lower().endswith((".rar",".zip",".7z")): raise Problem(tr('RD returned an archive.'))
    return dest

if __name__=="__main__":
    import sys
    try:
        count=import_url(sys.stdin.read(8193))
        print(C.native(tr('Torrentio filters saved:')),count,C.native(tr('• receiver token unchanged.')))
    except Exception:
        print(C.native(tr('Import failed. Copy the Torrentio RD installation link from torrentio.strem.fun.')))
        sys.exit(1)
