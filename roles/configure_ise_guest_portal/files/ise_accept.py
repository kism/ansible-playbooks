#!/usr/bin/env python3
"""Accept a Cisco ISE hotspot (AUP) guest portal and wait for the network to release the device."""
import http.cookiejar, re, ssl, sys, time, urllib.error, urllib.parse, urllib.request

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36"
ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()),
                                 urllib.request.HTTPSHandler(context=ctx))

class NoRedir(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k): return None

def req(url, data=None, ref=None, xhr=False):
    h = {"User-Agent": UA}
    if ref: h["Referer"] = ref
    if xhr: h["X-Requested-With"] = "XMLHttpRequest"
    body = urllib.parse.urlencode(data).encode() if data is not None else None
    try:
        r = op.open(urllib.request.Request(url, data=body, headers=h), timeout=30)
        return r.status, r.geturl(), r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, url, e.read().decode("utf-8", "replace")

def text(html):
    return re.sub(r"\s+", " ", re.sub(r"<script.*?</script>|<style.*?</style>|<[^>]+>", " ", html, flags=re.S)).strip()

def online():
    # A captive portal answers plain HTTP with a redirect or a meta-refresh page; real internet doesn't.
    try:
        r = urllib.request.build_opener(NoRedir).open(
            urllib.request.Request("http://neverssl.com/", headers={"User-Agent": UA}), timeout=8)
        return "/portal/" not in r.read(4096).decode("utf-8", "replace")
    except Exception:
        return False

def portal_url():
    try:
        r = urllib.request.build_opener(NoRedir).open(
            urllib.request.Request("http://neverssl.com/", headers={"User-Agent": UA}), timeout=8)
        body = r.read().decode("utf-8", "replace")
        return r.headers.get("Location") or (re.search(r'URL=([^"]+)"', body) or [None, None])[1]
    except urllib.error.HTTPError as e:
        return e.headers.get("Location")

for _ in range(10):  # ride out a Wi-Fi (re)connect
    if online():
        print("already online"); sys.exit(0)
    try:
        loc = portal_url(); break
    except urllib.error.URLError as e:
        print("network not ready:", e.reason); time.sleep(3)
else:
    sys.exit(1)
if not loc or "/portal/" not in loc:
    print("no ISE portal redirect found:", loc); sys.exit(1)

status, page, html = req(loc)
print("portal page:", status, page.split("?")[0])
open("/tmp/ise_page.html", "w").write(html)

m = re.search(r'name="aupForm" action="([^"]+)"', html)
if m:
    tok = re.search(r'name="token" value="([^"]+)"', html).group(1)
    url = urllib.parse.urljoin(page, m.group(1))
    status, url, html = req(url, {"token": tok, "aupAccepted": "true"}, ref=page)
    print("accept:", status, text(html)[:160])
    open("/tmp/ise_ok.html", "w").write(html)
    page = url
else:
    print("no terms form on page:", text(html)[:200])

def cfg(key):
    v = re.search(key + r"""\s*:\s*['"]?([^'",}\s]*)""", html)
    return v.group(1) if v else None

coa = {k: cfg(k) for k in ["coaUrl", "coaType", "coaDelay", "coaWait", "coaPollingUrl"]}
print("coa config:", coa)
if coa["coaUrl"]:
    s, _, body = req(urllib.parse.urljoin(page, coa["coaUrl"]), {
        "delayToCoA": coa["coaDelay"] or "0", "coaType": coa["coaType"] or "Reauth", "coaSource": "GUEST",
        "coaReason": "Guest authenticated for network access", "waitForCoA": coa["coaWait"] or "true"},
        ref=page, xhr=True)
    print("coa:", s, body[:200])

tokv = (re.search(r'name="token" value="([^"]+)"', html) or [None, ""])[1]
for i in range(20):
    time.sleep(3)
    if online():
        print("online"); sys.exit(0)
    if coa["coaPollingUrl"]:
        try:
            s, _, body = req(urllib.parse.urljoin(page, coa["coaPollingUrl"]), {"token": tokv}, ref=page, xhr=True)
            print("poll:", s, body[:120])
        except urllib.error.URLError as e:
            print("waiting for Wi-Fi to reconnect:", e.reason)
print("still captive"); sys.exit(2)
