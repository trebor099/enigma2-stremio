# -*- coding: utf-8 -*-
from __future__ import unicode_literals, print_function, division
from . import compat as C
from .i18n import tr
from .version import VERSION
import os, re, json, ssl
from .compat import request as http
from .compat import HTTPError
from .compat import urlencode, quote, urlsplit

class CatalogRedirect(http.HTTPRedirectHandler):
    http_error_308 = http.HTTPRedirectHandler.http_error_302
    max_redirections = 4
    hosts = {"v3-cinemeta.strem.io", "cinemeta-catalogs.strem.io"}
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        allowed = self.hosts
        if (req.get_method() != "GET" or req.has_header("Authorization")
                or urlsplit(req.get_full_url()).netloc not in allowed
                or urlsplit(newurl).scheme != "https"
                or urlsplit(newurl).netloc not in allowed):
            return None
        if C.LEGACY and code == 308:
            return C.make_request(newurl, headers=dict(req.header_items()))
        return http.HTTPRedirectHandler.redirect_request(self, req, fp, code, msg, headers, newurl)



CM = "https://v3-cinemeta.strem.io"
TO = "https://torrentio.strem.fun"
RD = "https://api.real-debrid.com/rest/1.0"
KEY = "/etc/enigma2/stremiopl.token"

class Problem(Exception):
    pass

import time
from threading import Lock
_rd_lock = Lock()
_rd_until = 0.0
_rd_failures = 0

def remaining():
    return max(0, int(_rd_until - C.monotonic() + 0.999999))

def pause_rd(header):
    global _rd_until, _rd_failures
    _rd_failures = min(5, _rd_failures+1)
    try:
        seconds = int(header)
        if seconds < 0: raise ValueError()
    except (ValueError,TypeError):
        try:
            from email.utils import parsedate_tz, mktime_tz
            seconds = int(mktime_tz(parsedate_tz(C.native(header)))-time.time())+1
            if seconds < 1: raise ValueError()
        except Exception:
            seconds = 60 * 2**(_rd_failures-1)
    _rd_until=C.monotonic()+max(1,seconds)
    return remaining()

def fetch(base, path, form=None):
    global _rd_failures
    if base != RD: return _request(base,path,form)
    with _rd_lock:
        wait=remaining()
        if wait: raise Problem(tr('RD rate limit • retry in %d s. Request not sent.')%wait)
        result=_request(base,path,form)
        _rd_failures=0
        return result

def _request(base, path, form=None):
    headers = {"User-Agent":"StremioPL/" + VERSION + " (Enigma2)"}
    if base == RD:
        try:
            with C.open_text(KEY, encoding="ascii") as f:
                if os.fstat(f.fileno()).st_mode & 0o077:
                    raise Problem(tr('Run chmod 600 ') + KEY)
                key = f.read(512).strip()
            if not key or not all(33 <= ord(c) <= 126 for c in key):
                raise ValueError()
        except (IOError,OSError,ValueError):
            raise Problem(tr('Check file ') + KEY)
        headers["Authorization"] = "Bearer " + key
    try:
        data=urlencode(form).encode("ascii") if form is not None else None
        req=C.make_request(base+path,data=data,headers=headers)
        opener=http.build_opener(CatalogRedirect(),http.HTTPSHandler(context=C.tls_context()))
        with C.closing(opener.open(req,timeout=15)) as response:
            raw=response.read(8388609)
            if len(raw)>8388608: raise Problem(tr('Server response too large'))
            return json.loads(raw) if raw else {}
    except HTTPError as e:
        if e.code==202 and path.startswith("/torrents/selectFiles/"):
            e.close()
            return {}
        if base==RD:
            step=next((v for k,v in (
                ("/user",tr('Account')),("/torrents/addMagnet",tr('Adding source')),
                ("/torrents/info/",tr('File status')),("/torrents/selectFiles/",tr('File selection')),
                ("/unrestrict/link",tr('Playback link'))) if path.startswith(k)),"Real-Debrid")
            try:
                code=int(json.loads(e.read(8192)).get("error_code"))
            except Exception:
                code=None
            finally:
                e.close()
            if e.code==429 or code==34:
                seconds=pause_rd((e.headers or {}).get("Retry-After"))
                raise Problem(tr('%s • HTTP %d • RD %s • Rate limit. Retry in %d s.')%(step,e.code,code if code is not None else "?",seconds))
            reasons={8:tr('Invalid token'),9:tr('Access denied'),14:tr('Account blocked'),
                22:tr('IP address not allowed'),23:tr('Transfer quota exhausted'),24:tr('File unavailable'),
                25:tr('Service unavailable'),28:tr('File not allowed'),34:tr('Too many requests'),
                35:tr('RD blocked the file for copyright reasons'),36:tr('Usage limit reached')}
            reason=reasons.get(code,tr('Legal restriction') if e.code==451 else tr('Service error'))
            raise Problem("%s • HTTP %d • RD %s • %s"%(step,e.code,code if code is not None else "?",reason))
        e.close()
        raise Problem("%s • HTTP %d"%(urlsplit(base).hostname,e.code))
    except (IOError,OSError,ValueError):
        raise Problem(tr('Check network, certificates and response from ') + urlsplit(base).hostname)

