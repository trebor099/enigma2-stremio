"""Torrentio RD. Never hand a resolve URL containing credentials to Enigma."""
from .i18n import tr
import os, re, json, ssl, time
from urllib import request
from urllib.error import HTTPError
from urllib.parse import urlsplit, unquote, quote, urljoin
from . import client as api

Problem=api.Problem
HOST="torrentio.strem.fun"
BASE="https://"+HOST
ROOT="/etc/enigma2/stremiopl.torrentio"
OPTIONS=("providers","sort","language","qualityfilter","limit","minseeders","sizefilter","debridoptions")
UA="StremioPL/0.4.3 (OpenPLi)"
_next={}
class NoFollow(request.HTTPRedirectHandler):
    def redirect_request(self,*args): return None

def save(path,data):
    temp=path+"."+os.urandom(8).hex()
    try:
        with os.fdopen(os.open(temp,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600),"w") as f:
            f.write(data)
        os.replace(temp,path)
    finally:
        try: os.unlink(temp)
        except FileNotFoundError: pass

def enabled():
    return os.path.isfile(ROOT+".enabled")

def activate(on):
    if on:
        token()
        save(ROOT+".enabled","yes")
    elif enabled(): os.unlink(ROOT+".enabled")

def token():
    try:
        with open(api.KEY,encoding="ascii") as f:
            if os.fstat(f.fileno()).st_mode & 0o077: raise Problem("Ustaw chmod 600 na pliku tokena RD.")
            val=f.read(1024).strip()
            if re.fullmatch(r"[a-zA-Z0-9._~-]{6,512}",val): return val
    except (OSError,ValueError): pass
    raise Problem(tr("Sprawdź plik stremiopl.token."))

def filters(path):
    parts=[]
    for field in path.split("|"):
        if not field: continue
        k,sep,v=field.partition("=")
        if k not in OPTIONS or not sep or not re.fullmatch(r"[a-zA-Z0-9_,. +~-]{1,2048}",v):
            raise Problem(tr("Nieobsługiwany filtr Torrentio."))
        parts.append(k+"="+v)
    return "|".join(parts)

def import_url(value):
    u=urlsplit(value.strip())
    if u.scheme not in ("stremio","https") or u.netloc!=HOST or u.query or u.fragment:
        raise Problem("Wymagany link Torrentio RD.")
    path=unquote(u.path).strip("/").split("/")
    if len(path)!=2 or path[1] not in ("manifest.json","configure"):
        raise Problem("Skopiuj link instalacyjny Torrentio RD.")
    fields=path[0].split("|")
    keys=[part[11:] for part in fields if part.startswith("realdebrid=")]
    if len(keys)!=1 or not keys[0]: raise Problem("Brak konfiguracji Real-Debrid.")
    profile=filters("|".join(f for f in fields if not f.startswith("realdebrid=")))
    save(ROOT+".filters",profile)
    return len(profile.split("|")) if profile else 0

def config():
    if not enabled(): raise Problem(tr("Włącz Torrentio RD w menu głównym."))
    profile=""
    if os.path.exists(ROOT+".filters"):
        with open(ROOT+".filters") as f: profile=filters(f.read().strip())
    return quote((profile+"|" if profile else "")+"realdebrid="+token(),safe="=,")

def is_rd(u):
    return u.scheme=="https" and bool(re.fullmatch(r"(?:[a-zA-Z0-9-]+\.)*real-debrid\.(?:com|net)(?::443)?",u.netloc))

def check_target(url,key):
    if not isinstance(url,str) or not url.isascii() or any(ord(x)<33 or ord(x)==127 for x in url): return False
    try: u=urlsplit(url)
    except ValueError: return False
    if is_rd(u): return key not in unquote(url)
    return u.scheme=="https" and u.netloc==HOST and unquote(u.path).startswith("/resolve/realdebrid/"+key+"/")

