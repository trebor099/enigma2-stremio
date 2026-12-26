"""Check and install explicitly selected releases from the project repository."""
import hashlib
import json
import re
import shutil
import ssl
import subprocess
import tempfile
from threading import Lock
from pathlib import Path
from urllib import request
from urllib.parse import urlsplit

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
LOG_PATH = Path("/tmp/stremiopl-update.log")
PACKAGE_NAME = "enigma2-plugin-extensions-stremiopl"


def allowed(url):
    u = urlsplit(url)
    return u.scheme == "https" and u.netloc.lower() in HOSTS


class GitHubRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not allowed(newurl):
            raise Problem(tr("Unexpected update download address."))
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(url, limit):
    if not allowed(url):
        raise Problem(tr("Unexpected update download address."))
    try:
        opener = request.build_opener(GitHubRedirect(),
                                      request.HTTPSHandler(context=ssl.create_default_context()))
        req = request.Request(url, headers={"User-Agent": "StremioPL/" + VERSION})
        with opener.open(req, timeout=30) as response:
            data = response.read(limit + 1)
        if len(data) > limit:
            raise Problem(tr("Update response is too large."))
        return data
    except Problem:
        raise
    except Exception as exc:
        raise Problem(tr("Could not contact GitHub. Try again later.")) from exc


def version_tuple(tag):
    if not isinstance(tag, str) or not re.fullmatch(r"v?[0-9]{1,5}\.[0-9]{1,5}\.[0-9]{1,5}", tag):
        return None
    return tuple(int(part) for part in tag.lstrip("v").split("."))


def select_release(releases, current=VERSION):
    if not isinstance(releases, list):
        raise Problem(tr("Invalid GitHub release information."))
    installed = version_tuple(current)
    candidates = []
    for row in releases:
        if not isinstance(row, dict) or row.get("draft") or row.get("published_at") is None:
            continue
        tag = row.get("tag_name")
        parsed = version_tuple(tag)
        if not parsed or not tag.startswith("v") or parsed <= installed:
            continue
        package = "StremioPL_" + tag[1:] + "_all.ipk"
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
    except (ValueError, UnicodeError) as exc:
        raise Problem(tr("Invalid GitHub release information.")) from exc
    return select_release(releases)


def expected_hash(data, package):
    try:
        lines = data.decode("ascii").splitlines()
    except UnicodeError:
        lines = []
    matches = [m.group(1).lower() for line in lines
               if (m := re.fullmatch(r"([0-9a-fA-F]{64}) +\*?" + re.escape(package), line))]
    if len(matches) != 1:
        raise Problem(tr("Missing or invalid package checksum."))
    return matches[0]


def save_log(output):
    """Keep package-manager output locally, with permissions limited to root."""
    fd, temporary = tempfile.mkstemp(prefix=".stremiopl-update-", dir=str(LOG_PATH.parent))
    try:
        with open(fd, "wb") as target:
            target.write(output[-128 * 1024:])
        Path(temporary).replace(LOG_PATH)
    finally:
        try:
            Path(temporary).unlink()
        except FileNotFoundError:
            pass


def verify_installed(opkg, expected):
    result = subprocess.run([opkg, "status", PACKAGE_NAME], stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, check=False)
    status = result.stdout.decode("utf-8", errors="replace")
    matches = re.findall(r"^Version:\s*(\S+)\s*$", status, re.M)
    states = re.findall(r"^Status:\s*(.*?)\s*$", status, re.M)
    source = Path(__file__).with_name("version.py").read_text(encoding="utf-8")
    versions = re.findall(r'^VERSION\s*=\s*"([^"]+)"\s*$', source, re.M)
    if (result.returncode or matches != [expected]
            or len(states) != 1 or states[0].split()[-1:] != ["installed"]
            or versions != [expected]):
        raise Problem(tr("Installation could not be verified. Check /tmp/stremiopl-update.log."))



def installing():
    return _install_lock.locked()


def install(tag, progress):
    if not _install_lock.acquire(blocking=False):
        raise Problem(tr("Update in progress. Do not disconnect power."))
    try:
        return _install(tag, progress)
    finally:
        _install_lock.release()


def _install(tag, progress):
    global pending_restart
    parsed = version_tuple(tag)
    if pending_restart:
        raise Problem(tr("Restart Enigma2 before checking again."))
    if not parsed or not tag.startswith("v") or parsed <= version_tuple(VERSION):
        raise Problem(tr("Invalid update version."))
    opkg = shutil.which("opkg")
    if not opkg:
        raise Problem(tr("The opkg package manager is unavailable."))
    package = "StremioPL_" + tag[1:] + "_all.ipk"
    base = DOWNLOAD + tag + "/"
    progress(tr("Downloading update…"))
    checksum = expected_hash(fetch(base + "SHA256SUMS", 16 * 1024), package)
    payload = fetch(base + package, 16 * 1024 * 1024)
    if hashlib.sha256(payload).hexdigest() != checksum:
        raise Problem(tr("Package checksum mismatch. Installation cancelled."))
    try:
        with tempfile.TemporaryDirectory(prefix="stremiopl-update-") as directory:
            path = Path(directory) / package
            path.write_bytes(payload)
            progress(tr("Refreshing package list…"))
            # An unavailable feed must not prevent installing a package whose
            # dependencies are already present or available in the cached index.
            refresh = subprocess.run([opkg, "update"], stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, check=False)
            progress(tr("Installing update. Please wait…"))
            result = subprocess.run([opkg, "install", str(path)], stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT, check=False)
            save_log(b"=== opkg update ===\n" + refresh.stdout +
                     b"\n=== opkg install ===\n" + result.stdout)
            if result.returncode:
                raise Problem(tr("Package installation failed (opkg exit %d). See /tmp/stremiopl-update.log.") % result.returncode)
            verify_installed(opkg, tag[1:])
    except OSError as exc:
        raise Problem(tr("Could not install the update.")) from exc
    pending_restart = tag[1:]
