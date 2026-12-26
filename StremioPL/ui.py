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
from . import client as api, resume
from . import torrentio as rdaddon

class Browser(Screen):
    skin = """<screen name="StremioPL" position="center,center" size="1080,610" title="Stremio PL" backgroundColor="#101827">
        <widget name="heading" position="24,16" size="1030,48" font="Regular;30" foregroundColor="#79e4c4" transparent="1"/>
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
        self["find"]=Label(tr("Zielony   Szukaj"))
        self["yellowKey"]=Label(tr("Audio w filmie"))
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
        self["items"]=MenuList([],enableWrapAround=True)
        self["detail"]=Label("")
        self["help"]=Label("")
        self["actions"]=ActionMap(["OkCancelActions","DirectionActions","ColorActions"],{
            "ok":self.pick,"cancel":self.back,"blue":self.toggle,"green":self.search,"red":self.probe,
            "up":self["items"].up,"down":self["items"].down,
            "left":self["items"].pageUp,"right":self["items"].pageDown},-2)
        self.history=[]
        self.job=None
        self.mode=4097
        self.cached=None
        self.report=""
        self.rows=[]
        self["items"].onSelectionChanged.append(self.detail)
        self.onClose.append(self.abort)
        self.onLayoutFinish.append(self.home)

    def home(self):
        mode=tr("Torrentio RD aktywne") if rdaddon.enabled() else tr("Torrentio RD nieaktywne")
        self.show_page("Stremio PL   /   "+mode,[
            (tr("Filmy"),"movie"),(tr("Seriale"),"series"),(tr("Szukaj filmu…"),"?movie"),
            (tr("Szukaj serialu…"),"?series"),(tr("Ustawienia"),"settings")],self.choose)

    def settings(self):
        switch=tr("Odłącz Torrentio RD") if rdaddon.enabled() else tr("Połącz Torrentio RD")
        self.show_page(tr("Ustawienia"),[(switch,"switch"),
            (tr("Sprawdź połączenie z Real-Debrid"),"test"),
            (tr("Test lokalny MKV i MP4"),"localtest"),
            ("Language / Język: "+language().upper(),"language")],self.choose)

    def search(self):
        if self.job or not self.rows: return
        if self.action==self.choose:
            kind="series" if self["items"].getCurrent() in (tr("Szukaj serialu…"),tr("Seriale")) else "movie"
        elif self.action==self.open_title:
            kind=self.rows[0][1][0]
        else:
            kind="series" if any(r[1]==("series",None) for _,rows,_,_ in self.history for r in rows[:1]) else "movie"
        self.choose("?"+kind)

    def open_title(self,pair):
        kind,mid=pair
        if not mid: self.choose("?"+kind)
        elif kind=="series": self.series(mid)
        else: self.sources(mid)

    def cover(self,mid,note):
        if self.wanted==mid and mid: return
        self.delay.stop()
        self.wanted=mid
        self["poster"].hide()
        self["note"].setText(tr("Pobieranie plakatu…") if mid else note)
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
        self["note"].setText(tr("Brak plakatu"))

    def end_covers(self):
        self.closed_ui=True
        self.delay.stop()
        self.cache.clear()
        self.finished()

    def show_page(self,title,rows,action,pos=0):
        self.title_text,self.rows,self.action=title,rows,action
        self["heading"].setText(title[:62])
        self["items"].setList([r[0] for r in rows])
        self["items"].moveToIndex(pos)
        self.detail()
        self.footer()

    def footer(self):
        test=self.action==self.localtest
        link=self.action in (self.play,self.addon_play)
        self["redKey"].setText(tr("Test linku po próbie") if link else tr("Diagnostyka w filmie"))
        self["blueKey"].setText(tr("Tryb z listy") if test else tr("Odtwarzacz  ")+str(self.mode))
        self["help"].setText(tr("OK  odtwórz 12 s     EXIT  wróć     Tryb zależy od wybranej próbki") if test else
                             tr("OK  wybierz      EXIT  wróć      SUBTITLE  napisy w filmie"))

    def toggle(self):
        if not self.job:
            self.mode={4097:5001,5001:5002,5002:4097}[self.mode]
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
                note=tr("RD download\nOK zleci pobranie") if "[rd download]" in text.lower() else tr("RD+\nOK odtwórz")
            elif mid:
                parts=[str(x) for x in (meta.get("runtime"),"IMDb "+str(meta["imdbRating"]) if meta.get("imdbRating") else None) if x]
                text+="   "+"  •  ".join(parts)
                if meta.get("description"): text+="\n"+str(meta["description"])[:130]
            elif row[0].startswith(tr("Szukaj")):
                note=tr("OK   Otwórz klawiaturę")
                text=tr("Wpisz tytuł i zatwierdź go na klawiaturze ekranowej.")
            self.cover(mid,note)
            self["detail"].setText(text[:185])

    def pick(self):
        if self.job or not self.rows: return
        i=self["items"].getSelectedIndex()
        if 0<=i<len(self.rows): self.action(self.rows[i][1])

    def abort(self):
        if self.job: self.job.set()
        self.job=None

    def back(self):
        if self.job:
            self.abort()
            self.footer()
            self.detail()
        elif self.history: self.show_page(*self.history.pop())
        else: self.close()

    def run(self,fn,done):
        from twisted.internet import reactor
        job=self.job=Event()
        def update(text):
            if self.job is job and not job.is_set():
                self["detail"].setText(text)
        job.progress=lambda text:reactor.callFromThread(update,text)
        self["detail"].setText(tr("Łączenie…"))
        self["help"].setText(tr("EXIT  przerwij oczekiwanie"))
        def success(result):
            if self.job is job:
                self.job=None
                self.footer()
                done(result)
        def error(f):
            if self.job is job or self.job is None and not job.is_set():
                self.job=None
                self.footer()
                self["detail"].setText(str(f.value) if isinstance(f.value,api.Problem) else tr("Błąd • ")+type(f.value).__name__)
        deferToThread(fn,job).addCallback(success).addErrback(error)

    def load(self,title,fn,action):
        def done(rows):
            if not rows:
                self["detail"].setText(tr("Brak wyników. Spróbuj innego tytułu lub źródła."))
                return
            self.history.append((self.title_text,self.rows,self.action,self["items"].getSelectedIndex()))
            self.show_page(title,rows,action,1 if action==self.open_title else 0)
        self.run(fn,done)

    def localtest(self,item):
        mode,ext=item
        label="%s • %d"%(ext.upper(),mode)
        path=os.path.join(os.path.dirname(os.path.abspath(__file__)),"test."+ext)
        if not os.path.isfile(path):
            self["detail"].setText(tr("Brak lokalnego pliku testowego."))
            return
        from .player import FilmPlayer
        ref=eServiceReference(mode,0,path)
        ref.setName("Test "+label)
        def done(report=""):
            self["detail"].setText(label+"  /  "+(report or tr("Zakończono")))
        self.session.openWithCallback(done,FilmPlayer,ref,"local:test",mode)

    def choose(self,kind):
        if kind=="settings":
            self.history.append((self.title_text,self.rows,self.action,self["items"].getSelectedIndex()))
            self.settings()
            return
        if kind=="language":
            try:
                set_language("en" if language() == "pl" else "pl")
                self["find"].setText(tr("Zielony   Szukaj"))
                self["yellowKey"].setText(tr("Audio w filmie"))
                self.history=[]
                self.settings()
            except OSError:
                self["detail"].setText(tr("Nie udało się zapisać ustawienia."))
            return
        if kind=="switch":
            from Screens.MessageBox import MessageBox
            enable=not rdaddon.enabled()
            prompt=(tr("Włączyć Torrentio RD? Klucz Real-Debrid z dekodera będzie przesyłany przez HTTPS do torrentio.strem.fun w adresie zapytania. Włącz tylko, jeśli ufasz temu dodatkowi.") if enable else tr("Wyłączyć Torrentio RD i wrócić do trybu klasycznego?"))
            def changed(answer):
                if not answer: return
                try:
                    rdaddon.activate(enable)
                    self.cached=None
                    self.settings()
                    self["detail"].setText(tr("Torrentio RD połączone. Wybór zapisano.") if enable else tr("Torrentio RD odłączone. Token pozostał na dekoderze."))
                except api.Problem as e: self["detail"].setText(str(e))
                except OSError: self["detail"].setText(tr("Nie udało się zapisać ustawienia."))
            self.session.openWithCallback(changed,MessageBox,prompt,MessageBox.TYPE_YESNO,default=False)
            return
        if kind=="localtest":
            self.history.append((self.title_text,self.rows,self.action,self["items"].getSelectedIndex()))
            rows=[("%s    /    %d    •    H.264 + AAC"%(ext.upper(),mode),(mode,ext))
                  for mode in (4097,5001,5002) for ext in ("mkv","mp4")]
            self.show_page(tr("Test lokalny   /   kolorowe pasy, ruch i sygnał co sekundę"),rows,self.localtest)
            return
        if kind=="test":
            self.run(lambda stop:api.fetch(api.RD,"/user"),lambda u:self["detail"].setText(tr("Real-Debrid • konto ")+str(u.get("type","?"))))
        elif kind.startswith("?"):
            self.session.openWithCallback(lambda q:self.browse(kind[1:],q.strip()) if q and q.strip() else None,VirtualKeyBoard,title=tr("Tytuł filmu") if kind=="?movie" else tr("Tytuł serialu"),text="")
        else: self.browse(kind,"")

    def browse(self,kind,q):
        def get_rows(stop):
            items=api.titles(kind,q)
            if not items: return []
            head=tr("Szukaj filmu…") if kind=="movie" else tr("Szukaj serialu…")
            return [(head,(kind,None))]+[(name,(kind,mid),meta) for name,mid,meta in items]
        self.load((tr("Wyniki   /   ")+q) if q else (tr("Filmy") if kind=="movie" else tr("Seriale")),get_rows,self.open_title)

    def series(self,mid):
        self.load(tr("Odcinki"),lambda stop:api.episodes(mid),self.sources)

    def sources(self,mid):
        self.current_mid=mid
        if rdaddon.enabled():
            self.load(tr("Torrentio RD   /   wybierz źródło"),lambda stop:rdaddon.streams(mid),self.addon_play)
            return
        self["detail"].setText(tr("Połącz Torrentio RD w Ustawieniach, aby wyświetlić źródła RD."))

    def addon_play(self,pair):
        if "[rd download]" in self["items"].getCurrent().lower():
            from Screens.MessageBox import MessageBox
            self.session.openWithCallback(lambda ok:self.play(pair,True) if ok else None,
                MessageBox,tr("Torrentio oznaczyło źródło jako RD download. Zlecić pobranie w Real-Debrid?"),MessageBox.TYPE_YESNO,default=False)
        else: self.play(pair,True)

    def files(self,source):
        def listed(rows):
            self.history.append((self.title_text,self.rows,self.action,self["items"].getSelectedIndex()))
            self.show_page(tr("Pliki   /   OK zleca pobranie w RD"),rows,self.play)
            if len(rows)==1:
                self.play(rows[0][1])
            else:
                self["detail"].setText(tr("RD czeka na wybór. Zaznacz plik i naciśnij OK, aby rozpocząć pobieranie."))
        self.run(lambda stop:api.files(source,stop),listed)

    def probe(self):
        if self.job or self.action not in (self.play,self.addon_play): return
        if not self.cached or self.cached[0]!=self.rows[self["items"].getSelectedIndex()][1]:
            self["detail"].setText(tr("Najpierw uruchom wybrany plik przyciskiem OK."))
            return
        url=self.cached[1]
        def show(result):
            self["detail"].setText(result+"  /  "+self.report)
            if result.startswith(("HTTP 401","HTTP 403","HTTP 404","HTTP 410")): self.cached=None
        self.run(lambda stop:api.probe(url),show)

    def returned(self,report=""):
        self.report=report or tr("Zamknięto odtwarzacz")
        self.footer()
        self["detail"].setText(self.report+tr("  •  Czerwony: sprawdź adres filmu"))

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
            self.session.openWithCallback(selected,ChoiceBox,title=tr("Jak odtworzyć?"),
                list=[(tr("Kontynuuj od ")+resume.clock(point),point),(tr("Odtwórz od początku"),0)])
        else:
            self.open_video(pair,addon,mid,name,0)

    def open_video(self,pair,addon,mid,name,point):
        def start(url):
            if not self.cached or self.cached[:2]!=(pair,url):
                self.cached=(pair,url,monotonic())
            ref=eServiceReference(self.mode,0,url)
            ref.setName(name)
            self.detail()
            from .player import FilmPlayer
            player=self.session.openWithCallback(self.returned,FilmPlayer,ref,mid,self.mode,point)
            prefer_polish(player)
        if self.cached and self.cached[0]==pair and monotonic()-self.cached[2]<180:
            start(self.cached[1])
        else:
            self.cached=None
            resolver=rdaddon.resolve if addon else api.resolve
            self.run(lambda stop:resolver(pair,stop),start)
            if self.job:
                self["help"].setText(tr("EXIT  przerwij oczekiwanie"))
                if addon: self["detail"].setText(tr("Torrentio RD • sprawdzam link…"))

def prefer_polish(player):
    timer=eTimer()
    left=[6]
    def check():
        left[0]-=1
        try:
            if player.manual or player.selected_subtitle: return
            subs=player.getCurrentServiceSubtitle()
            for item in (subs and subs.getSubtitleList()) or []:
                if len(item)>=5 and str(item[4]).lower() in ("pol","pl","polish","polski"):
                    player.enableSubtitle(item)
                    return
        except Exception:
            return
        if left[0]>0: timer.start(1500,True)
    timer.callback.append(check)
    player.onClose.append(timer.stop)
    timer.start(1500,True)

