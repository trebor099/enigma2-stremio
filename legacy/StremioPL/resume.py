# -*- coding: utf-8 -*-
"""Local bookmarks keyed only by IMDb ID and optional season/episode."""
from __future__ import unicode_literals, print_function, division
from . import compat as C
from .i18n import tr
from collections import OrderedDict
import json, os, re, time

PATH="/etc/enigma2/stremiopl.resume.json"
PTS=90000

def valid(mid):
    return isinstance(mid,C.string_types) and C.fullmatch(r"tt[0-9]+(?::[0-9]+:[0-9]+)?",mid)

def clock(seconds):
    return "%02d:%02d:%02d"%(seconds//3600,seconds//60%60,seconds%60)

def read():
    try:
        with C.open_text(PATH, encoding="utf-8") as f: data=json.load(f, object_pairs_hook=OrderedDict)
        return OrderedDict((k,v) for k,v in data.items() if valid(k) and isinstance(v,C.integer_types) and not isinstance(v,bool) and 10<=v<604800)
    except (IOError,OSError,ValueError,AttributeError): return OrderedDict()

def save(mid,seconds):
    if not valid(mid): return
    data=read()
    if data.get(mid,0)==seconds: return
    data.pop(mid,None)
    if seconds>=10: data[mid]=seconds
    tmp=PATH+"."+C.hexbytes(os.urandom(6))
    try:
        with os.fdopen(os.open(tmp,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600),"wb") as f:
            C.write_private(f,json.dumps(OrderedDict(list(data.items())[-300:])))
        C.replace(tmp,PATH)
    finally:
        try: os.unlink(tmp)
        except OSError as exc:
            if exc.errno != 2: raise

class Bookmark(object):
    def __init__(self,mid,target=0):
        self.mid=mid
        self.title=''
        self.pending=target
        self.position=0
        self.duration=0
        self.started=self.written=C.monotonic()
        self.attempts=0
        self.retry=0
        self.failed=False
        self.last_error=False

    def observe(self,session,closing=False):
        if not valid(self.mid) or self.failed: return
        now=C.monotonic()
        if self.pending and now-self.started>=30:
            self.failed=True
            return tr('Could not seek. Previous position retained.')
        try:
            srv=session.nav.getCurrentService()
            seek=srv and srv.seek()
            if not seek: return
            err,pos=seek.getPlayPosition()
            if err or not isinstance(pos,C.integer_types) or not 0<=pos<604800*PTS: return
            seconds=pos//PTS
            try:
                error,length=seek.getLength()
                if not error and 0<length<604800*PTS: self.duration=length//PTS
            except Exception: pass
            if self.pending:
                if closing: return
                if self.attempts and abs(seconds-self.pending)<=6:
                    self.pending=0
                else:
                    if now>=self.retry and self.attempts<3 and (seconds>0 or self.duration):
                        self.retry=now+7
                        self.attempts+=1
                        seek.seekTo(self.pending*PTS)
                    return
            if seconds or not self.position: self.position=seconds
            if not closing and self.position>=10 and now-self.written>=60:
                self.written=now
                self.commit()
        except Exception: return

    def commit(self,reason=""):
        if not valid(self.mid) or self.pending or self.failed: return
        finished=bool(self.duration and self.position>=max(1, self.duration*0.9))
        
        if not finished and self.position<10: return
        try:
            from . import watchhistory
            watchhistory.record(self.mid,self.title,finished,self.position,self.duration)
            save(self.mid,0 if finished else self.position)
            self.last_error=False
        except (IOError,OSError): self.last_error=True