def titles(kind, query=""):
    extra = "/search="+quote(query,safe="") if query else ""
    items = fetch(CM,"/catalog/%s/top%s.json"%(kind,extra)).get("metas",[])
    return [(C.text(m.get("name") or m["id"])+"  "+C.text(m.get("releaseInfo") or m.get("year") or ""),
             m["id"],m) for m in items if C.fullmatch(r"tt[0-9]+",m.get("id",""))]

def catalog(kind, query=""):
    return [(name,mid) for name,mid,_ in titles(kind,query)]

class PosterRedirect(CatalogRedirect):
    hosts = {"images.metahub.space", "live.metahub.space"}

def poster(mid):
    if not C.fullmatch(r"tt[0-9]+",mid): raise ValueError()
    opener=http.build_opener(PosterRedirect(),http.HTTPSHandler(context=C.tls_context()))
    url="https://images.metahub.space/poster/small/"+mid+"/img?format=jpeg"
    req=C.make_request(url,headers={"Accept":"image/jpeg"})
    with C.closing(opener.open(req,timeout=10)) as r:
        data=r.read(1048577)
    if len(data)>1048576 or not data.startswith((C.fromhex("ffd8ff"),C.fromhex("89504e470d0a1a0a"))):
        raise Problem(tr('No poster'))
    return data

def episodes(mid):
    videos = fetch(CM,"/meta/series/"+mid+".json").get("meta",{}).get("videos",[])
    rows=[]
    for v in videos:
        try: s,e=int(v["season"]),int(v["episode"])
        except (KeyError,TypeError,ValueError): continue
        rows.append((s,e,v.get("title") or v.get("name") or ""))
    return [("S%02dE%02d  %s"%(s,e,n),"%s:%d:%d"%(mid,s,e)) for s,e,n in sorted(rows)]

def streams(kind, mid):
    items=fetch(TO,"/stream/%s/%s.json"%(kind,mid)).get("streams",[])
    out=[]
    for item in items:
        h=item.get("infoHash","")
        if not isinstance(h,C.string_types) or not C.fullmatch("[a-fA-F0-9]{40}",h): continue
        label=" ".join(((item.get("name") or "")+" "+(item.get("title") or h)).split())
        out.append((label,(h,item.get("fileIdx"))))
    return sorted(out,key=lambda a: not re.search(r"🇵🇱|\b(PL|POL|Polish|lektor|dubbing)\b",a[0],re.I))

def notify(stop,text):
    if not stop.is_set() and hasattr(stop,"progress"): stop.progress(text)

def status_text(info):
    state=info.get("status")
    labels={"magnet_conversion":tr('Fetching metadata'),"waiting_files_selection":tr('Waiting for file selection'),
            "queued":tr('Queued'),"downloading":tr('Downloading'),"downloaded":tr('Downloaded'),
            "compressing":tr('Compressing'),"uploading":tr('Uploading')}
    label=labels.get(state,tr('Checking status'))
    percent=max(0,min(100,float(info.get("progress") or 0)))
    speed=float(info.get("speed") or 0)/1048576
    if state=="downloading":
        label+=tr('  %.1f%%  •  %.2f MiB/s  •  seeds: %s')%(percent,speed,info.get("seeders","?"))
    return "RD • "+label

