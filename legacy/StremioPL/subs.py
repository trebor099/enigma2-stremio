# -*- coding: utf-8 -*-
"""Film subtitles. No account data, no sharing headers with other APIs."""
from __future__ import unicode_literals, print_function, division
from . import compat as C
from .i18n import tr
from .version import VERSION
from . import preferences
import json, os, re, ssl, gzip, io
from .compat import request as http
from .compat import urlsplit
from .compat import HTTPError

class Issue(Exception):
    pass

def allowed(url):
    u=urlsplit(url)
    return u.scheme=="https" and C.fullmatch(r"(?:opensubtitles-v3|subs[0-9]*)\.strem\.io",u.netloc)

class SafeRedirect(http.HTTPRedirectHandler):
    http_error_308 = http.HTTPRedirectHandler.http_error_302
    max_redirections=3
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        if allowed(newurl):
            if C.LEGACY and code == 308 and req.get_method() == "GET":
                return C.make_request(newurl, headers=dict(req.header_items()))
            return http.HTTPRedirectHandler.redirect_request(self, req,fp,code,msg,headers,newurl)
        return None

LIMIT=2097152
def read_limit(f):
    b=f.read(LIMIT+1)
    if len(b)>LIMIT: raise Issue(tr('File exceeds 2 MB.'))
    return b

def get(url):
    if not allowed(url): raise Issue(tr('Unsupported subtitle URL.'))
    req=C.make_request(url,headers={"User-Agent":"StremioPL/" + VERSION + " (Enigma2)"})
    op=http.build_opener(SafeRedirect(),http.HTTPSHandler(context=C.tls_context()))
    try:
        with C.closing(op.open(req,timeout=12)) as r: b=read_limit(r)
        if b[:2]==b"\x1f\x8b":
            with gzip.GzipFile(fileobj=io.BytesIO(b)) as z: b=read_limit(z)
        return b
    except HTTPError as e:
        e.close()
        raise Issue(tr('Subtitles • HTTP %d. Try another version or an SRT file.')%e.code)
    except (IOError,OSError,EOFError): raise Issue(tr('Could not download subtitles.'))

def online(mid):
    if not C.fullmatch(r"tt[0-9]+",mid): raise Issue(tr('Online search is available for movies.'))
    data=json.loads(get("https://opensubtitles-v3.strem.io/subtitles/movie/"+mid+".json"))
    rows=[]
    preferred=preferences.effective("subtitles")
    for s in data.get("subtitles",[]):
        if not isinstance(s,dict): continue
        code=preferences.normalize(s.get("lang"))
        if (preferred and code != preferred) or not allowed(s.get("url") or ""): continue
        name=s.get("movieReleaseName") or s.get("subtitleFileName") or preferences.label(code or "?")
        if not preferred: name=preferences.label(code or "?")+" • "+name
        fps=s.get("fpsMilli")
        prefix=("%.3f fps  "%(fps/1000)) if isinstance(fps,(int,float)) and fps else ""
        rows.append((prefix+" ".join(name.split())[:85],s["url"]))
    return rows

def local():
    rows=[]
    for folder in ("/tmp","/media/hdd/napisy","/media/usb/napisy"):
        try: names=sorted(os.listdir(C.native(folder)))
        except (IOError,OSError): continue
        for n in names:
            p=os.path.join(C.native(folder),n)
            if C.text(n).lower().endswith((".srt",".vtt")) and not os.path.islink(p) and os.path.isfile(p):
                rows.append((C.text(n),p))
    return rows

def load(src):
    if C.text(src).startswith("https://"): b=get(src)
    else:
        if src not in dict((p,True) for n,p in local()): raise Issue(tr('File missing.'))
        with open(src,"rb") as f: b=read_limit(f)
    return parse(b)

def parse(b):
    if b.startswith((b"\xff\xfe",b"\xfe\xff")): text=b.decode("utf-16")
    else:
        try: text=b.decode("utf-8-sig")
        except UnicodeDecodeError: text=b.decode("cp1250","replace")
    text=text.replace("\r\n","\n").replace("\r","\n")
    stamp=r"(?:(\d{1,3}):)?(\d{1,2}):(\d\d)[,.](\d{1,3})"
    def ms(t):
        h,m,s,f=t
        return (int(h or 0)*3600+int(m)*60+int(s))*1000+int(f.ljust(3,"0"))
    cues=[]
    for block in re.split(r"\n[ \t]*\n+",text):
        match=re.search(r"(?m)^[ \t]*"+stamp+r"[ \t]*-->[ \t]*"+stamp+r"[^\n]*\n",block)
        if not match: continue
        start,end=ms(match.groups()[:4]),ms(match.groups()[4:])
        lines=re.sub(r"<[^>]{1,120}>|\{\\[^}]{1,120}\}","",block[match.end():]).strip()
        if lines and end>start: cues.append((start,end,lines[:400]))
    if not cues: raise Issue(tr('Unrecognized SRT/VTT. Try another subtitle file.'))
    return sorted(cues)
