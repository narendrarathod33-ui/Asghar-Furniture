#!/usr/bin/env python3
"""Try to download YouTube video qD3periYNzc via cobalt/piped/invidious mirrors."""
import json, os, shutil, subprocess, sys, urllib.request, urllib.error

VID = "qD3periYNzc"
YT = f"https://www.youtube.com/watch?v={VID}"
OUT = "assets/img/slider/delsea-modular-sofa.mp4"
os.makedirs(os.path.dirname(OUT), exist_ok=True)
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36"}

def log(*a):
    print(*a, flush=True)

def fetch(url, timeout=20, headers=None, data=None):
    h = dict(UA); h.update(headers or {})
    req = urllib.request.Request(url, headers=h, data=data)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()

def download(url, dest, timeout=180):
    h = dict(UA)
    req = urllib.request.Request(url, headers=h)
    n = 0
    with urllib.request.urlopen(req, timeout=timeout) as r, open(dest, "wb") as o:
        while True:
            chunk = r.read(1 << 20)
            if not chunk:
                break
            o.write(chunk); n += len(chunk)
    return n

def ok(path):
    if not path or not os.path.exists(path) or os.path.getsize(path) < 50000:
        return False
    # verify with ffprobe if available
    if shutil.which("ffprobe"):
        r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                            "-of", "csv=p=0", path], capture_output=True, text=True)
        log(" ffprobe:", r.stdout.strip(), r.stderr.strip()[:200])
        try:
            return 20 < float(r.stdout.strip()) < 60
        except Exception:
            return False
    return True

def finish(tmp):
    if ok(tmp):
        shutil.move(tmp, OUT)
        log("SUCCESS", OUT, os.path.getsize(OUT))
        return True
    log(" downloaded but invalid/small:", tmp, os.path.getsize(tmp) if os.path.exists(tmp) else None)
    return False

def merge(video, audio, dest):
    ff = shutil.which("ffmpeg")
    if not ff:
        log(" no ffmpeg to merge"); return False
    r = subprocess.run([ff, "-y", "-v", "error", "-i", video, "-i", audio, "-c", "copy", dest],
                       capture_output=True, text=True)
    log(" merge rc", r.returncode, r.stderr[:300])
    return r.returncode == 0 and os.path.exists(dest)

# ---------- Cobalt ----------
COBALT = [
 "https://cobalt-omega.canine.tools","https://nuko-c.meowing.de","https://yuuri-c.meowing.de",
 "https://cobalt-api.wbreiler.com","https://capi.3kh0.net","https://cobalt-alpha.canine.tools",
 "https://api.cobalt.rpkiinval.id","https://download.cloudwaddie.com","https://cobalt-api.lamps-dev.dev",
 "https://eulogy-c.meowing.de","https://melon.clxxped.lol","https://grapefruit.clxxped.lol",
 "https://api.cobalt.tools",
]
def try_cobalt():
    body = json.dumps({"url": YT, "downloadMode": "auto", "videoQuality": "1080"}).encode()
    for base in COBALT:
        log("COBALT", base)
        try:
            raw = fetch(base + "/", timeout=40, data=body,
                        headers={"Accept": "application/json", "Content-Type": "application/json"})
            j = json.loads(raw)
            log(" ", str(j)[:400])
            if j.get("status") in ("tunnel", "redirect") and j.get("url"):
                tmp = "cobalt.tmp.mp4"
                log("  downloading", j["url"][:140])
                download(j["url"], tmp, timeout=180)
                if finish(tmp):
                    return True
            elif j.get("status") == "local-processing":
                log("  local-processing not handled, skipping")
        except urllib.error.HTTPError as e:
            try:
                body = e.read()[:400]
            except Exception:
                body = b""
            log("  HTTP", e.code, body)
        except Exception as e:
            log("  ERR", repr(e)[:300])
    return False

# ---------- Piped ----------
PIPED = [
 "https://pipedapi.kavin.rocks","https://pipedapi-libre.kavin.rocks","https://pipedapi.leptons.xyz",
 "https://pipedapi.nosebs.ru","https://piped-api.privacy.com.de","https://api.piped.yt",
 "https://pipedapi.drgns.space","https://pipedapi.owo.si","https://pipedapi.ducks.party",
 "https://piped-api.codespace.cz","https://pipedapi.reallyaweso.me","https://api.piped.private.coffee",
 "https://pipedapi.darkness.services","https://pipedapi.orangenet.cc","https://pipedapi.tokhmi.xyz",
 "https://pipedapi.moomoo.me","https://pipedapi.syncpundit.io","https://api-piped.mha.fi",
 "https://piped-api.garudalinux.org","https://pipedapi.rivo.lol","https://piped-api.lunar.icu",
 "https://ytapi.dc09.ru","https://pipedapi.colinslegacy.com","https://yapi.vyper.me",
 "https://api.looleh.xyz","https://piped-api.cfe.re","https://pipedapi.r4fo.com",
 "https://pa.mint.lgbt","https://pa.il.ax","https://watchapi.whatever.social",
 "https://api.piped.privacydev.net",
]
def try_piped():
    for base in PIPED:
        log("PIPED", base)
        try:
            j = json.loads(fetch(base + f"/streams/{VID}", timeout=15))
            vs = j.get("videoStreams") or []
            aus = j.get("audioStreams") or []
            log(f"  title={j.get('title')!r} duration={j.get('duration')} video={len(vs)} audio={len(aus)}")
            if not vs:
                continue
            muxed = [v for v in vs if not v.get("videoOnly") and "mp4" in (v.get("mimeType") or "")]
            muxed.sort(key=lambda v: v.get("height") or 0)
            if muxed:
                pick = muxed[-1]
                log("  muxed", pick.get("quality"), pick.get("height"), pick.get("url", "")[:120])
                tmp = "piped.tmp.mp4"
                download(pick["url"], tmp)
                if finish(tmp):
                    return True
                continue
            vids = [v for v in vs if v.get("videoOnly") and "mp4" in (v.get("mimeType") or "")]
            vids = [v for v in vids if (v.get("height") or 0) <= 1080]
            vids.sort(key=lambda v: (v.get("height") or 0, v.get("bitrate") or 0))
            auds = [a for a in aus if "mp4" in (a.get("mimeType") or a.get("format") or "")]
            auds.sort(key=lambda a: a.get("bitrate") or 0)
            if vids and auds:
                log("  adaptive", vids[-1].get("quality"), "+ audio", auds[-1].get("quality"))
                download(vids[-1]["url"], "piped-v.mp4")
                download(auds[-1]["url"], "piped-a.m4a")
                if merge("piped-v.mp4", "piped-a.m4a", "piped-merged.mp4") and finish("piped-merged.mp4"):
                    return True
        except Exception as e:
            log("  ERR", repr(e)[:250])
    return False

