# -*- coding: utf-8 -*-
from __future__ import unicode_literals, print_function, division
from . import compat as C
from .i18n import tr
from enigma import eTimer, getDesktop
from .compat import monotonic
if C.LEGACY:
    from .gui_compat import Label
else:
    from Components.Label import Label
from Components.ActionMap import ActionMap
from Screens.Screen import Screen
from Screens.InfoBar import MoviePlayer
if C.LEGACY:
    from .gui_compat import MessageBox
else:
    from Screens.MessageBox import MessageBox
if C.LEGACY:
    from .gui_compat import ChoiceBox
else:
    from Screens.ChoiceBox import ChoiceBox
from twisted.internet.threads import deferToThread
from . import subs, resume, preferences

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
    def __init__(self,session,ref,mid,mode=4097,resume_at=0,title=""):
        self.bookmark=resume.Bookmark(mid,resume_at)
        self.bookmark.title=title
        self.started_at=monotonic()
        self.mode_pl=mode
        self.loading_stream = True
        self.stream_ref = ref
        self.last_stats=tr('no data')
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
        self.skinName=C.native("MoviePlayer")
        self.clock=eTimer()
        self.clock.callback.append(self.update_caption)
        # Receive EXIT even before the player's seek controls become active.
        self["StremioText"]=ActionMap([str("ColorActions"),str("InfobarSubtitleSelectionActions"),
                                       str("OkCancelActions"),str("MoviePlayerActions")],
            {"subtitleSelection":self.menu_subs, "red":self.diagnostics,
             "yellow":self.audioSelection, "cancel":self.leavePlayerOnExit,
             "leavePlayerOnExit":self.leavePlayerOnExit, "leavePlayer":self.leavePlayer},-100)
        self.onClose.append(self.cleanup_subs)

        self.stats_timer=eTimer()
        self.stats_timer.callback.append(self.sample)
        self.stats_timer.start(1000,False)
        self.onClose.append(self.stats_timer.stop)
        self.preference_timer=eTimer()
        self.preference_timer.callback.append(self.prefer_tracks)
        self.preference_attempts=6
        self.audio_pending=True
        self.subtitle_pending=True
        # Some live streams never report a position. Still apply preferences once.
        if not mid.startswith("local:"): self.preference_timer.start(6000,True)
        self.onClose.append(self.preference_timer.stop)


    def prefer_tracks(self):
        """Apply each preference once when tracks appear; never retry after manual selection."""
        if self.dead or self.ending: return
        self.preference_attempts -= 1
        if self.audio_pending:
            code = preferences.effective("audio")
            if not code: self.audio_pending = False
            else:
                try:
                    service = self.session.nav.getCurrentService()
                    tracks = service and service.audioTracks()
                    count = tracks.getNumberOfTracks() if tracks else 0
                    if count:
                        self.audio_pending = False
                        current = tracks.getCurrentTrack()
                        if not (0 <= current < count and preferences.matches(tracks.getTrackInfo(current).getLanguage(), code)):
                            for i in range(count):
                                if preferences.matches(tracks.getTrackInfo(i).getLanguage(), code):
                                    tracks.selectTrack(i)
                                    break
                except Exception: pass
        if self.subtitle_pending:
            code = preferences.effective("subtitles")
            if not code or self.manual: self.subtitle_pending = False
            else:
                try:
                    st = self.getCurrentServiceSubtitle()
                    rows = (st and st.getSubtitleList()) or []
                    if rows:
                        self.subtitle_pending = False
                        for row in rows:
                            if len(row) >= 5 and preferences.matches(row[4], code):
                                self.enableSubtitle(row)
                                break
                except Exception: pass
        if self.preference_attempts > 0 and (self.audio_pending or self.subtitle_pending):
            self.preference_timer.start(1000, True)

    def audioSelection(self, *args, **kwargs):
        self.audio_pending = False
        return MoviePlayer.audioSelection(self, *args, **kwargs)

    def sample(self):
        if self.ending or self.dead: return
        if self.loading_stream:
            # ServiceApp track enumeration may wait for gstplayer during startup.
            try:
                service = self.session.nav.getCurrentService()
                seek = service and service.seek()
                pos = seek and seek.getPlayPosition()
            except Exception:
                return
            if not pos or pos[0] or not isinstance(pos[1], C.integer_types) or pos[1] <= 0:
                return
            self.loading_stream = False
            if not self.mid.startswith("local:") and self.preference_attempts == 6:
                self.preference_timer.start(500, True)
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
            stamp=C.text(pos[1]//90000)+" s" if pos and not pos[0] else "?"
            self.last_stats=tr('%sx%s • audio %s • time %s')%(w,h,tracks.getNumberOfTracks() if tracks else 0,stamp)
        except Exception: pass

    def diagnostics(self):
        self.sample()
        self.msg(tr('Mode %s • %s')%(self.mode_pl,self.last_stats))

    def finish_stream(self,reason):
        if self.dead or self.ending: return
        self.ending=True
        if self.loading_stream and reason in ("EXIT", "STOP"):
            # Never query an unready service on exit or overwrite a saved bookmark.
            self.stats_timer.stop()
            self.preference_timer.stop()
            self.clock.stop()
            nav = self.session.nav
            try:
                current = nav.getCurrentlyPlayingServiceReference()
                if current is not None and current.toString() == self.stream_ref.toString():
                    nav.stopService()
            except Exception:
                # The base player's onClose restores the previous service.
                pass
            self.close(tr('Loading cancelled.'))
            return
        self.bookmark.observe(self.session,closing=True)
        self.bookmark.commit(reason)
        if self.bookmark.last_error: reason=tr('Could not save playback position')
        self.close(tr('%s • %s after %d s • %s')%(self.mode_pl,reason,monotonic()-self.started_at,self.last_stats))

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
        self.subtitle_pending=False
        choices=[]
        if ":" not in self.mid:
            choices.append((tr('Download subtitles • OpenSubtitles'),"online"))
        choices.extend([(tr('Load SRT / VTT file'),"local"),(tr('Disable subtitles'),"off")])
        if self.cues:
            choices.extend([(tr('Show 0.5 s earlier'),"earlier"),(tr('Show 0.5 s later'),"later"),(tr('Reset subtitle delay'),"zero")])
        try:
            st=self.getCurrentServiceSubtitle()
            for i,t in enumerate((st and st.getSubtitleList()) or []):
                lang=C.text(t[4]) if len(t)>4 else "?"
                choices.append((tr('Embedded  %d  •  %s')%(i+1,lang),t))
        except Exception: pass
        title=tr('Subtitles')+("   /   %+.1f s"%(self.delay/1000) if self.cues else "")
        self.session.openWithCallback(self.choose_sub,ChoiceBox,title=title,list=choices)

    def choose_sub(self,row):
        if not row or self.dead: return
        val=row[1]
        if val=="online": self.async_sub(lambda:subs.online(self.mid),self.choices)
        elif val=="local": self.async_sub(subs.local,self.choices)
        elif val in ("earlier","later","zero"):
            self.delay=0 if val=="zero" else self.delay+(500 if val=="later" else -500)
            self.msg(tr('Subtitle delay  %+.1f s')%(self.delay/1000))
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
                self.msg(C.text(f.value) if isinstance(f.value,subs.Issue) else tr('Could not read subtitles.'))
        deferToThread(work).addCallback(ok).addErrback(fail)

    def choices(self,rows):
        if not rows:
            self.msg(tr('No subtitles. Put SRT files in /tmp or /media/hdd/napisy.'))
            return
        def chosen(row):
            if row: self.async_sub(lambda:subs.load(row[1]),self.begin)
        self.session.openWithCallback(chosen,ChoiceBox,title=tr('Select subtitle version'),list=rows)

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
