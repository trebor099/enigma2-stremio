from .i18n import tr, language, set_language
import os
from time import monotonic
from Components.Pixmap import Pixmap
from enigma import ePicLoad
from threading import Event
from Screens.Screen import Screen
from Screens.VirtualKeyBoard import VirtualKeyBoard
from Screens.InfoBar import MoviePlayer
from Components.ActionMap import ActionMap
from Components.Label import Label
from Components.MenuList import MenuList
from enigma import eServiceReference, eTimer
from twisted.internet.threads import deferToThread
from . import client as api, resume, updater, preferences, addons
from .version import VERSION
from . import torrentio as rdaddon
from . import watchhistory, metadata

class Browser(Screen):
    skin = """<screen name="StremioPL" position="center,center" size="1080,610" title="Stremio PL" backgroundColor="#101827">
        <widget name="heading" position="24,16" size="795,48" font="Regular;30" foregroundColor="#79e4c4" transparent="1"/>
        <widget name="version" position="830,16" size="224,48" font="Regular;20" halign="right" valign="center" foregroundColor="#accbd9" transparent="1"/>
        <widget name="items" position="24,73" size="709,350" font="Regular;23" itemHeight="35" backgroundColor="#101827" foregroundColor="#eff3fa" backgroundColorSelected="#245975" scrollbarMode="showOnDemand"/>
        <widget name="detail" position="24,429" size="710,86" font="Regular;20" transparent="1"/>
        <widget name="poster" position="756,72" size="300,450" alphatest="blend"/>
        <widget name="note" position="756,72" size="300,450" font="Regular;23" halign="center" valign="center" foregroundColor="#79e4c4" transparent="1"/>
        <widget name="redKey" position="24,554" size="249,40" font="Regular;20" halign="center" valign="center" backgroundColor="#ae303c" foregroundColor="#ffffff"/>
        <widget name="find" position="285,554" size="249,40" font="Regular;20" halign="center" valign="center" backgroundColor="#166346" foregroundColor="#ffffff"/>
        <widget name="yellowKey" position="546,554" size="249,40" font="Regular;20" halign="center" valign="center" backgroundColor="#f3c642" foregroundColor="#151d29"/>
        <widget name="blueKey" position="807,554" size="249,40" font="Regular;20" halign="center" valign="center" backgroundColor="#205cae" foregroundColor="#ffffff"/>
        <widget name="help" position="24,519" size="710,30" font="Regular;19" foregroundColor="#accbd9" transparent="1"/>
    </screen>"""
    def __init__(self,session):
        Screen.__init__(self,session)
        self["poster"]=Pixmap()
        self["note"]=Label("")
        self["redKey"]=Label("")
        self["find"]=Label(tr('Green   Search'))
        self["yellowKey"]=Label(tr('Audio during playback'))
        self["blueKey"]=Label("")
        self.closed_ui=False
        self.wanted=self.active_id=self.image_path=None
        self.cache={}
        self.delay=eTimer()
        self.delay.callback.append(self.request_cover)
        self.decoder=ePicLoad()
        self.decoder.PictureData.get().append(self.decoded)
        self.onClose.append(self.end_covers)
        self["heading"]=Label("")
        self["version"]=Label("")
        self["items"]=MenuList([],enableWrapAround=True)
        self["detail"]=Label("")
        self["help"]=Label("")
        self["actions"]=ActionMap(["OkCancelActions","DirectionActions","ColorActions"],{
            "ok":self.pick,"cancel":self.back,"blue":self.toggle,"green":self.search,"red":self.probe,"yellow":self.info,
            "up":self["items"].up,"down":self["items"].down,
            "left":self["items"].pageUp,"right":self["items"].pageDown},-2)
        self.history=[]
        self.job=None
        self.installing=False
        self.mode=preferences.player()
        self.cached=None
        self.report=""
        self.rows=[]
        self.play_label=""
        self.series_label=""
        self["items"].onSelectionChanged.append(self.detail)
        self.onClose.append(self.abort)
        self.onLayoutFinish.append(self.home)

    def home(self):
        self.show_page("Stremio PL",[
            (tr('Movies'),"movie"),(tr('Series'),"series"),(tr('Search movies…'),"?movie"),
            (tr('Search series…'),"?series"),(tr("Continue watching"),"continue"),
            (tr("Watch history"),"watchhistory"),(tr('Settings'),"settings")],self.choose)

    def settings(self):
        switch=tr('Disconnect Torrentio RD') if rdaddon.enabled() else tr('Connect Torrentio RD')
        self.show_page(tr('Settings'),[(switch,"switch"),
            (tr('Test Real-Debrid connection'),"test"),
            (tr('Local MKV and MP4 player test'),"localtest"),
            (tr('Subtitle language: ')+preferences.label(preferences.get('subtitles')),"subtitle_language"),
            (tr('Preferred audio: ')+preferences.label(preferences.get('audio'),'audio'),"audio_language"),
            (tr('Stremio add-ons'),"addons"),
            (tr('Web configuration'),"webconfig"),
            (tr('Check for updates'),"update"),
            (tr('Language: ')+language().upper(),"language")],self.choose)

    def search(self):
        if self.job or not self.rows: return
        if self.action==self.choose:
            kind="series" if self.selected_row() and self.selected_row()[0] in (tr('Search series…'),tr('Series')) else "movie"
        elif self.action==self.open_title:
            kind=self.rows[0][1][0]
        else:
            kind="series" if any(r[1]==("series",None) for _,rows,_,_ in self.history for r in rows[:1]) else "movie"
        self.choose("?"+kind)

    def open_title(self,pair):
        kind,mid=pair
        row=self.selected_row()
        if row and row[1]==pair:
            self.play_label=row[0]
            if kind=="series": self.series_label=row[0]
        if not mid: self.choose("?"+kind)
        elif kind=="series": self.series(mid)
        else: self.sources(mid)

    def cover(self,mid,note):
        if self.wanted==mid and mid: return
        self.delay.stop()
        self.wanted=mid
        self["poster"].hide()
        self["note"].setText(tr('Loading poster…') if mid else note)
        if mid: self.delay.start(280,True)

    def request_cover(self):
        mid=self.wanted
        if self.closed_ui or not mid or self.active_id: return
        self.active_id=mid
        if mid in self.cache: self.got_cover(self.cache[mid])
        else: deferToThread(api.poster,mid).addCallback(self.got_cover).addErrback(self.finished)

    def got_cover(self,data):
        if self.closed_ui or self.active_id!=self.wanted:
            self.finished()
            return
        try:
            if len(self.cache)>=8: self.cache.pop(next(iter(self.cache)))
            self.cache[self.active_id]=data
            path="/tmp/stremiopl-"+os.urandom(12).hex()+(".jpg" if data[0]==255 else ".png")
            with open(path,"xb") as f:
                self.image_path=path
                f.write(data)
            self.decoder.setPara([300,450,1,1,0,1,"#00101827"])
            if self.decoder.startDecode(path): self.finished()
        except Exception: self.finished()

    def decoded(self,*args):
        try: ptr=self.decoder.getData()
        except Exception: ptr=None
        self.finished(ptr=ptr)

    def finished(self,failure=None,ptr=None):
        if self.image_path:
            try: os.unlink(self.image_path)
            except OSError: pass
            self.image_path=None
        mid,self.active_id=self.active_id,None
        if self.closed_ui: return
        if mid!=self.wanted:
            if self.wanted: self.delay.start(50,True)
            return
        if ptr is not None:
            try:
                self["poster"].instance.setPixmap(ptr)
                self["poster"].show()
                self["note"].setText("")
                return
            except Exception: pass
        self["note"].setText(tr('No poster'))

    def end_covers(self):
        self.closed_ui=True
        self.delay.stop()
        self.cache.clear()
        self.finished()

    def refresh_version(self):
        installed = updater.pending_restart or VERSION
        self["version"].setText("v"+installed + ("\n"+tr("Restart required") if updater.pending_restart else ""))

    def show_page(self,title,rows,action,pos=0):
        self.title_text,self.rows,self.action=title,rows,action
        self["heading"].setText(title[:62])
        self.refresh_version()
        self.refresh_marks(pos)
        self.detail()
        self.footer()

    def footer(self):
        self["yellowKey"].setText(tr("Information") if self.action in (self.open_title,self.sources,self.open_history) else "")
        test=self.action==self.localtest
        link=self.action in (self.play,self.addon_play,self.external_play)
        self["redKey"].setText(tr("Next unwatched") if self.action==self.sources else
            tr('Test link after playback') if link else tr('Playback diagnostics'))
        self["blueKey"].setText(tr('Mode from list') if test else tr('Player  ')+str(self.mode))
        self["help"].setText(tr('OK  play 12 s     EXIT  back     Mode depends on sample') if test else
                             tr('OK  select      EXIT  back      SUBTITLE  subtitles'))

    def toggle(self):
        if not self.job:
            self.mode={4097:5001,5001:5002,5002:4097}[self.mode]
            try: preferences.set_player(self.mode)
            except OSError: pass
            self.footer()

    def detail(self):
        i=self["items"].getSelectedIndex()
        if self.rows and 0<=i<len(self.rows) and not self.job:
            row=self.rows[i]
            meta=row[2] if len(row)>2 else {}
            mid=meta.get("id")
            note="Stremio PL"
            text=row[0]
            if self.action==self.addon_play:
                note=tr('RD download\nOK starts download') if "[rd download]" in text.lower() else tr('RD+\nOK to play')
            elif mid:
                parts=[str(x) for x in (meta.get("runtime"),"IMDb "+str(meta["imdbRating"]) if meta.get("imdbRating") else None) if x]
                text+="   "+"  •  ".join(parts)
                if language()=="en" and meta.get("description"): text+="\n"+str(meta["description"])[:130]
            elif row[0].startswith(tr('Search')):
                note=tr('OK   Open keyboard')
                text=tr('Enter a title using the on-screen keyboard.')
            self.cover(mid,note)
            identity=self.row_id(row)
            if identity:
                saved=watchhistory.read()
                state=saved.get(identity,{})
                if self.action==self.sources:
                    season=identity.rsplit(":",1)[0]+":"
                    episodes=[r[1] for r in self.rows if r[1].startswith(season)]
                    count=sum(1 for ep in episodes if saved.get(ep,{}).get("watched"))
                    text+=" • %d/%d"%(count,len(episodes))
                if state.get("watched"): text=tr("Watched")+" • "+text
                elif identity in resume.read():
                    point=resume.read()[identity]
                    duration=state.get("duration") or 0
                    progress=("%d%% • "%min(99,point*100//duration)) if duration>0 else ""
                    text=progress+resume.clock(point)+" • "+text
            self["detail"].setText(text[:185])

    def selected_row(self):
        index=self["items"].getSelectedIndex()
        return self.rows[index] if self.rows and 0<=index<len(self.rows) else None

    def row_id(self,row):
        if self.action==self.open_title:
            return row[1][1] if row[1][0]=="movie" else None
        if self.action in (self.sources,self.open_history):
            return row[1]
        return None

    def refresh_marks(self,pos=None):
        if pos is None: pos=self["items"].getSelectedIndex()
        saved, bookmarks=watchhistory.read(), resume.read()
        if self.action==self.sources and self.rows:
            count=sum(1 for row in self.rows if saved.get(row[1],{}).get("watched"))
            self.title_text=tr("Episodes")+" (%d/%d)"%(count,len(self.rows))
            self["heading"].setText(self.title_text)
        self["items"].setList([watchhistory.marker(self.row_id(row),saved,bookmarks)+row[0]
                               if self.row_id(row) else row[0] for row in self.rows])
        if self.rows: self["items"].moveToIndex(max(0,min(pos,len(self.rows)-1)))

    def show_history(self,continuing):
        rows=[]
        for mid,title,item in watchhistory.entries(continuing):
            rows.append((title,mid,{"id":mid.split(":")[0]}))
        if not rows:
            self["detail"].setText(tr("No items yet."))
            return
        self.history.append((self.title_text,self.rows,self.action,self["items"].getSelectedIndex()))
        self.show_page(tr("Continue watching" if continuing else "Watch history"),rows,self.open_history)

    def open_history(self,mid):
        row=self.selected_row()
        self.play_label=row[0] if row else mid
        self.sources(mid)

    def info(self):
        if self.job or self.closed_ui: return
        row=self.selected_row()
        if not row: return
        if self.action==self.open_title:
            kind,mid=row[1]
        elif self.action in (self.sources,self.open_history):
            mid=row[1]
            kind="series" if ":" in mid else "movie"
        else: return
        if not mid: return
        can_mark=self.row_id(row) is not None
        lang=language()
        fallback=row[2] if len(row)>2 else {}
        pos=self["items"].getSelectedIndex()
        action=self.action
        def show(result):
            if self.closed_ui or self.action!=action: return
            from .infocard import InfoCard
            def selected(command):
                if self.closed_ui: return
                if command=="play":
                    self["items"].moveToIndex(pos)
                    action(row[1])
                elif command=="mark" and can_mark:
                    try:
                        title=(self.series_label+" • "+row[0]) if action==self.sources else row[0]
                        marked=watchhistory.toggle(mid,title)
                        self.refresh_marks(pos)
                        self["detail"].setText(tr("Marked watched" if marked else "Marked unwatched"))
                    except (IOError,OSError):
                        self["detail"].setText(tr("Could not save watch status."))
            self.session.openWithCallback(selected,InfoCard,mid,result,can_mark)
        self.run(lambda stop:metadata.lookup(kind,mid,lang,fallback),show)

    def pick(self):
        if self.job or not self.rows: return
        i=self["items"].getSelectedIndex()
        if 0<=i<len(self.rows): self.action(self.rows[i][1])

    def abort(self):
        if self.installing: return
        if self.job: self.job.set()
        self.job=None

    def back(self):
        if self.installing: return
        if self.job:
            self.abort()
            self.footer()
            self.detail()
        elif len(self.history)==1 and self.action==self.choose:
            self.history.clear()
            self.home()
            self["items"].moveToIndex(len(self.rows)-1)
        elif self.history: self.show_page(*self.history.pop())
        else: self.close()

    def run(self,fn,done):
        from twisted.internet import reactor
        job=self.job=Event()
        def update(text):
            if self.job is job and not job.is_set():
                self["detail"].setText(text)
        job.progress=lambda text:reactor.callFromThread(update,text)
        self["detail"].setText(tr('Connecting…'))
        self["help"].setText(tr('EXIT  cancel'))
        def success(result):
            if self.closed_ui: return
            if self.job is job:
                self.job=None
                self.installing=False
                self.footer()
                done(result)
        def error(f):
            if self.job is job or self.job is None and not job.is_set():
                self.job=None
                self.installing=False
                self.footer()
                self["detail"].setText(str(f.value) if isinstance(f.value,api.Problem) else tr('Error • ')+type(f.value).__name__)
        deferToThread(fn,job).addCallback(success).addErrback(error)

    def load(self,title,fn,action):
        def done(rows):
            if not rows:
                self["detail"].setText(tr('No results. Try another title or source.'))
                return
            self.history.append((self.title_text,self.rows,self.action,self["items"].getSelectedIndex()))
            self.show_page(title,rows,action,1 if action==self.open_title else 0)
        self.run(fn,done)

    def localtest(self,item):
        mode,ext=item
        label="%s • %d"%(ext.upper(),mode)
        path=os.path.join(os.path.dirname(os.path.abspath(__file__)),"test."+ext)
        if not os.path.isfile(path):
            self["detail"].setText(tr('Local test file missing.'))
            return
        from .player import FilmPlayer
        ref=eServiceReference(mode,0,path)
        ref.setName("Test "+label)
        def done(report=""):
            self["detail"].setText(label+"  /  "+(report or tr('Finished')))
        self.session.openWithCallback(done,FilmPlayer,ref,"local:test",mode)

    def choose(self,kind):
        if kind in ("continue","watchhistory"):
            self.show_history(kind=="continue")
            return
        if kind=="settings":
            self.history.append((self.title_text,self.rows,self.action,self["items"].getSelectedIndex()))
            self.settings()
            return
        if kind in ("subtitle_language","audio_language"):
            self.choose_media_language("subtitles" if kind=="subtitle_language" else "audio")
            return
        if kind=="addons":
            self.history.append((self.title_text,self.rows,self.action,self["items"].getSelectedIndex()))
            self.addon_settings()
            return
        if kind=="webconfig":
            self.web_configuration()
            return
        if kind=="update":
            self.check_update()
            return
        if kind=="language":
            try:
                set_language("en" if language() == "pl" else "pl")
                self["find"].setText(tr('Green   Search'))
                self["yellowKey"].setText(tr("Information"))
                self.settings()
                self["items"].moveToIndex(len(self.rows)-1)
            except OSError:
                self["detail"].setText(tr('Could not save setting.'))
            return
        if kind=="switch":
            from Screens.MessageBox import MessageBox
            enable=not rdaddon.enabled()
            prompt=(tr('Enable Torrentio RD? Your Real-Debrid key will be sent over HTTPS to torrentio.strem.fun in the request URL. Enable only if you trust this add-on.') if enable else tr('Disconnect Torrentio RD?'))
            def changed(answer):
                if not answer: return
                try:
                    rdaddon.activate(enable)
                    self.cached=None
                    self.settings()
                    self["detail"].setText(tr('Torrentio RD connected. Setting saved.') if enable else tr('Real-Debrid disconnected. Other enabled add-ons remain available. Token saved for reconnection.'))
                except api.Problem as e: self["detail"].setText(str(e))
                except OSError: self["detail"].setText(tr('Could not save setting.'))
            self.session.openWithCallback(changed,MessageBox,prompt,MessageBox.TYPE_YESNO,default=False)
            return
        if kind=="localtest":
            self.history.append((self.title_text,self.rows,self.action,self["items"].getSelectedIndex()))
            rows=[("%s    /    %d    •    H.264 + AAC"%(ext.upper(),mode),(mode,ext))
                  for mode in (4097,5001,5002) for ext in ("mkv","mp4")]
            self.show_page(tr('Local test   /   colour bars, motion and sound every second'),rows,self.localtest)
            return
        if kind=="test":
            if not rdaddon.enabled():
                self["detail"].setText(tr("Real-Debrid is disconnected. Connect it in Settings first."))
                return
            def tested(account):
                if rdaddon.enabled():
                    self["detail"].setText(tr('Real-Debrid • account ')+str(account.get("type","?")))
                else:
                    self["detail"].setText(tr("Real-Debrid is disconnected. Connect it in Settings first."))
            self.run(lambda stop:rdaddon.test_account(),tested)
        elif kind.startswith("?"):
            self.session.openWithCallback(lambda q:self.browse(kind[1:],q.strip()) if q and q.strip() else None,VirtualKeyBoard,title=tr('Movie title') if kind=="?movie" else tr('Series title'),text="")
        else: self.browse(kind,"")

    def web_configuration(self):
        from Screens.MessageBox import MessageBox
        from Screens.ChoiceBox import ChoiceBox
        def selected(row):
            if not row: return
            try:
                from . import webconfig
                if row[1]=="stop":
                    webconfig.stop()
                    try:
                        from . import openwebif
                        openwebif.disable()
                    except ImportError: pass
                    self["detail"].setText(tr("Web panel stopped."))
                    return
                webconfig.bind_receiver(self.session)
                if row[1]=="openwebif":
                    from . import openwebif
                    if not openwebif.registered:
                        self["detail"].setText(tr("OpenWebif extension not registered. Restart GUI or use SSH tunnel."))
                        return
                    pin=openwebif.start()
                    self.onClose.append(openwebif.stop)
                    self.session.open(MessageBox,tr("Open the trusted HTTPS OpenWebif address followed by /stremiopl. If signed in to OpenWebif, no extra code is needed. Otherwise use this code within 15 minutes: %s.")%pin,MessageBox.TYPE_INFO)
                    return
                port,pin=webconfig.start()
                self.onClose.append(webconfig.stop)
                self.session.open(MessageBox,tr('Web panel enabled for 15 minutes. SSH tunnel port: %d. User: stremio. Access code: %s. Open http://127.0.0.1:%d on your computer after setting up the tunnel.')%(port,pin,port),MessageBox.TYPE_INFO)
            except (ImportError,OSError):
                self["detail"].setText(tr('Could not start web panel. Check python3-netserver and port 8765.'))
        self.session.openWithCallback(selected,ChoiceBox,title=tr("Web configuration"),list=[
            (tr("OpenWebif HTTPS"),"openwebif"),(tr("SSH tunnel fallback"),"ssh"),(tr("Stop web panel"),"stop")])

    def choose_media_language(self, kind):
        from Screens.ChoiceBox import ChoiceBox
        rows=preferences.choices(kind)
        def selected(row):
            if not row: return
            try:
                preferences.set_value(kind,row[1])
                self.settings()
            except OSError:
                self["detail"].setText(tr('Could not save setting.'))
        title=tr('Subtitle language') if kind=="subtitles" else tr('Preferred audio language')
        self.session.openWithCallback(selected,ChoiceBox,title=title,list=rows,
                                      selection=next(i for i,row in enumerate(rows) if row[1]==preferences.get(kind)))

    def addon_settings(self):
        rows=[(tr('Add Stremio manifest…'),None)]
        if not any(r["url"]==addons.TORRENTIO_MANIFEST for r in addons.entries()):
            rows.append((tr('Add Torrentio without account'),"torrentio_preset"))
        for i,row in enumerate(addons.entries()):
            status=tr('Enabled') if row.get("enabled") else tr('Disabled')
            rows.append(("%d. %s • %s"%(i+1,row["name"],status),row))
        self.show_page(tr('Stremio add-ons'),rows,self.manage_addon)

    def manage_addon(self, row):
        from Screens.ChoiceBox import ChoiceBox
        from Screens.MessageBox import MessageBox
        if row is None or row=="torrentio_preset":
            def entered(value):
                if not value: return
                def confirmed(answer):
                    if not answer: return
                    def added(result):
                        try:
                            addons.add(result)
                            self.addon_settings()
                            self["detail"].setText(tr('Add-on saved.'))
                        except (api.Problem,OSError) as exc:
                            self["detail"].setText(str(exc) if isinstance(exc,api.Problem) else tr('Could not save setting.'))
                    self.run(lambda stop:addons.inspect(value),added)
                self.session.openWithCallback(confirmed,MessageBox,
                    tr('Connect only to an add-on you trust. Its URL may contain account credentials. Selected title IDs will be sent to this add-on. Continue?'),
                    MessageBox.TYPE_YESNO,default=False)
            if row=="torrentio_preset":
                entered(addons.TORRENTIO_MANIFEST)
            else:
                self.session.openWithCallback(entered,VirtualKeyBoard,title=tr('Stremio manifest.json URL'),text="")
            return
        def operate(choice):
            if not choice: return
            cmd=choice[1]
            if cmd=="test":
                self.run(lambda stop:addons.inspect(row["url"]),lambda value:self["detail"].setText(tr('Add-on connection OK.')))
            else:
                def apply(answer=True):
                    if not answer: return
                    try:
                        addons.change(row["url"],cmd)
                        self.cached=None
                        self.addon_settings()
                    except (api.Problem,OSError):
                        self["detail"].setText(tr('Could not save setting.'))
                if cmd=="remove":
                    self.session.openWithCallback(apply,MessageBox,tr('Remove this add-on?'),MessageBox.TYPE_YESNO,default=False)
                else: apply()
        self.session.openWithCallback(operate,ChoiceBox,title=row["name"],list=[
            (tr('Test add-on connection'),"test"),
            (tr('Disable add-on') if row.get("enabled") else tr('Enable add-on'),"toggle"),
            (tr('Remove add-on'),"remove")])

    def ask_restart(self, version):
        from Screens.MessageBox import MessageBox

        def confirmed(answer):
            if not answer or self.closed_ui:
                return
            try:
                from Screens.Standby import TryQuitMainloop
            except ImportError:
                self.session.open(MessageBox, tr("Restart Enigma2 from the power menu."),
                                  MessageBox.TYPE_INFO)
                return
            # Enigma2 handles recording and timeshift warnings in this dialog.
            self.session.open(TryQuitMainloop, 3, default_yes=False)

        self.session.openWithCallback(confirmed, MessageBox,
                                      tr("Version %s installed. Restart Enigma2 now?") % version,
                                      MessageBox.TYPE_YESNO, default=False)

    def check_update(self):
        from Screens.MessageBox import MessageBox

        if updater.pending_restart:
            self.ask_restart(updater.pending_restart)
            return

        def found(release):
            if release is None:
                self.session.open(MessageBox, tr("You have the latest available version (%s).") % VERSION,
                                  MessageBox.TYPE_INFO)
                return
            tag, prerelease = release
            label = tr("Test release") if prerelease else tr("Release")
            prompt = (tr("Installed: %s\nAvailable: %s (%s)\nDownload and install now?")
                      % (VERSION, tag[1:], label))

            def confirmed(answer):
                if not answer or self.job or self.closed_ui:
                    return
                self.installing = True

                def installed(result):
                    self.refresh_version()
                    self.ask_restart(tag[1:])

                self.run(lambda stop: updater.install(tag, stop.progress), installed)
                if self.job:
                    self["help"].setText(tr("Update in progress. Do not disconnect power."))
                    self["detail"].setText(tr("Downloading update…"))

            self.session.openWithCallback(confirmed, MessageBox, prompt,
                                          MessageBox.TYPE_YESNO, default=False)

        self.run(lambda stop: updater.check(), found)

    def browse(self,kind,q):
        def get_rows(stop):
            items=api.titles(kind,q)
            if not items: return []
            head=tr('Search movies…') if kind=="movie" else tr('Search series…')
            return [(head,(kind,None))]+[(name,(kind,mid),meta) for name,mid,meta in items]
        self.load((tr('Results   /   ')+q) if q else (tr('Movies') if kind=="movie" else tr('Series')),get_rows,self.open_title)

    def series(self,mid):
        def done(rows):
            if not rows:
                self["detail"].setText(tr("No items yet."))
                return
            self.history.append((self.title_text,self.rows,self.action,self["items"].getSelectedIndex()))
            saved=watchhistory.read()
            first=next((i for i,row in enumerate(rows) if not saved.get(row[1],{}).get("watched")),0)
            count=sum(1 for row in rows if saved.get(row[1],{}).get("watched"))
            self.show_page(tr('Episodes')+" (%d/%d)"%(count,len(rows)),[(r[0],r[1],{"id":mid}) for r in rows],self.sources,first)
        self.run(lambda stop:api.episodes(mid),done)

    def sources(self,mid):
        row=self.selected_row()
        if row and self.action==self.sources and row[1]==mid:
            self.play_label=(self.series_label+" • "+row[0]).strip(" •")
        self.current_mid=mid
        kind="series" if ":" in mid else "movie"
        others=[r for r in addons.entries() if r.get("enabled") and kind in r.get("types",[])]
        if others:
            rows=([("Torrentio RD",(mid,None))] if rdaddon.enabled() else [])
            rows.extend(("%d. %s"%(i+1,row["name"]),(mid,row)) for i,row in enumerate(others))
            self.history.append((self.title_text,self.rows,self.action,self["items"].getSelectedIndex()))
            self.show_page(tr('Select stream provider'),rows,self.provider_sources)
        elif rdaddon.enabled():
            self.provider_sources((mid,None))
        else:
            self["detail"].setText(tr('No active provider for this title. Add a compatible HTTPS add-on in Settings or connect Real-Debrid.'))
            from Screens.ChoiceBox import ChoiceBox
            def selected(row):
                if not row or self.closed_ui: return
                self.history.append((self.title_text,self.rows,self.action,self["items"].getSelectedIndex()))
                if row[1]=="addons": self.addon_settings()
                else: self.settings()
            self.session.openWithCallback(selected,ChoiceBox,title=tr('No active stream provider'),list=[
                (tr('Configure Stremio add-ons'),"addons"),(tr('Open connection settings'),"settings")])

    def provider_sources(self,pair):
        mid,row=pair
        if row is None:
            if not rdaddon.enabled():
                self["detail"].setText(tr("Real-Debrid is disconnected. Connect it in Settings first."))
                return
            self.load(tr('Torrentio RD   /   select a source'),lambda stop:rdaddon.streams(mid),self.addon_play)
        else:
            current=next((r for r in addons.entries() if r.get("url")==row.get("url") and r.get("enabled")),None)
            if current is None:
                self["detail"].setText(tr('Add-on is disabled or removed.'))
                return
            self.load(current["name"],lambda stop:addons.sources(current,mid),self.external_play)

    def external_play(self,pair):
        self.play(pair,"external")

    def addon_play(self,pair):
        if not rdaddon.enabled():
            self["detail"].setText(tr("Real-Debrid is disconnected. Connect it in Settings first."))
            return
        if "[rd download]" in self["items"].getCurrent().lower():
            from Screens.MessageBox import MessageBox
            self.session.openWithCallback(lambda ok:self.play(pair,True) if ok else None,
                MessageBox,tr('Torrentio marked this source as RD download. Start the download in Real-Debrid?'),MessageBox.TYPE_YESNO,default=False)
        else: self.play(pair,True)

    def files(self,source):
        def listed(rows):
            self.history.append((self.title_text,self.rows,self.action,self["items"].getSelectedIndex()))
            self.show_page(tr('Files   /   OK starts RD download'),rows,self.play)
            if len(rows)==1:
                self.play(rows[0][1])
            else:
                self["detail"].setText(tr('RD is waiting for a file. Select one and press OK.'))
        self.run(lambda stop:api.files(source,stop),listed)

    def probe(self):
        if self.action==self.sources and not self.job:
            saved=watchhistory.read()
            index=next((i for i,row in enumerate(self.rows) if not saved.get(row[1],{}).get("watched")),None)
            if index is None:
                self["detail"].setText(tr("No unwatched episodes."))
            else:
                self["items"].moveToIndex(index)
                self.detail()
            return
        if self.job or self.action not in (self.play,self.addon_play,self.external_play): return
        if not self.cached or self.cached[0]!=self.rows[self["items"].getSelectedIndex()][1]:
            self["detail"].setText(tr('First play the selected file with OK.'))
            return
        url=self.cached[1]
        def show(result):
            self["detail"].setText(result+"  /  "+self.report)
            if result.startswith(("HTTP 401","HTTP 403","HTTP 404","HTTP 410")): self.cached=None
        self.run(lambda stop:api.probe(url),show)

    def returned(self,report=""):
        self.report=report or tr('Player closed')
        self.footer()
        self["detail"].setText(self.report+tr('  •  Red: check video URL'))

    def play(self,pair,addon=False):
        if addon: self.current_mid=pair[0]
        mid=self.current_mid
        name=self["items"].getCurrent()
        point=resume.read().get(mid,0)
        if point:
            from Screens.ChoiceBox import ChoiceBox
            def selected(row):
                if row is not None:
                    self.open_video(pair,addon,mid,name,row[1])
            self.session.openWithCallback(selected,ChoiceBox,title=tr('How would you like to play?'),
                list=[(tr('Resume from ')+resume.clock(point),point),(tr('Play from beginning'),0)])
        else:
            self.open_video(pair,addon,mid,name,0)

    def open_video(self,pair,addon,mid,name,point):
        if addon is True and not rdaddon.enabled():
            self["detail"].setText(tr("Real-Debrid is disconnected. Connect it in Settings first."))
            return
        def start(url):
            if not self.cached or self.cached[:2]!=(pair,url):
                self.cached=(pair,url,monotonic())
            ref=eServiceReference(self.mode,0,url)
            ref.setName(name)
            self.detail()
            from .player import FilmPlayer
            self.session.openWithCallback(self.returned,FilmPlayer,ref,mid,self.mode,point,self.play_label or mid)
        if self.cached and self.cached[0]==pair and monotonic()-self.cached[2]<180:
            start(self.cached[1])
        else:
            self.cached=None
            resolver=(lambda pair,stop: pair[1]) if addon=="external" else rdaddon.resolve if addon else api.resolve
            self.run(lambda stop:resolver(pair,stop),start)
            if self.job:
                self["help"].setText(tr('EXIT  cancel'))
                if addon is True: self["detail"].setText(tr('Torrentio RD • checking link…'))