# ---------- Invidious ----------
INVIDIOUS = [
 "https://yt.chocolatemoo53.com","https://invidious.tiekoetter.com",
 "https://inv.nadeko.net","https://invidious.nerdvpn.de",
]
def _height(fmt):
    try:
        return int(''.join(c for c in str(fmt.get("qualityLabel") or "") if c.isdigit()) or 0)
    except Exception:
        return 0

def try_invidious():
    for inst in INVIDIOUS:
        log("INVIDIOUS", inst)
        for suffix in ("?local=true", ""):
            apiurl = f"{inst}/api/v1/videos/{VID}{suffix}"
            log(" API", apiurl)
            try:
                j = json.loads(fetch(apiurl, timeout=30))
            except urllib.error.HTTPError as e:
                try: body = e.read()[:300]
                except Exception: body = b""
                log("  HTTP", e.code, body); continue
            except Exception as e:
                log("  ERR", repr(e)[:250]); continue
            log(f"  title={j.get('title')!r} keys={list(j.keys())[:20]}")
            fmts = j.get("formatStreams") or []
            adap = j.get("adaptiveFormats") or []
            log(f"  formatStreams={len(fmts)} adaptiveFormats={len(adap)}")
            for f in list(fmts)+list(adap):
                log("   fmt itag=", f.get("itag"), "type=", f.get("type"), "q=", f.get("qualityLabel") or f.get("quality"), "url=", str(f.get("url"))[:160])
            # muxed formats -> direct download
            done=False
            for f in sorted(fmts, key=_height, reverse=True):
                u=f.get("url")
                if not u: continue
                log("  downloading muxed", f.get("qualityLabel"), u[:140])
                try:
                    download(u, "invidious.tmp.mp4", timeout=180)
                except Exception as e:
                    log("   dl ERR", repr(e)[:250]); continue
                if finish("invidious.tmp.mp4"):
                    return True
                done=True; break
            if done:
                continue
            vids=[f for f in adap if str(f.get("type","")).startswith("video/mp4") and f.get("url")]
            auds=[f for f in adap if str(f.get("type","")).startswith("audio/mp4") and f.get("url")]
            vids=[v for v in vids if _height(v)<=1080] or vids
            vids.sort(key=lambda f:(_height(f), int(f.get("bitrate") or 0)))
            auds.sort(key=lambda f: int(f.get("bitrate") or 0))
            if not (vids and auds):
                log("  no adaptive mp4 pair"); continue
            vpick, apick = vids[-1], auds[-1]
            log("  adaptive pick video itag", vpick.get("itag"), vpick.get("qualityLabel"), "audio itag", apick.get("itag"))
            # A) direct/api urls
            got=False
            try:
                download(vpick["url"], "inv-v.mp4", timeout=180)
                download(apick["url"], "inv-a.m4a", timeout=180)
                got=True
                log("  sizes", os.path.getsize("inv-v.mp4"), os.path.getsize("inv-a.m4a"))
            except Exception as e:
                log("   adaptive dl ERR", repr(e)[:250])
            # B) latest_version proxy per-stream if direct failed/small
            if not got or os.path.getsize("inv-v.mp4")<50000 or os.path.getsize("inv-a.m4a")<10000:
                for label, fmt, dest in (("video", vpick, "inv-v.mp4"), ("audio", apick, "inv-a.m4a")):
                    try:
                        u=f"{inst}/latest_version?id={VID}&itag={fmt.get('itag')}&source=youtube&local=true"
                        log(f"  latest_version {label} itag={fmt.get('itag')}")
                        download(u, dest, timeout=180)
                        log("   size", os.path.getsize(dest))
                    except Exception as e:
                        log("   lv ERR", repr(e)[:250])
            if merge("inv-v.mp4", "inv-a.m4a", "inv-merged.mp4") and finish("inv-merged.mp4"):
                return True
    return False

if __name__ == "__main__":
    for name, fn in [("invidious", try_invidious), ("cobalt", try_cobalt), ("piped", try_piped)]:
        log("=====", name, "=====")
        try:
            if fn():
                sys.exit(0)
        except Exception as e:
            log("method crashed", name, repr(e))
    log("ALL METHODS FAILED")
    sys.exit(1)