def wait_info(tid, ready, stop, attempts=61):
    for i in range(attempts):
        if stop.is_set(): raise Problem(tr('Cancelled'))
        info=fetch(RD,"/torrents/info/"+tid)
        state=info.get("status")
        if stop.is_set(): raise Problem(tr('Cancelled'))
        notify(stop,status_text(info))
        if state in ("error","virus","dead","magnet_error"):
            raise Problem("Real-Debrid • "+state)
        if ready(info): return info
        if i+1<attempts and stop.wait(2 if i<6 else 5): raise Problem(tr('Cancelled'))
    raise Problem(status_text(info)+tr(' • Timed out. Press OK on the file to check again.'))

def files(source,stop):
    h,index=source
    if stop.is_set(): raise Problem(tr('Cancelled'))
    notify(stop,tr('RD • Adding source to account…'))
    tid=fetch(RD,"/torrents/addMagnet",{"magnet":"magnet:?xt=urn:btih:"+h}).get("id","")
    if not C.fullmatch("[a-zA-Z0-9_-]+",tid): raise Problem(tr('Missing RD identifier'))
    info=wait_info(tid,lambda x: x.get("files") and x.get("status")!="magnet_conversion",stop)
    rows=[]
    for i,f in enumerate(info["files"]):
        name=f.get("path","").split("/")[-1]
        if re.search(r"\.(mkv|mp4|avi|m4v|mov|ts|webm|m2ts)$",name,re.I):
            rows.append((("★ " if i==index else "")+name,(tid,C.text(int(f["id"])))))
    if not rows: raise Problem(tr('RD returned no video. RAR archives are unsupported.'))
    return sorted(rows,key=lambda a:not a[0].startswith("★"))

def resolve(pair,stop):
    tid,fid=pair
    if stop.is_set(): raise Problem(tr('Cancelled'))
    notify(stop,tr('RD • Requesting file download…'))
    fetch(RD,"/torrents/selectFiles/"+tid,{"files":fid})
    def ready(info):
        if info.get("status")!="downloaded" or not info.get("links"): return False
        selected=[C.text(f["id"]) for f in info["files"] if f.get("selected")==1]
        if selected!=[fid] or len(info["links"])!=1:
            raise Problem(tr('RD returned different files. Choose another source.'))
        return True
    info=wait_info(tid,ready,stop,attempts=181)
    if stop.is_set(): raise Problem(tr('Cancelled'))
    notify(stop,tr('RD • Downloaded. Getting playback URL…'))
    result=fetch(RD,"/unrestrict/link",{"link":info["links"][0]})
    if C.text(result.get("filename","")).lower().endswith((".rar",".7z",".zip")):
        raise Problem(tr('RD returned an archive. Playback stopped.'))
    url=result.get("download","")
    u=urlsplit(url)
    if u.scheme!="https" or not u.hostname or u.username or any(c.isspace() for c in url):
        raise Problem(tr('Invalid RD HTTPS address'))
    return url

def probe(url):
    if urlsplit(url).scheme!="https":
        return tr('HTTPS required')
    req=C.make_request(url,headers={"Range":"bytes=0-31","Accept-Encoding":"identity"})
    try:
        op=http.build_opener(CatalogRedirect(),http.HTTPSHandler(context=C.tls_context()))
        with C.closing(op.open(req,timeout=12)) as r:
            part=r.read(32)
            if part.startswith(C.fromhex("1a45dfa3")): fmt="EBML (MKV/WebM)"
            elif part[4:8]==b"ftyp": fmt="MP4/MOV"
            elif part.lstrip().startswith(b"<"): fmt="HTML/XML"
            elif not part: fmt=tr('empty')
            else: fmt=tr('other format')
            return "HTTP %d • %s • %d B"%(r.getcode(),fmt,len(part))
    except HTTPError as e:
        e.close()
        return "HTTP %d"%e.code
    except Exception as e: return tr('Connection: ')+type(e).__name__
