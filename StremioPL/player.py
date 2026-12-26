from .i18n import tr
from enigma import eTimer, getDesktop
from time import monotonic
from Components.Label import Label
from Components.ActionMap import ActionMap
from Screens.Screen import Screen
from Screens.InfoBar import MoviePlayer
from Screens.MessageBox import MessageBox
from Screens.ChoiceBox import ChoiceBox
from twisted.internet.threads import deferToThread
from . import subs, resume

class Caption(Screen):
    def __init__(self,session):
        size=getDesktop(0).size()
        w,h=size.width(),size.height()
        fh=max(20,h//23)
        self.skin=('<screen name="StremioPLCaption" position="center,%d" size="%d,%d" flags="wfNoBorder" backgroundColor="#ff000000" zPosition="6">'
                   '<widget name="line" position="0,0" size="%d,%d" font="Regular;%d" halign="center" valign="bottom" transparent="1" foregroundColor="#ffffff" borderWidth="3" borderColor="#000000"/></screen>')%(h-fh*5,w*9//10,fh*4,w*9//10,fh*4,fh)
        Screen.__init__(self,session)
        self["line"]=Label("")

class FilmPlayer(MoviePlayer):
    ENABLE_RESUME_SUPPORT=False
    def __init__(self,session,ref,mid,mode=4097,resume_at=0):
        self.bookmark=resume.Bookmark(mid,resume_at)
        self.started_at=monotonic()
        self.mode_pl=mode
        self.last_stats=tr("brak danych")
        self.ending=False
        self.manual=False
        self.dead=False
        self.ticket=0
        self.layer=None
        self.cues=[]
        self.delay=0
        self.last=""
        self.mid=mid
        MoviePlayer.__init__(self,session,ref)
        self.skinName="MoviePlayer"
        self.clock=eTimer()
        self.clock.callback.append(self.update_caption)
        # OpenPLi handles yellow on key release in InfobarAudioSelectionActions.
        self["StremioText"]=ActionMap(["ColorActions","InfobarSubtitleSelectionActions"],
            {"subtitleSelection":self.menu_subs,"red":self.diagnostics},-20)
        self.onClose.append(self.cleanup_subs)

        self.stats_timer=eTimer()
        self.stats_timer.callback.append(self.sample)
        self.stats_timer.start(1000,False)
        self.onClose.append(self.stats_timer.stop)


    def sample(self):
        if self.ending or self.dead: return
        warning=self.bookmark.observe(self.session)
        if warning and self.execing: self.msg(warning)
        try:
            from enigma import iServiceInformation as I
            service=self.session.nav.getCurrentService()
            if not service: return
            info=service.info()
            w,h=info.getInfo(I.sVideoWidth),info.getInfo(I.sVideoHeight)
            tracks=service.audioTracks()
            seek=service.seek()
            pos=seek and seek.getPlayPosition()
            stamp=str(pos[1]//90000)+" s" if pos and not pos[0] else "?"
            self.last_stats=tr("%sx%s • audio %s • czas %s")%(w,h,tracks.getNumberOfTracks() if tracks else 0,stamp)
        except Exception: pass

    def diagnostics(self):
        self.sample()
        self.msg(tr("Tryb %s • %s")%(self.mode_pl,self.last_stats))

    def finish_stream(self,reason):
        if self.dead or self.ending: return
        self.ending=True
        self.bookmark.observe(self.session,closing=True)
        self.bookmark.commit(reason)
        if self.bookmark.last_error: reason=tr("Błąd zapisu pozycji")
        self.close("%s • %s po %d s • %s"%(self.mode_pl,reason,monotonic()-self.started_at,self.last_stats))

    def doEofInternal(self,playing):
        if self.execing and playing: self.finish_stream("EOF")

    def leavePlayerOnExit(self):
        self.finish_stream("EXIT")

    def leavePlayer(self):
        self.finish_stream("STOP")

    def enableSubtitle(self,item):
        if not self.manual: MoviePlayer.enableSubtitle(self,item)

    def clear_layer(self):
        self.clock.stop()
        self.cues=[]
        self.last=""
        self.delay=0
        if self.layer: self.layer.hide()

    def cleanup_subs(self):
        if not self.ending: self.bookmark.commit("CLOSE")
        self.dead=True
        self.ticket+=1
        self.clear_layer()
        if self.layer is not None:
            self.session.deleteDialog(self.layer)
            self.layer=None

    def msg(self,text):
        self.session.open(MessageBox,text,MessageBox.TYPE_INFO,timeout=5)

    def menu_subs(self):
        self.ticket+=1
        choices=[]
        if ":" not in self.mid:
            choices.append((tr("Pobierz polskie napisy • OpenSubtitles"),"online"))
        choices.extend([(tr("Wczytaj plik SRT / VTT"),"local"),(tr("Wyłącz napisy"),"off")])
        if self.cues:
            choices.extend([(tr("Pokaż wcześniej o 0,5 s"),"earlier"),(tr("Pokaż później o 0,5 s"),"later"),(tr("Wyzeruj przesunięcie"),"zero")])
        try:
            st=self.getCurrentServiceSubtitle()
            for i,t in enumerate((st and st.getSubtitleList()) or []):
                lang=str(t[4]) if len(t)>4 else "?"
                choices.append((tr("Wbudowane  %d  •  %s")%(i+1,lang),t))
        except Exception: pass
        title=tr("Napisy")+("   /   %+.1f s"%(self.delay/1000) if self.cues else "")
        self.session.openWithCallback(self.choose_sub,ChoiceBox,title=title,list=choices)

    def choose_sub(self,row):
        if not row or self.dead: return
        val=row[1]
        if val=="online": self.async_sub(lambda:subs.online(self.mid),self.choices)
        elif val=="local": self.async_sub(subs.local,self.choices)
        elif val in ("earlier","later","zero"):
            self.delay=0 if val=="zero" else self.delay+(500 if val=="later" else -500)
            self.msg(tr("Przesunięcie napisów  %+.1f s")%(self.delay/1000))
        else:
            self.manual=True
            self.clear_layer()
            MoviePlayer.enableSubtitle(self,None if val=="off" else val)
            if val!="off": self.subtitle_window.show()

    def async_sub(self,work,done):
        self.ticket+=1
        ticket=self.ticket
        def ok(result):
            if self.dead or ticket!=self.ticket: return
            if not self.execing: return
            done(result)
        def fail(f):
            if not self.dead and ticket==self.ticket and self.execing:
                self.msg(str(f.value) if isinstance(f.value,subs.Issue) else tr("Nie udało się odczytać napisów."))
        deferToThread(work).addCallback(ok).addErrback(fail)

    def choices(self,rows):
        if not rows:
            self.msg(tr("Brak napisów. Pliki SRT można umieścić w /tmp lub /media/hdd/napisy."))
            return
        def chosen(row):
            if row: self.async_sub(lambda:subs.load(row[1]),self.begin)
        self.session.openWithCallback(chosen,ChoiceBox,title=tr("Wybierz wersję napisów"),list=rows)

    def begin(self,cues):
        if self.layer is None: self.layer=self.session.instantiateDialog(Caption)
        self.manual=True
        self.clear_layer()
        MoviePlayer.enableSubtitle(self,None)
        self.cues=cues
        self.clock.start(160,False)

    def update_caption(self):
        if self.dead or not self.cues: return
        text=""
        try:
            srv=self.session.nav.getCurrentService()
            seek=srv and srv.seek()
            if seek:
                err,pts=seek.getPlayPosition()
                if not err:
                    now=pts//90-self.delay
                    lo,hi=0,len(self.cues)
                    while lo<hi:
                        k=(lo+hi)//2
                        if self.cues[k][0]<=now: lo=k+1
                        else: hi=k
                    if lo and now<self.cues[lo-1][1]: text=self.cues[lo-1][2]
            if text!=self.last:
                self.last=text
                if text:
                    self.layer["line"].setText(text)
                    self.layer.show()
                else: self.layer.hide()
        except Exception: pass

