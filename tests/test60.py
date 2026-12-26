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
        def __init__(self,secure=True,fields=None,cookie=None,origin="https://receiver"):
            self.secure,self.cookie=secure,cookie
            self.out={}
            self.status=0
            data=urlencode(fields or {}).encode()
            self.content=io.BytesIO(data)
            self.incoming={"host":"receiver","origin":origin,"content-length":str(len(data)),"content-type":"application/x-www-form-urlencoded"}
        def isSecure(self): return self.secure
        def getHeader(self,key): return self.incoming.get(key)
        def getCookie(self,key): return self.cookie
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
print("OpenWebif resource mock: HTTPS-only, expiring pairing, secure cookie and CSRF OK")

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
