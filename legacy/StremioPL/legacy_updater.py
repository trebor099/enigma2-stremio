# -*- coding: utf-8 -*-
"""Manual Legacy updates from the project GitHub releases."""
from __future__ import unicode_literals
import json
import os
import re
from threading import Lock
from . import compat as C
from .compat import request, urlsplit
from .client import Problem
from .i18n import tr
from .version import VERSION

REPO = "trebor099/enigma2-stremio"
RELEASES = "https://api.github.com/repos/" + REPO + "/releases?per_page=100"
DOWNLOAD = "https://github.com/" + REPO + "/releases/download/"
HOSTS = {"api.github.com", "github.com", "release-assets.githubusercontent.com",
         "objects.githubusercontent.com", "github-releases.githubusercontent.com"}
pending_restart = False
_install_lock = Lock()
LOG_PATH = "/tmp/stremiopl-update.log"
VERSION_PATH = os.path.join(os.path.dirname(__file__), "version.py")
PREFIX = "legacy-v"
PACKAGE_NAME = "enigma2-plugin-extensions-stremiopl"


def allowed(url):
    u = urlsplit(url)
    return u.scheme == "https" and u.netloc.lower() in HOSTS


class GitHubRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not allowed(newurl):
            raise Problem(tr("Unexpected update download address."))
        return request.HTTPRedirectHandler.redirect_request(self, req, fp, code, msg, headers, newurl)


def fetch(url, limit):
    if not allowed(url):
        raise Problem(tr("Unexpected update download address."))
    try:
        opener = request.build_opener(GitHubRedirect(),
                                      request.HTTPSHandler(context=C.tls_context()))
        req = C.make_request(url, headers={"User-Agent": "StremioPL/" + VERSION})
        with C.closing(opener.open(req, timeout=30)) as response:
            data = response.read(limit + 1)
        if len(data) > limit:
            raise Problem(tr("Update response is too large."))
        return data
    except Problem:
        raise
    except Exception:
        raise Problem(tr("Could not contact GitHub. Try again later."))


def version_tuple(tag):
    if not isinstance(tag, C.string_types) or not C.fullmatch(r"[0-9]{1,5}\.[0-9]{1,5}\.[0-9]{1,5}", tag):
        return None
    return tuple(int(part) for part in tag.split("."))


def release_version(tag):
    if isinstance(tag, C.string_types) and tag.startswith(PREFIX):
        return version_tuple(tag[len(PREFIX):])


def select_release(releases, current=VERSION):
    if not isinstance(releases, list):
        raise Problem(tr("Invalid GitHub release information."))
    installed = version_tuple(current)
    candidates = []
    for row in releases:
        if not isinstance(row, dict) or row.get("draft") or row.get("published_at") is None:
            continue
        tag = row.get("tag_name")
        parsed = release_version(tag)
        if not parsed or parsed <= installed:
            continue
        package = "StremioPL_" + tag[len(PREFIX):] + "_py2_all.ipk"
        assets = row.get("assets", [])
        if not isinstance(assets, list):
            continue
        base = DOWNLOAD + tag + "/"
        names = {a.get("name") for a in assets if isinstance(a, dict)
                 and a.get("state") == "uploaded"
                 and a.get("name") in (package, "SHA256SUMS")
                 and a.get("browser_download_url") == base + a.get("name")}
        if names == {package, "SHA256SUMS"}:
            candidates.append((parsed, tag, bool(row.get("prerelease"))))
    return max(candidates)[1:] if candidates else None


def check():
    if pending_restart:
        raise Problem(tr("Restart Enigma2 before checking again."))
    try:
        releases = json.loads(fetch(RELEASES, 4 * 1024 * 1024))
    except (ValueError, UnicodeError):
        raise Problem(tr("Invalid GitHub release information."))
    return select_release(releases)


