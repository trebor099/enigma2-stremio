"""Loopback HTTP panel, authentication, POST checks, persistence and torrent-only handling."""
from test50 import *
from StremioPL import webconfig as web
import base64
import http.client
from urllib.parse import urlencode

with TemporaryDirectory() as d, patch.object(pref,"PATH",d+"/media"), \
     patch.object(addons,"PATH",d+"/addons"), patch.object(i18n,"PATH",d+"/language"), \
     patch.object(torrentio.api,"KEY",d+"/token"), patch.object(torrentio,"ROOT",d+"/rd"):
    panel=web.Panel(0)
    panel.thread.start()
    auth="Basic "+base64.b64encode(("stremio:"+panel.pin).encode()).decode()
    origin="http://127.0.0.1:"+str(panel.port)
    def request(method="GET",fields=None,headers=None):
        con=http.client.HTTPConnection("127.0.0.1",panel.port,timeout=5)
        h={"Authorization":auth,"Origin":origin}
        if fields is not None: h["Content-Type"]="application/x-www-form-urlencoded"
        h.update(headers or {})
        con.request(method,"/",urlencode(fields) if fields is not None else None,h)
        response=con.getresponse()
        result=(response.status,response.read().decode(),response.getheader("Cache-Control"))
        con.close()
        return result
    try:
        assert panel.server_address[0]=="127.0.0.1"
        assert request(headers={"Authorization":""})[0]==401
        assert request(headers={"Host":"attacker.example"})[0]==403
        status,body,cache=request()
        assert status==200 and cache=="no-store" and "StremioPL" in body
        assert "Preferences" in body and "Add manifest" in body
        assert "Current configuration" in body and "Not configured" in body
        assert "No add-ons configured." in body and "<dd>0 / 0</dd>" in body
        assert request("POST",{"action":"language","value":"pl","csrf":"bad"})[0]==403
        assert request("POST",{"action":"language","value":"pl","csrf":panel.csrf},headers={"Origin":"http://attacker.example"})[0]==403
        def submit(action,value="",**fields):
            return request("POST",dict(action=action,value=value,csrf=panel.csrf,**fields))
        assert "Preferencje" in submit("language","pl")[1]
        submit("audio","pl")
        submit("player","5001")
        submit("subtitles","en")
        assert pref.get("audio")=="pl" and pref.player()==5001 and pref.get("subtitles")=="en"
        body=submit("token","test-key-not-for-display")[1]
        assert "test-key-not-for-display" not in body
        assert "Aktualna konfiguracja" in body and "<dd>5001</dd>" in body
        assert "<dd>Polski</dd>" in body and "<dd>Angielski</dd>" in body
        assert "<dd>Zapisany (ukryty)</dd>" in body and "<dd>Odłączony</dd>" in body
        assert "Włączony w ustawieniach" in submit("rd_on",confirm="yes")[1]
        assert "Odłączony" in submit("rd_off")[1]
        assert not torrentio.enabled() and os.stat(torrentio.api.KEY).st_mode & 0o777==0o600
        row={"url":"https://example.org/private-test-key/manifest.json","name":"example.org","enabled":True,"types":["movie"]}
        with patch.object(addons,"inspect",return_value=row) as inspect:
            assert "example.org" in submit("add",row["url"],confirm="yes")[1]
            inspect.assert_called_once_with(row["url"])
        body=request()[1]
        assert "private-test-key" not in body
        assert "<dd>1 / 1</dd>" in body and "https://example.org/…/manifest.json" in body
        assert '<small class="enabled">Włączony</small>' in body and "<small>Filmy</small>" in body
        body=submit("toggle",web.ref(row,panel.csrf))[1]
        assert "<dd>0 / 1</dd>" in body and '<small class="disabled">Wyłączony</small>' in body
        assert not addons.entries()[0]["enabled"]
        submit("remove",web.ref(row,panel.csrf))
        assert addons.entries()==[]
        spec={"types":["movie"],"resources":["stream"]}
        with patch.object(addons,"fetch",side_effect=[spec,{"streams":[{"infoHash":"0"*40}]}]):
            try: addons.sources(row,"tt123")
            except addons.Problem as error: assert "silnika" in str(error)
            else: raise AssertionError("Torrent-only source should not reach media player")
    finally:
        panel.done.set()
        panel.thread.join(3)
        assert not panel.active()
