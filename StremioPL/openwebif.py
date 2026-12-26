"""Optional OpenWebif resource, HTTPS-only for all configuration and pairing."""
import hmac
import secrets
import time
from urllib.parse import parse_qs, urlsplit
from twisted.web.resource import Resource
from twisted.web.server import NOT_DONE_YET
from twisted.internet.threads import deferToThread
from . import webconfig as ui

PATH = "/stremiopl"
COOKIE = "stremiopl_session"
registered = False
state = None
_native_enabled = True
_busy = False


def active():
    return state is not None and time.monotonic() < state["deadline"]


def start():
    global state, _native_enabled
    _native_enabled = True
    if not active():
        state={"pin":"%08d"%secrets.randbelow(100000000),"deadline":time.monotonic()+900,
               "csrf":secrets.token_urlsafe(24),"pair":secrets.token_urlsafe(24),"session":None,"failures":0}
    return state["pin"]


def stop():
    global state
    state=None


def disable():
    """Explicit stop on the TV; closing the plugin only ends temporary pairing."""
    global _native_enabled
    _native_enabled = False
    stop()


def native_context(request):
    """Use only the server-side authenticated OpenWebif HTTPS session.

    OpenWebif may skip login for localhost, VPNs and streaming access. Its
    regular username/password authentication sets both logged and user.
    Unknown image variants must fall back to the receiver PIN.
    """
    if not _native_enabled or not request.isSecure():
        return None
    try:
        from Components.config import config
        if config.OpenWebif.https_auth.value is not True:
            return None
        namespaces = request.getSession().sessionNamespaces
        user = namespaces.get("user")
        if (namespaces.get("logged") is not True or not isinstance(user, str)
                or not user.strip() or user == "-sid"):
            return None
        return namespaces
    except Exception:
        return None


def native_csrf(context):
    return context.setdefault("stremiopl_csrf", secrets.token_urlsafe(24))


def headers(request):
    for name,value in {
        "Content-Type":"text/html; charset=utf-8",
        "Cache-Control":"no-store", "X-Content-Type-Options":"nosniff",
        "X-Frame-Options":"DENY", "Referrer-Policy":"same-origin",
        "Content-Security-Policy":"default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'",
    }.items():
        request.setHeader(name.encode(),value.encode())


def reply(request,body,code=200):
    headers(request)
    request.setResponseCode(code)
    return body.encode("utf-8")


def note(en,pl,body=""):
    return '<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>StremioPL</title><style>body{background:#101827;color:#eef3f8;font:18px system-ui;max-width:640px;margin:50px auto;padding:20px}input,button{font:inherit;padding:12px;margin:8px}h1{color:#79e4c4}</style><h1>StremioPL</h1><p>'+ui.esc(ui.L(en,pl))+'</p>'+body


def login(request):
    return note("Enter the access code displayed on the receiver.","Wpisz kod dostępu wyświetlony na dekoderze.",
        '<form method="post" action="/stremiopl"><input type="hidden" name="action" value="pair"><input type="hidden" name="csrf" value="'+ui.esc(state["pair"])+'"><input name="pin" type="password" inputmode="numeric" pattern="[0-9]{8}" required maxlength="8" autocomplete="off"><button type="submit">'+ui.esc(ui.L("Connect","Połącz"))+'</button></form>')


def same_origin(host,origin):
    if not host or not origin: return False
    try:
        if isinstance(host,bytes): host=host.decode("ascii")
        if isinstance(origin,bytes): origin=origin.decode("ascii")
        a,b=urlsplit("https://"+host),urlsplit(origin)
        return bool(a.hostname and b.hostname and not a.username and not b.username and
                    not a.path and not a.query and not a.fragment and
                    not b.path and not b.query and not b.fragment and
                    b.scheme=="https" and a.hostname==b.hostname and (a.port or 443)==(b.port or 443))
    except (ValueError,TypeError,UnicodeError):
        return False


def authenticated(request):
    value=request.getCookie(COOKIE.encode())
    return bool(active() and state["session"] and isinstance(value,bytes) and hmac.compare_digest(value,state["session"].encode()))


