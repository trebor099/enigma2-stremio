"""Opt-in local configuration server. Reach only through an authenticated SSH tunnel."""
import base64
import hmac
import html
import os
import secrets
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Event, Thread, Lock
from urllib.parse import parse_qs, urlsplit
from . import addons, client, i18n, preferences, torrentio, updater
from .version import VERSION

PORT = 8765
LIFETIME = 900
TORRENTIO = addons.TORRENTIO_MANIFEST
TEST_MANIFEST = "https://raw.githubusercontent.com/trebor099/enigma2-stremio/main/tests/manifest/manifest.json"
_lock = Lock()
_panel = None
_update_lock = Lock()
_update = {"candidate": None, "running": False, "message": "", "restarting": False}
_receiver_session = None


def bind_receiver(session):
    """Called from the Enigma2 GUI thread when opening either panel."""
    global _receiver_session
    _receiver_session = session


def update_state():
    with _update_lock:
        return dict(_update)


def check_update():
    with _update_lock:
        if _update["running"] or updater.installing():
            raise client.Problem(L("Update in progress.", "Aktualizacja trwa."))
        _update["candidate"] = None
        _update["message"] = ""
    result = updater.check()
    with _update_lock:
        _update["candidate"] = result
    return L("New version: ", "Nowa wersja: ") + result[0] if result else L("No update available.", "Brak aktualizacji.")


def start_update(tag):
    with _update_lock:
        candidate = _update["candidate"]
        if _update["running"] or updater.installing() or updater.pending_restart or not candidate or tag != candidate[0]:
            raise client.Problem(L("Check for updates again or wait for the current operation.",
                                   "Sprawdź aktualizacje ponownie lub poczekaj na zakończenie operacji."))
        _update.update(candidate=None, running=True, message=L("Starting update…", "Rozpoczynanie aktualizacji…"))

    def progress(message):
        with _update_lock:
            _update["message"] = message

    def worker():
        try:
            updater.install(tag, progress)
            progress(L("Installation verified. Restart Enigma2 to load the new version.",
                       "Instalacja zweryfikowana. Zrestartuj Enigmę2, aby uruchomić nową wersję."))
        except Exception as exc:
            progress(error_message(exc))
        finally:
            with _update_lock:
                _update["running"] = False

    try:
        Thread(target=worker, daemon=True).start()
    except Exception:
        with _update_lock:
            _update["running"] = False
        raise
    return L("Update started. Do not disconnect power.", "Aktualizacja rozpoczęta. Nie odłączaj zasilania.")


def restart_receiver(version):
    """Schedule a native GUI restart, never a shell command or full reboot."""
    from twisted.internet import reactor
    with _update_lock:
        if (_update["running"] or _update["restarting"] or updater.installing()
                or not updater.pending_restart or version != updater.pending_restart or _receiver_session is None):
            raise client.Problem(L("Restart is not available now.", "Restart nie jest teraz dostępny."))
        _update["restarting"] = True
        _update["message"] = L("Restart requested. The connection may close.", "Zlecono restart. Połączenie może się zakończyć.")
        session = _receiver_session

    def finished(message):
        with _update_lock:
            _update["restarting"] = False
            _update["message"] = message

    def cancelled(*args):
        finished(L("Restart cancelled or deferred on the receiver.", "Restart anulowano lub odłożono na dekoderze."))

    def native_restart():
        try:
            from Screens import Standby
            if (updater.installing() or session.nav.getRecordings()
                    or 0 < session.nav.RecordTimer.getNextRecordingTime() < time.time() + 360):
                finished(L("Restart blocked: recording active or imminent.", "Restart wstrzymany: trwa lub zbliża się nagrywanie."))
                return
            reasons = getattr(Standby, "getReasons", None)
            if callable(reasons) and reasons(session, 3):
                finished(L("Restart blocked by an active receiver activity. Try again later.",
                           "Restart wstrzymany przez aktywne zadanie dekodera. Spróbuj później."))
                return
            # The image's normal quit dialog also handles timeshift and other warnings.
            session.openWithCallback(cancelled, Standby.TryQuitMainloop, 3, default_yes=False)
        except Exception:
            finished(L("Could not request restart. Use the receiver power menu.",
                       "Nie można zlecić restartu. Użyj menu zasilania dekodera."))

    try:
        reactor.callFromThread(reactor.callLater, 1.0, native_restart)
    except Exception:
        finished(L("Could not request restart.", "Nie można zlecić restartu."))
        raise
    return L("Restart requested. If the receiver displays a warning, confirm it on the TV.",
             "Zlecono restart. Jeśli dekoder wyświetli ostrzeżenie, potwierdź je na TV.")