def call(url,resolve=False):
    if not enabled(): raise Problem(tr("Torrentio RD jest wyłączone."))
    pending=max(api.remaining(),int(_next.get("until",0)-time.monotonic()+.999))
    if pending>0: raise Problem(tr("Limit zapytań. Spróbuj za %d s.")%pending)
    try:
        op=request.build_opener(NoFollow(),request.HTTPSHandler(context=ssl.create_default_context()))
        req=request.Request(url,headers={"User-Agent":UA,"Accept":"*/*" if resolve else "application/json"})
        with op.open(req,timeout=30) as r:
            if resolve: raise Problem(tr("Torrentio nie zwróciło przekierowania do RD."))
            raw=r.read(8388609)
            if len(raw)>8388608: raise Problem(tr("Za duża odpowiedź Torrentio."))
            return json.loads(raw)
    except HTTPError as e:
        try:
            if resolve and e.code in (301,302,303,307,308):
                return urljoin(BASE+"/",e.headers.get("Location",""))
            if e.code==429:
                with api._rd_lock: delay=api.pause_rd(e.headers.get("Retry-After"))
                _next["until"]=time.monotonic()+delay
                raise Problem(tr("Torrentio • HTTP 429 • spróbuj za %d s.")%delay)
            if e.code==451: raise Problem(tr("Torrentio • HTTP 451 • ograniczenie prawne."))
            raise Problem("Torrentio • HTTP %d"%e.code)
        finally: e.close()
    except Problem: raise
    except Exception: raise Problem(tr("Torrentio • sprawdź połączenie, TLS lub ustawienia.")) from None

def streams(mid):
    if not re.fullmatch(r"tt[0-9]+(?::[0-9]+:[0-9]+)?",mid): raise Problem(tr("Nieprawidłowy identyfikator."))
    kind="series" if ":" in mid else "movie"
    key=token()
    response=call(BASE+"/"+config()+"/stream/"+kind+"/"+mid+".json")
    items=response.get("streams") if isinstance(response,dict) else None
    if not isinstance(items,list): raise Problem(tr("Błędna lista źródeł Torrentio."))
    rows=[]
    for item in items:
        if not isinstance(item,dict): continue
        name=str(item.get("name") or "")
        desc=str(item.get("title") or item.get("description") or "")
        label=" ".join((name+" "+desc).split()).replace(key,"***")
        url=item.get("url")
        if not re.search(r"\[RD(?:\+| download)\]",label,re.I): continue
        if not check_target(url,key): continue
        if key in unquote(label) or "https://" in label.lower(): label=name.replace(key,"***") if key not in unquote(name) and "https://" not in name.lower() else "[RD] Film"
        rows.append((label[:360],(mid,url)))
    if not rows: raise Problem(tr("Brak linków RD dla tego tytułu. Sprawdź filtry i konto w menu Torrentio RD."))
    return rows

def resolve(pair,stop):
    mid,url=pair
    if stop.is_set(): raise Problem("Anulowano")
    if not enabled(): raise Problem(tr("Włącz Torrentio RD."))
    key=token()
    if not check_target(url,key): raise Problem(tr("Odśwież listę źródeł."))
    if is_rd(urlsplit(url)): return url
    dest=call(url,True)
    u=urlsplit(dest)
    if u.netloc==HOST and u.path.startswith("/videos/"):
        messages={"downloading":tr("RD przygotowuje plik. Wróć do listy i sprawdź później."),
          "failed_infringement":tr("RD zablokował ten plik ze względu na prawa autorskie."),
          "failed_access":tr("Sprawdź klucz i ważność konta RD."),"failed_rar":tr("RD zwrócił archiwum RAR."),
          "limits_exceeded":tr("Osiągnięto limit usługi."),"blocked_access":tr("Dostęp zablokowany."),
          "failed_unavailable":tr("Plik jest niedostępny."),"failed_too_big":tr("Plik jest za duży.")}
        raise Problem(next((v for k,v in messages.items() if u.path.startswith("/videos/"+k)), tr("Torrentio nie może otworzyć pliku.")))
    if not is_rd(u) or not check_target(dest,key): raise Problem("Nie otrzymano bezpiecznego adresu HTTPS Real-Debrid.")
    if unquote(u.path).lower().endswith((".rar",".zip",".7z")): raise Problem(tr("RD zwrócił archiwum."))
    return dest

if __name__=="__main__":
    import sys
    try:
        count=import_url(sys.stdin.read(8193))
        print("Zapisano filtry Torrentio:",count,"• token dekodera bez zmian.")
    except Exception:
        print("Import nieudany. Skopiuj link instalacyjny Torrentio RD z torrentio.strem.fun.")
        sys.exit(1)