class ConfigResource(Resource):
    isLeaf=True

    def render_GET(self,request):
        if request.path not in (b"/stremiopl",b"/stremiopl/"):
            return reply(request,"Not found",404)
        if not request.isSecure():
            return reply(request,note("OpenWebif integration is available. Enable trusted HTTPS to configure StremioPL.",
                "Integracja OpenWebif jest dostępna. Włącz zaufane HTTPS, aby skonfigurować StremioPL."),403)
        native = native_context(request)
        if native is not None:
            return reply(request,ui.page(native_csrf(native),path=PATH,native_auth=True))
        if not active():
            return reply(request,note("Enable Web configuration on the receiver first to obtain an access code.","Najpierw włącz Konfigurację WWW na dekoderze, aby uzyskać kod dostępu."),403)
        return reply(request,ui.page(state["csrf"],path=PATH) if authenticated(request) else login(request))

    def render_POST(self,request):
        global _busy
        if not request.isSecure() or request.path not in (b"/stremiopl",b"/stremiopl/"):
            return reply(request,"Forbidden",403)
        native = native_context(request)
        if native is None and not active():
            return reply(request,"Forbidden",403)
        host=request.getHeader("host")
        origin=request.getHeader("origin")
        content_type=request.getHeader("content-type") or ""
        if not same_origin(host,origin) or content_type.split(";")[0].strip().lower()!="application/x-www-form-urlencoded":
            return reply(request,ui.L("Forbidden: unexpected form origin. Reload the HTTPS panel.","Odmowa: nieprawidłowe pochodzenie formularza. Odśwież panel HTTPS."),403)
        try:
            n=int(request.getHeader("content-length") or "0")
            if not 0<n<=20000: raise ValueError()
            request.content.seek(0)
            values=parse_qs(request.content.read(n).decode(), keep_blank_values=True, max_num_fields=12)
        except (ValueError,TypeError,UnicodeError):
            return reply(request,"Invalid form",400)
        old=state
        if values.get("action",[""])[0]=="pair":
            if native is not None or not active():
                return reply(request,"Forbidden",403)
            if not hmac.compare_digest(values.get("csrf",[""])[0].encode(),old["pair"].encode()):
                return reply(request,ui.L("Invalid pairing form. Reload the page.","Nieprawidłowy formularz parowania. Odśwież stronę."),403)
            if old["session"] is not None or not hmac.compare_digest(values.get("pin",[""])[0].encode(),old["pin"].encode()):
                old["failures"]+=1
                if old["failures"]>=8: stop()
                return reply(request,ui.L("Invalid or expired code. Restart Web configuration and reload the page.","Nieprawidłowy lub wygasły kod. Uruchom ponownie konfigurację WWW i odśwież stronę."),403)
            old["session"]=secrets.token_urlsafe(32)
            old["pin"]=""
            request.setHeader(b"Set-Cookie",(COOKIE+"="+old["session"]+"; Path=/stremiopl; Secure; HttpOnly; SameSite=Strict; Max-Age=900").encode())
            return reply(request,ui.page(old["csrf"],path=PATH))
        if native is not None:
            csrf = native.get("stremiopl_csrf", "")
            authorized = bool(csrf)
        else:
            csrf = old["csrf"]
            authorized = authenticated(request)
        if not authorized or not hmac.compare_digest(values.get("csrf",[""])[0].encode(),csrf.encode()):
            return reply(request,"Forbidden",403)
        if _busy:
            return reply(request,"Please wait",409)
        _busy=True
        def finish(result):
            global _busy
            _busy=False
            if getattr(request,"finished",False) or getattr(request,"_disconnected",False): return
            still_authorized = (native_context(request) is native if native is not None else
                                state is old and authenticated(request))
            if not still_authorized:
                request.write(reply(request,"Session expired",403))
            else:
                request.write(reply(request,ui.page(csrf,result,path=PATH,native_auth=native is not None)))
            request.finish()
        def failed(failure):
            return finish(ui.error_message(failure.value))
        try:
            deferToThread(ui.perform,values,csrf).addCallbacks(finish,failed)
        except Exception:
            _busy=False
            raise
        return NOT_DONE_YET