def esc(value):
    return html.escape(str(value), quote=True)


def L(en, pl):
    return pl if i18n.language() == "pl" else en


class Panel(HTTPServer):
    allow_reuse_address = True

    def __init__(self, port=PORT):
        super().__init__(("127.0.0.1", port), Handler)
        self.timeout = 0.3
        self.pin = "%08d" % secrets.randbelow(100000000)
        self.csrf = secrets.token_urlsafe(24)
        self.deadline = time.monotonic() + LIFETIME
        self.done = Event()
        self.failures = 0
        self.port = self.server_address[1]
        self.hosts = ("127.0.0.1:%d" % self.port, "localhost:%d" % self.port)
        self.thread = Thread(target=self.loop, daemon=True)

    def get_request(self):
        sock, addr = super().get_request()
        sock.settimeout(8)
        return sock, addr

    def loop(self):
        try:
            while not self.done.is_set() and time.monotonic() < self.deadline:
                self.handle_request()
        finally:
            self.server_close()
            self.done.set()

    def active(self):
        return not self.done.is_set() and time.monotonic() < self.deadline


def active():
    return _panel is not None and _panel.active()


def start():
    global _panel
    with _lock:
        if active():
            return _panel.port, _panel.pin
        _panel = Panel()
        _panel.thread.start()
        return _panel.port, _panel.pin


def stop():
    with _lock:
        if _panel:
            _panel.done.set()


