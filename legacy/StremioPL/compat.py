# -*- coding: utf-8 -*-
"""Small compatibility layer; never disable TLS certificate verification."""
from __future__ import unicode_literals
import binascii
import errno
import io
import os
import re
import sys
import time
from contextlib import closing

LEGACY = sys.version_info[0] == 2
if LEGACY:
    import urllib2 as request
    from urllib2 import HTTPError
    from urlparse import urlsplit, urljoin
    from urllib import quote as _quote, unquote as _unquote, urlencode as _urlencode
    string_types = (basestring,)
    integer_types = (int, long)
    text_type = unicode
else:
    from urllib import request
    from urllib.error import HTTPError
    from urllib.parse import urlsplit, urljoin, quote as _quote, unquote as _unquote, urlencode as _urlencode
    string_types = (str,)
    integer_types = (int,)
    text_type = str

file_errors = (IOError, OSError)
open_text = io.open

def text(value):
    if isinstance(value, Exception) and len(value.args) == 1 and isinstance(value.args[0], string_types):
        value = value.args[0]
    if isinstance(value, bytes):
        return value.decode("utf-8", "replace")
    return text_type(value)

def native(value):
    return text(value).encode("utf-8") if LEGACY else text(value)

def quote(value, safe="/"):
    return _quote(native(value), native(safe))

def unquote(value):
    return text(_unquote(native(value)))

def urlencode(value):
    return _urlencode({native(k): native(v) for k,v in value.items()}) if LEGACY else _urlencode(value)

def fullmatch(pattern, value):
    return re.match("(?:%s)\\Z" % pattern, value)

def ascii_only(value):
    return all(ord(char) < 128 for char in value)

def hexbytes(value):
    return binascii.hexlify(value).decode("ascii")

def fromhex(value):
    return binascii.unhexlify(value.encode("ascii") if isinstance(value, text_type) else value)

def monotonic():
    if hasattr(time, "monotonic"):
        return time.monotonic()
    # Linux kernel uptime is monotonic, unlike the adjustable wall clock.
    with io.open("/proc/uptime", "r", encoding="ascii") as handle:
        return float(handle.read(100).split()[0])

def remove_missing(path):
    try:
        os.unlink(path)
    except OSError as exc:
        if exc.errno != errno.ENOENT:
            raise

def replace(source, target):
    # POSIX rename atomically replaces a regular file on the same filesystem.
    os.rename(source, target)

def write_private(handle, value):
    handle.write(value.encode("utf-8") if isinstance(value, text_type) else value)

def tls_context():
    import ssl
    if not hasattr(ssl, "create_default_context"):
        raise RuntimeError("Verified HTTPS unavailable; upgrade the image")
    context = ssl.create_default_context()
    if not context.check_hostname or context.verify_mode != ssl.CERT_REQUIRED:
        raise RuntimeError("Verified HTTPS unavailable; upgrade the image")
    return context


def make_request(url, data=None, headers=None):
    if LEGACY:
        url = native(url)
        headers = {native(k): native(v) for k,v in (headers or {}).items()}
    return request.Request(url, data=data, headers=headers or {})