print("Web panel authentication, CSRF, host checks, PL/EN, masked settings and local persistence OK")
# Resolver URLs must not expose a credential embedded inside a manifest field.
configured={"url":"https://example.org/alldebrid=private-fixture-key/manifest.json","name":"example.org","enabled":True,"types":["movie"]}
with patch.object(addons,"fetch",side_effect=[{"types":["movie"],"resources":["stream"]},
    {"streams":[{"url":"https://example.org/resolve/alldebrid/private-fixture-key/file"},{"url":"https://media.example.org/private-fixture-key/file"},{"url":"https://media.example.org/test.mp4"}]}]):
    assert addons.sources(configured,"tt123")==[("HTTPS source 1",("tt123","https://media.example.org/test.mp4"))]

# OpenWebif's resource is optional; use lightweight Twisted/request doubles.
import io
import types
with patch.dict(sys.modules, {
    "twisted.web": types.ModuleType("twisted.web"),
    "twisted.web.resource": types.SimpleNamespace(Resource=object),
    "twisted.web.server": types.SimpleNamespace(NOT_DONE_YET=object()),
}):
    from StremioPL import openwebif as ow
    class Request:
        path=b"/stremiopl"
        finished=False
        _disconnected=False
        def __init__(self,secure=True,fields=None,cookie=None,origin="https://receiver",namespaces=None):
            self.secure,self.cookie=secure,cookie
            self.namespaces=namespaces if namespaces is not None else {}
            self.out={}
            self.status=0
            data=urlencode(fields or {}).encode()
            self.content=io.BytesIO(data)
            self.incoming={"host":"receiver","origin":origin,"content-length":str(len(data)),"content-type":"application/x-www-form-urlencoded"}
        def isSecure(self): return self.secure
        def getHeader(self,key): return self.incoming.get(key)
        def getCookie(self,key): return self.cookie
        def getSession(self): return types.SimpleNamespace(sessionNamespaces=self.namespaces)
        def write(self,body): self.body=body
        def finish(self): self.finished=True
        def setHeader(self,key,value): self.out[key]=value
        def setResponseCode(self,status): self.status=status
    resource=ow.ConfigResource()
    req=Request(False)
    body=resource.render_GET(req)
    assert req.status==403 and b"password" not in body
    ow.start()
    req=Request()
    body=resource.render_GET(req)
    assert req.status==200 and b'name="pin"' in body
    assert req.out[b"Referrer-Policy"]==b"same-origin"
    assert ow.state["pair"].encode() in body
    assert ow.same_origin("receiver:443","https://receiver")
    assert not ow.same_origin("receiver","null")
    assert not ow.same_origin("receiver","https://malicious.test")
    assert not ow.same_origin("receiver","http://receiver")
    req=Request(fields={"action":"pair","pin":ow.state["pin"],"csrf":ow.state["pair"]},origin="https://malicious.test")
    resource.render_POST(req)
    assert req.status==403
    req=Request(fields={"action":"pair","pin":ow.state["pin"]})
    resource.render_POST(req)
    assert req.status==403
    req=Request(fields={"action":"pair","pin":ow.state["pin"],"csrf":ow.state["pair"]})
    body=resource.render_POST(req)
    assert req.status==200 and b'action="/stremiopl"' in body
    assert b"Secure; HttpOnly; SameSite=Strict" in req.out[b"Set-Cookie"]
    cookie=ow.state["session"].encode()
    req=Request(cookie=cookie)
    assert b'action="/stremiopl"' in resource.render_GET(req)
    req=Request(fields={"action":"language","value":"pl","csrf":"wrong"},cookie=cookie)
    assert resource.render_POST(req)==b"Forbidden"
    with patch.object(ow,"deferToThread") as thread:
        req=Request(fields={"action":"language","value":"pl","csrf":ow.state["csrf"]},cookie=cookie)
        assert resource.render_POST(req) is ow.NOT_DONE_YET
        thread.assert_called_once_with(ow.ui.perform,{"action":["language"],"value":["pl"],"csrf":[ow.state["csrf"]]},ow.state["csrf"])
    ow.stop()
    req=Request(cookie=cookie)
    resource.render_GET(req)
    assert req.status==403
    ow._busy=False  # The earlier mocked worker did not run its completion callback.
    native_config=types.SimpleNamespace(OpenWebif=types.SimpleNamespace(https_auth=types.SimpleNamespace(value=True)))
    with patch.dict(sys.modules,{"Components.config":types.SimpleNamespace(config=native_config)}):
        genuine={"logged":True,"user":"fixture-user"}
        # Successful native login can access the page without activating a TV PIN.
        req=Request(namespaces=genuine)
        body=resource.render_GET(req)
        assert req.status==200 and b'name="pin"' not in body
        assert b"Signed in through OpenWebif" in body
        token=genuine["stremiopl_csrf"]
        assert token.encode() in body and b"fixture-user" not in body
        for ns in ({}, {"logged":True}, {"logged":True,"user":"-sid"}, {"logged":False,"user":"fixture-user"}):
            req=Request(namespaces=ns)
            req.incoming["authorization"]="Basic fixture"
            resource.render_GET(req)
            assert req.status==403  # Never trust a header, localhost or a logged flag alone.
        req=Request(False,namespaces=genuine)
        resource.render_GET(req)
        assert req.status==403
        native_config.OpenWebif.https_auth.value=False
        req=Request(namespaces=genuine)
        resource.render_GET(req)
        assert req.status==403
        ow.start()
        req=Request(namespaces=genuine)
        assert b'name="pin"' in resource.render_GET(req)
        ow.stop()
        native_config.OpenWebif.https_auth.value=True
        another={"logged":True,"user":"another-fixture"}
        body=resource.render_GET(Request(namespaces=another))
        assert another["stremiopl_csrf"]!=token
        with patch.object(ow,"deferToThread") as thread:
            for ns,origin,csrf in [(another,"https://receiver",token),(genuine,"https://bad.example",token),
                                   (genuine,"https://receiver","wrong"),({},"https://receiver",token)]:
                req=Request(namespaces=ns,origin=origin,fields={"action":"restart","csrf":csrf,"confirm":"yes"})
                resource.render_POST(req)
                assert req.status==403
            thread.assert_not_called()
            req=Request(namespaces=genuine,fields={"action":"update","csrf":token})
            assert resource.render_POST(req) is ow.NOT_DONE_YET
            thread.assert_called_once_with(ow.ui.perform,{"action":["update"],"csrf":[token]},token)
            finished=thread.return_value.addCallbacks.call_args.args[0]
            finished("Done")
            assert req.status==200 and req.finished and b"Signed in through OpenWebif" in req.body
            assert not ow._busy
        ow.disable()
        req=Request(namespaces=genuine)
        resource.render_GET(req)
        assert req.status==403
        ow.start()
        req=Request(namespaces=genuine)
        assert b'name="pin"' not in resource.render_GET(req)
        ow.stop()  # Closing the TV plugin leaves authenticated OpenWebif access intact.
        req=Request(namespaces=genuine)
        assert b'name="pin"' not in resource.render_GET(req)