class Handler(BaseHTTPRequestHandler):
    server_version = "StremioPL"
    sys_version = ""

    def log_message(self, *args):
        # URLs, credentials and form fields must never appear in request logs.
        pass

    def reply(self, body, code=200, auth=False):
        data = body.encode("utf-8")
        self.send_response(code)
        if auth:
            self.send_header("WWW-Authenticate", 'Basic realm="StremioPL local configuration"')
        self.send_header("Content-Type","text/html; charset=utf-8")
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("X-Frame-Options","DENY")
        self.send_header("Referrer-Policy","same-origin")
        self.send_header("Content-Security-Policy","default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'")
        self.send_header("Content-Length",str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def authorize(self):
        if not self.server.active() or self.headers.get("Host") not in self.server.hosts or self.client_address[0] != "127.0.0.1":
            self.reply("Forbidden",403)
            return False
        if self.path != "/":
            self.reply("Not found",404)
            return False
        if self.server.failures >= 8:
            self.server.done.set()
            self.reply("Restart the configuration panel",403)
            return False
        expected = "Basic " + base64.b64encode(("stremio:"+self.server.pin).encode()).decode()
        if not hmac.compare_digest(self.headers.get("Authorization","").encode(),expected.encode()):
            if self.headers.get("Authorization"):
                self.server.failures += 1
            self.reply("Sign in with stremio and the receiver pairing code.",401,True)
            return False
        self.server.failures = 0
        return True

    def do_GET(self):
        if self.authorize():
            self.reply(page(self.server.csrf))

    def do_POST(self):
        if not self.authorize():
            return
        origin=self.headers.get("Origin")
        if (origin != "http://"+self.headers.get("Host") or
                self.headers.get("Content-Type","").split(";")[0]!="application/x-www-form-urlencoded"):
            self.reply("Forbidden",403)
            return
        try:
            n=int(self.headers.get("Content-Length","0"))
            if not 0<n<=20000: raise ValueError()
            values=parse_qs(self.rfile.read(n).decode(), keep_blank_values=True, max_num_fields=12)
            if not hmac.compare_digest(values.get("csrf",[""])[0].encode(),self.server.csrf.encode()):
                self.reply("Forbidden",403)
                return
            message=perform(values,self.server.csrf)
        except Exception as exc:
            message=error_message(exc)
        self.reply(page(self.server.csrf,message))


def error_message(exc):
    """Expose only known sanitized service errors, never raw exception paths or URLs."""
    if isinstance(exc,client.Problem):
        return str(exc)
    if isinstance(exc,(ValueError,TypeError,UnicodeError)):
        return L("Invalid form.","Nieprawidłowy formularz.")
    if isinstance(exc,OSError):
        return L("Could not save setting.","Nie można zapisać ustawienia.")
    return L("Operation failed. Error type: ","Operacja nie powiodła się. Typ błędu: ")+type(exc).__name__


def perform(values,csrf):
    def val(name):
        return values.get(name,[""])[0]
    action=val("action")
    if action=="language":
        i18n.set_language(val("value"))
    elif action in ("audio","subtitles"):
        preferences.set_value(action,val("value"))
    elif action=="player":
        preferences.set_player(val("value"))
    elif action=="token":
        key=val("value").strip()
        if not key or len(key)>512 or not key.isascii() or not all(c.isalnum() or c in "._~-" for c in key):
            raise ValueError()
        torrentio.save(client.KEY,key)
        # Replacing a key never silently enables transmission to Torrentio.
        torrentio.activate(False)
    elif action=="rd_on":
        if val("confirm")!="yes": raise ValueError()
        torrentio.activate(True)
    elif action=="rd_off":
        torrentio.activate(False)
    elif action=="rd_test":
        result=torrentio.test_account()
        return L("Real-Debrid account: ","Konto Real-Debrid: ")+str(result.get("type","?"))
    elif action in ("add","test_manifest","torrentio"):
        if val("confirm")!="yes": raise ValueError()
        url={"test_manifest":TEST_MANIFEST,"torrentio":TORRENTIO}.get(action,val("value"))
        url=addons.manifest_url(url)
        previous=next((r for r in addons.entries() if r["url"]==url),None)
        if previous is not None:
            return L("Add-on already enabled.","Dodatek jest już włączony.") if previous.get("enabled") else L("Add-on already saved. Use Enable.","Dodatek jest już zapisany. Wybierz Włącz.")
        addons.add(addons.inspect(url))
    elif action in ("toggle","remove","test"):
        rows=addons.entries()
        # Browser only receives an opaque digest of each configured URL.
        row=next((r for r in rows if hmac.compare_digest(ref(r,csrf),val("value"))),None)
        if row is None: raise ValueError()
        if action=="test":
            addons.inspect(row["url"])
            return L("Add-on connection OK.","Połączenie z dodatkiem OK.")
        addons.change(row["url"],action)
    elif action=="update":
        return check_update()
    elif action=="install_update":
        if val("confirm") != "yes": raise ValueError()
        return start_update(val("value"))
    elif action=="restart":
        if val("confirm") != "yes": raise ValueError()
        return restart_receiver(val("value"))
    else:
        raise ValueError()
    return L("Saved.","Zapisano.")


def ref(row,csrf):
    # Stable only for the lifetime of the panel; no credential in HTML.
    import hashlib
    return hmac.new(csrf.encode(),row["url"].encode(),hashlib.sha256).hexdigest()


def page(csrf,message="",path="/",native_auth=False):
    def form(action,body):
        return '<form method="post" action="%s"><input type="hidden" name="csrf" value="%s"><input type="hidden" name="action" value="%s">%s</form>'%(esc(path),esc(csrf),esc(action),body)
    def button(text):
        return '<button type="submit">'+esc(text)+'</button>'
    def hidden(value):
        return '<input type="hidden" name="value" value="'+esc(value)+'">'
    def confirm(text):
        return '<label class="check"><input type="checkbox" name="confirm" value="yes" required> '+esc(text)+'</label>'
    def select(action,rows,selected):
        opts="".join('<option value="%s"%s>%s</option>'%(esc(value)," selected" if value==selected else "",esc(label)) for label,value in rows)
        return form(action,'<select name="value" aria-label="'+esc(action)+'">'+opts+'</select>'+button(L("Save","Zapisz")))
    state = update_state()
    pending = updater.pending_restart
    updating = state["running"] or updater.installing()
    # While an update runs, only show progress. The refresh is a GET, not a resubmitted POST.
    refresh = '<meta http-equiv="refresh" content="3;url=%s">' % esc(path) if updating or state["restarting"] else ""
    status = '<p role="status" class="notice">'+esc(state["message"])+'</p>' if state["message"] else ""
    if updating:
        controls = '<p>'+esc(L("Update in progress. Do not disconnect power.", "Aktualizacja trwa. Nie odłączaj zasilania."))+'</p>'
    elif state["restarting"]:
        controls = '<p>'+esc(L("Waiting for receiver restart…", "Oczekiwanie na restart dekodera…"))+'</p>'
    elif pending:
        controls = '<p>'+esc(L("Installed version: ", "Zainstalowana wersja: ")+pending+' — '+L("Restart required","Wymagany restart"))+'</p>'
        controls += form("restart",hidden(pending)+confirm(L("Restart Enigma2 now? Viewing may be interrupted.","Zrestartować teraz Enigmę2? Oglądanie może zostać przerwane."))+button(L("Restart Enigma2","Zrestartuj Enigmę2")))
    else:
        controls = form("update",button(L("Check for updates","Sprawdź aktualizacje")))
        if state["candidate"]:
            tag, prerelease = state["candidate"]
            controls += '<p>'+esc(L("Available: ","Dostępna: ")+tag+' ('+(L("Test release","Wersja testowa") if prerelease else L("Release","Wydanie"))+')')+'</p>'
            controls += form("install_update",hidden(tag)+confirm(L("Download and install this version?","Pobrać i zainstalować tę wersję?"))+button(L("Install update","Zainstaluj aktualizację")))
    diagnostics = status+controls
    if updating or state["restarting"]:
        return ('<!doctype html><html lang="%s"><meta charset="utf-8">%s<meta name="viewport" content="width=device-width, initial-scale=1"><title>StremioPL</title>'
                '<style>body{background:#101827;color:#eef3f8;font:18px system-ui;max-width:640px;margin:50px auto;padding:20px}a{color:#79e4c4}</style>'
                '<h1>StremioPL</h1>%s<p><a href="%s">%s</a></p></html>') % (esc(i18n.language()),refresh,diagnostics,esc(path),esc(L("Refresh status","Odśwież status")))
    configured = addons.entries()
    known = {row["url"] for row in configured}
    enabled = sum(bool(row.get("enabled")) for row in configured)
    ui_language = i18n.language()
    player = preferences.player()
    rd_enabled = torrentio.enabled()
    try:
        torrentio.token()
        token_valid = True
        token_status = L("Saved (hidden)", "Zapisany (ukryty)")
    except client.Problem:
        token_valid = False
        token_status = (L("Saved but invalid or unreadable", "Zapisany, ale nieprawidłowy lub niedostępny")
                        if os.path.isfile(client.KEY) else L("Not configured", "Nieskonfigurowany"))
    rd_status = (L("Enabled in settings", "Włączony w ustawieniach") if rd_enabled and token_valid else
                 L("Enabled, token requires attention", "Włączony, token wymaga sprawdzenia") if rd_enabled else
                 L("Disconnected", "Odłączony"))
    media = [(kind, title, preferences.get(kind)) for kind,title in (
        ("subtitles", L("Subtitles", "Napisy")), ("audio", L("Preferred audio", "Preferowane audio")))]
    snapshot = [(L("Interface language", "Język interfejsu"), "Polski" if ui_language == "pl" else "English")]
    snapshot += [(title, preferences.label(value, kind)) for kind,title,value in media]
    snapshot += [(L("Player", "Odtwarzacz"), str(player)),
                 ("Real-Debrid", rd_status),
                 (L("RD token", "Token RD"), token_status),
                 (L("Add-ons enabled / saved", "Dodatki włączone / zapisane"), "%d / %d" % (enabled, len(configured)))]
    summary = '<dl class="snapshot">' + "".join(
        '<div><dt>%s</dt><dd>%s</dd></div>' % (esc(label), esc(value)) for label,value in snapshot) + '</dl>'
    summary += '<p><small>'+esc(L("Saved receiver settings. Use Test RD or Test to verify a live connection.",
                                "Zapisana konfiguracja dekodera. Użyj Test RD lub Test, aby sprawdzić połączenie."))+'</small></p>'
    language = '<div class="setting"><strong>'+esc(L("Interface language","Język interfejsu"))+'</strong>'+select("language",[("English","en"),("Polski","pl")],ui_language)+'</div>'
    prefs = "".join('<div class="setting"><strong>'+esc(title)+'</strong>'+select(kind,preferences.choices(kind),value)+'</div>' for kind,title,value in media)
    modes='<div class="setting"><strong>'+esc(L("Player","Odtwarzacz"))+'</strong>'+select("player",[(str(v),str(v)) for v in (4097,5001,5002)],str(player))+'</div>'
    rd = form("token",'<label>'+esc(L("Replace RD token","Zmień token RD") if token_valid else L("Enter RD token","Wprowadź token RD"))+'<input autocomplete="new-password" type="password" name="value" required maxlength="512"></label>'+button(L("Save token","Zapisz token")))
    if rd_enabled:
        rd += form("rd_off",button(L("Disconnect","Odłącz")))
        rd += form("rd_test",button(L("Test RD","Test RD"))) if token_valid else ""
    elif token_valid:
        rd += form("rd_on",confirm(L("I trust Torrentio with my RD token.","Ufam Torrentio i zezwalam na użycie tokena RD."))+button(L("Connect","Połącz")))
    rows=""
    for index,row in enumerate(configured,1):
        active = bool(row.get("enabled"))
        host = urlsplit(row["url"]).hostname
        # Only known public presets expose their full URL; custom manifest paths may contain keys.
        address = row["url"] if row["url"] in (TORRENTIO, TEST_MANIFEST) else "https://"+host+"/…/manifest.json"
        types = ", ".join(label for kind,label in (("movie",L("Movies","Filmy")),("series",L("Series","Seriale"))) if kind in row["types"])
        rows+='<div class="provider"><div><strong>%s. %s</strong><small class="%s">%s</small><small>%s</small><small class="address">%s</small></div><div class="actions">%s%s%s</div></div>'%(
            index,esc(host),"enabled" if active else "disabled",esc(L("Enabled","Włączony") if active else L("Disabled","Wyłączony")),
            esc(types),esc(address),
            form("test",hidden(ref(row,csrf))+button(L("Test","Test"))),
            form("toggle",hidden(ref(row,csrf))+button(L("Disable","Wyłącz") if active else L("Enable","Włącz"))),
            form("remove",hidden(ref(row,csrf))+button(L("Remove","Usuń"))))
    if not configured:
        rows='<p>'+esc(L("No add-ons configured.","Brak skonfigurowanych dodatków."))+'</p>'
    trust=L("I trust this add-on and authorize requests to it.","Ufam temu dodatkowi i zezwalam na połączenia.")
    add=form("add",'<label>'+esc(L("Manifest URL","Adres manifestu"))+'<input name="value" type="password" autocomplete="off" placeholder="https://…/manifest.json" maxlength="8192" required></label>'+confirm(trust)+button(L("Add manifest","Dodaj manifest")))
    if TEST_MANIFEST not in known:
        add+=form("test_manifest",confirm(trust)+button(L("Add test manifest","Dodaj manifest testowy")))
    if TORRENTIO not in known:
        add+=form("torrentio",confirm(trust)+button(L("Add Torrentio without account","Dodaj Torrentio bez konta")))
    return """<!doctype html><html lang="%s"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>StremioPL</title>
<style>body{margin:0;background:#101827;color:#eef3f8;font:16px system-ui,sans-serif}main{max-width:920px;margin:auto;padding:28px}header{display:flex;justify-content:space-between;align-items:center;margin-bottom:24px}h1{color:#79e4c4;margin:0;font-size:28px}h2{font-size:20px;margin-top:0}section{background:#1b2638;border:1px solid #334259;border-radius:12px;padding:20px;margin:14px 0}form,.provider,.setting{display:flex;gap:12px;align-items:center;flex-wrap:wrap;margin:12px 0}.provider,.setting{justify-content:space-between;border-top:1px solid #334259;padding:12px 0}.actions{display:flex;gap:8px;flex-wrap:wrap}.actions form{margin:0}input,select,button{font:inherit;border:1px solid #476078;border-radius:6px;padding:10px;background:#101827;color:#eef3f8}button{background:#166346;cursor:pointer}label{display:flex;gap:8px;align-items:center;flex-wrap:wrap}small{display:block;color:#a8bed0}p{line-height:1.55}.snapshot{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:12px;margin:0}.snapshot div{padding:12px;border:1px solid #334259;border-radius:8px}.snapshot dt{font-size:14px;color:#a8bed0}.snapshot dd{margin:5px 0 0;font-weight:600}.enabled{color:#79e4c4}.disabled{color:#f4c078}.address{overflow-wrap:anywhere}.provider>div:first-child{min-width:0}.notice{border-left:4px solid #79e4c4;padding:12px;background:#1d3c3b}@media(max-width:600px){main{padding:14px}input:not([type=checkbox]){max-width:100%%;box-sizing:border-box}}</style>
<main><header><h1>StremioPL</h1><span>v%s</span></header>%s<section><h2>%s</h2>%s</section><section><h2>%s</h2>%s%s%s</section><section><h2>Real-Debrid</h2><p>%s</p>%s</section><section><h2>%s</h2>%s%s<p>%s</p></section><section><h2>%s</h2>%s</section><p>%s</p></main></html>"""%(
      esc(i18n.language()),esc(pending or VERSION),'<p role="status" class="notice">'+esc(message)+'</p>' if message else "",
      esc(L("Current configuration","Aktualna konfiguracja")),summary,
      esc(L("Preferences","Preferencje")),language,prefs,modes,
      esc(rd_status),rd,
      esc(L("Stremio add-ons","Dodatki Stremio")),rows,add,
      esc(L("Torrent-only sources need a separate streaming engine; this panel does not install one.","Źródła torrentowe wymagają oddzielnego silnika; panel go nie instaluje.")),
      esc(L("Updates","Aktualizacje")),diagnostics,
      esc(L("Signed in through OpenWebif. Access follows its HTTPS session.", "Zalogowano przez OpenWebif. Dostęp jest związany z jego sesją HTTPS.") if native_auth else
          L("Session expires after 15 minutes. Reopen the TV plugin to refresh settings.","Sesja wygasa po 15 minutach. Otwórz ponownie wtyczkę na TV, aby odświeżyć ustawienia.")))