def expected_hash(data, package):
    try:
        lines = data.decode("ascii").splitlines()
    except UnicodeError:
        lines = []
    matches = []
    for line in lines:
        match = C.fullmatch(r"([0-9a-fA-F]{64}) +\*?" + re.escape(package), line)
        if match:
            matches.append(match.group(1).lower())
    if len(matches) != 1:
        raise Problem(tr("Missing or invalid package checksum."))
    return matches[0]


def find_opkg():
    return next((p for p in ("/usr/bin/opkg", "/bin/opkg", "/usr/sbin/opkg")
                 if os.access(p, os.X_OK)), None)


def run_opkg(opkg, *args):
    import subprocess
    command = [C.native(a) for a in (opkg,) + args]
    proc = subprocess.Popen(command, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, close_fds=True)
    output = proc.communicate()[0]
    return proc.returncode, output


def save_log(output):
    import tempfile
    fd, path = tempfile.mkstemp(prefix=".stremiopl-", dir=os.path.dirname(LOG_PATH))
    try:
        with os.fdopen(fd, "wb") as target:
            target.write(output[-128 * 1024:])
        C.replace(path, LOG_PATH)
    finally:
        C.remove_missing(path)


def verify_installed(opkg, expected):
    code, output = run_opkg(opkg, "status", PACKAGE_NAME)
    status = C.text(output)
    matches = re.findall(r"^Version:\s*(\S+)\s*$", status, re.M)
    states = re.findall(r"^Status:\s*(.*?)\s*$", status, re.M)
    with C.open_text(VERSION_PATH, encoding="utf-8") as handle:
        source = handle.read()
    versions = re.findall(r'^VERSION\s*=\s*"([^"]+)"\s*$', source, re.M)
    if (code or matches != [expected]
            or len(states) != 1 or states[0].split()[-1:] != ["installed"]
            or versions != [expected]):
        raise Problem(tr("Installation could not be verified. Check /tmp/stremiopl-update.log."))



def installing():
    return _install_lock.locked()


def install(tag, progress):
    if not _install_lock.acquire(False):
        raise Problem(tr("Update in progress. Do not disconnect power."))
    try:
        return _install(tag, progress)
    except (ImportError, IOError, OSError):
        raise Problem(tr("Could not install the update."))
    finally:
        _install_lock.release()


def _install(tag, progress):
    global pending_restart
    parsed = release_version(tag)
    if pending_restart:
        raise Problem(tr("Restart Enigma2 before checking again."))
    if not parsed or parsed <= version_tuple(VERSION):
        raise Problem(tr("Invalid update version."))
    import hashlib
    import tempfile
    import shutil
    opkg = find_opkg()
    if not opkg:
        raise Problem(tr("The opkg package manager is unavailable."))
    package = "StremioPL_" + tag[len(PREFIX):] + "_py2_all.ipk"
    base = DOWNLOAD + tag + "/"
    progress(tr("Downloading update…"))
    checksum = expected_hash(fetch(base + "SHA256SUMS", 16 * 1024), package)
    payload = fetch(base + package, 16 * 1024 * 1024)
    if hashlib.sha256(payload).hexdigest() != checksum:
        raise Problem(tr("Package checksum mismatch. Installation cancelled."))
    directory = tempfile.mkdtemp(prefix="stremiopl-update-", dir="/tmp")
    try:
        path = os.path.join(directory, package)
        with open(path, "wb") as target:
            target.write(payload)
        progress(tr("Refreshing package list…"))
        # Old OpenATV feeds may be offline. Still try the verified local IPK.
        _, refresh = run_opkg(opkg, "update")
        progress(tr("Installing update. Please wait…"))
        code, output = run_opkg(opkg, "install", path)
        save_log(b"=== opkg update ===\n" + refresh + b"\n=== opkg install ===\n" + output)
        if code:
            raise Problem(tr("Package installation failed (opkg exit %d). See /tmp/stremiopl-update.log.") % code)
        verify_installed(opkg, tag[len(PREFIX):])
        pending_restart = tag[len(PREFIX):]
    finally:
        shutil.rmtree(directory, ignore_errors=True)