print("OpenWebif resource mock: HTTPS, native login, PIN fallback, independent CSRF and explicit stop OK")

# Duplicate manifest is idempotent; known safe error details survive OpenWebif.
with TemporaryDirectory() as d, patch.object(addons,"PATH",d+"/addons"), patch.object(i18n,"PATH",d+"/language"):
    row={"url":addons.TORRENTIO_MANIFEST,"name":"torrentio.strem.fun","enabled":True,"types":["movie","series"]}
    addons.add(row)
    with patch.object(addons,"inspect") as inspect:
        assert web.perform({"action":["torrentio"],"confirm":["yes"]},"nonce")=="Add-on already enabled."
        inspect.assert_not_called()
    addons.change(row["url"],"toggle")
    assert web.perform({"action":["torrentio"],"confirm":["yes"]},"nonce")=="Add-on already saved. Use Enable."
    body=web.page("nonce")
    assert "Add Torrentio without account" not in body
    assert addons.TORRENTIO_MANIFEST in body and "Movies, Series" in body
    assert web.error_message(addons.Problem("Add-on HTTP 429."))=="Add-on HTTP 429."
    assert "private-token" not in web.error_message(RuntimeError("private-token"))
print("Duplicate manifest handling and safe error messages OK")

# Browser update state: candidate from GitHub, explicit confirmation, background job,
# no duplicate install, progress GET, verified installation and native restart.
from threading import Event
import time
from StremioPL import updater
from unittest.mock import MagicMock
with TemporaryDirectory() as d, patch.object(i18n,"PATH",d+"/language"), \
     patch.object(web,"_update",{"candidate":None,"running":False,"message":"","restarting":False}), \
     patch.object(updater,"pending_restart",False), patch.object(updater,"check",return_value=(next_tag,True)):
    def action(name,value="",confirm="yes"):
        return web.perform({"action":[name],"value":[value],"confirm":[confirm]},"nonce")
    assert "Install update" not in web.page("nonce")
    assert next_tag in action("update")
    assert "Install update" in web.page("nonce") and "Test release" in web.page("nonce")
    gate=Event()
    entered=Event()
    def fake_install(tag, progress):
        assert tag==next_tag
        progress("Downloading fixture")
        entered.set()
        assert gate.wait(5)
        updater.pending_restart=tag[1:]
    with patch.object(updater,"install",side_effect=fake_install) as install:
        for tag, confirm in [(higher_tag,"yes"),(next_tag,"no")]:
            try:
                action("install_update",tag,confirm)
                assert False
            except (ValueError,updater.Problem): pass
        install.assert_not_called()
        action("install_update",next_tag)
        assert entered.wait(2)
        body=web.page("nonce",path="/stremiopl")
        assert "Downloading fixture" in body and 'content="3;url=/stremiopl"' in body
        assert "Install update" not in body and "Restart Enigma2" not in body
        try:
            action("install_update",next_tag)
            assert False
        except updater.Problem: pass
        install.assert_called_once()
        gate.set()
        for _ in range(100):
            if not web.update_state()["running"]: break
            time.sleep(.01)
    assert updater.pending_restart==next_tag[1:]
    assert "Installation verified" in web.page("nonce") and "Restart Enigma2" in web.page("nonce")
    assert "v"+next_tag[1:] in web.page("nonce")
    session=MagicMock()
    session.nav.getRecordings.return_value=[]
    session.nav.RecordTimer.getNextRecordingTime.return_value=-1
    standby=types.SimpleNamespace(TryQuitMainloop=object(),getReasons=MagicMock(return_value=""))
    reactor=MagicMock()
    reactor.callFromThread.side_effect=lambda method,*args: method(*args)
    with patch.object(web,"_receiver_session",session), patch.dict(sys.modules,{"Screens":types.SimpleNamespace(Standby=standby),"Screens.Standby":standby,"twisted.internet":types.SimpleNamespace(reactor=reactor)}):
        try:
            action("restart",next_tag[1:],confirm="no")
            assert False
        except ValueError: pass
        reactor.callFromThread.assert_not_called()
        action("restart",next_tag[1:])
        assert reactor.callLater.call_args.args[0]==1.0
        # Recording guard runs on GUI thread, before launch.
        session.nav.getRecordings.return_value=["recording"]
        reactor.callLater.call_args.args[1]()
        session.openWithCallback.assert_not_called()
        assert "recording" in web.update_state()["message"]
        session.nav.getRecordings.return_value=[]
        action("restart",next_tag[1:])
        reactor.callLater.call_args.args[1]()
        assert session.openWithCallback.call_args.args[1:]==(standby.TryQuitMainloop,3)
        assert session.openWithCallback.call_args.kwargs=={"default_yes":False}
        session.openWithCallback.call_args.args[0](False)
        assert not web.update_state()["restarting"]
    updater.pending_restart=False
    action("update")
    with patch.object(updater,"install",side_effect=updater.Problem("Package installation failed (opkg exit 255).")):
        action("install_update",next_tag)
        for _ in range(100):
            if not web.update_state()["running"]: break
            time.sleep(.01)
    assert "opkg exit 255" in web.page("nonce")
    assert "Restart Enigma2" not in web.page("nonce") and not updater.pending_restart
    i18n.set_language("pl")
    action("update")
    assert "Zainstaluj aktualizację" in web.page("nonce")
print("Browser update confirmation, background progress, failure, repeat protection and native restart OK")

# OpenWebif's menu expects the six-field external GUI registration.
import runpy
registration=MagicMock(return_value=True)
with patch.dict(sys.modules,{"Plugins.Extensions.WebInterface.WebChilds.Toplevel":types.SimpleNamespace(addExternalChild=registration),
                             "Plugins.Extensions.StremioPL":types.SimpleNamespace(openwebif=ow)}):
    with patch.object(ow,"registered",False):
        runpy.run_path(str(Path(__file__).resolve().parents[1]/"packaging"/"StremioPLWebif.py"))
        args=registration.call_args.args[0]
        assert len(args)==6 and args[0]=="stremiopl" and isinstance(args[1],ow.ConfigResource)
        assert args[2:]==("StremioPL",1,True,"_blank") and ow.registered
print("OpenWebif external menu registration metadata OK")

# Invalidate only our own cached external hook when upgrading.
with TemporaryDirectory() as d:
    external=Path(d)/"usr/lib/enigma2/python/Plugins/Extensions/WebInterface/WebChilds/External"
    cache=external/"__pycache__"
    cache.mkdir(parents=True)
    owned=[external/"StremioPLWebif.pyc",external/"StremioPLWebif.pyo",cache/"StremioPLWebif.cpython-312.pyc"]
    other=[external/"OtherPlugin.pyc",cache/"OtherPlugin.cpython-312.pyc",external/"StremioPLWebif.py"]
    for file in owned+other:
        file.write_bytes(b"fixture")
    script=Path(d)/"postinst"
    script.write_bytes(build.POSTINST)
    subprocess.run(["sh",str(script)],env=dict(os.environ,IPKG_INSTROOT=d),check=True)
    assert not any(file.exists() for file in owned)
    assert all(file.exists() for file in other)
print("External hook cache cleanup preserves other plugins and source OK")
