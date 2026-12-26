#!/usr/bin/env python3
"""Private, no-write static storefront preview; never proxies to production."""

import argparse
import hashlib
import json
import re
import secrets
import time
from collections import defaultdict, deque
from functools import partial
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parent.parent
WATCHED = (ROOT / "index.html", ROOT / "assets/css/style.css", ROOT / "assets/js/main.js")
ASSET_REFERENCE = re.compile(
    r'((?:href|src)=["\'](?:\.{1,2}/|/)*assets/(?:css/style\.css|js/main\.js))'
    r'(?:\?[^"\']*)?(?=["\'])'
)
ROBOTS = b"User-agent: *\nDisallow: /\n"
EMPTY_SITEMAP = b'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"></urlset>\n'
FORM_ENDPOINTS = {"/api/newsletter/subscribe", "/api/forms/enquiry", "/api/forms/customization", "/api/coupons/validate", "/api/checkout"}
PUBLIC_FILES = {"/index.html", "/robots.txt", "/sitemap.xml"}
PUBLIC_SUFFIXES = {".html", ".webp", ".png", ".jpg", ".jpeg", ".gif", ".svg", ".ico", ".mp4", ".webm", ".css", ".js", ".json", ".woff", ".woff2"}
RATE_WINDOWS = defaultdict(deque)
LIVE_RELOAD = """<script data-preview-reload nonce="__NONCE__">
(function () {
  var endpoint = '/__preview_version';
  var version = null;
  function check() {
    fetch(endpoint, {cache: 'no-store'}).then(function (response) {
      if (!response.ok) return;
      return response.text();
    }).then(function (next) {
      if (!next) return;
      if (version && version !== next) window.location.reload();
      else version = next;
    }).catch(function () {});
  }
  check();
  window.setInterval(function () { if (!document.hidden) check(); }, 2000);
  window.addEventListener('pageshow', check);
})();
</script>"""


def fingerprint():
    digest = hashlib.sha256()
    for path in WATCHED:
        try:
            digest.update(path.read_bytes())
        except OSError:
            continue
    return digest.hexdigest()[:16]


def public_path(path):
    parts = [part for part in path.split("/") if part]
    if not parts:
        return True
    if any(part.startswith(".") or part.startswith("_") for part in parts):
        return False
    if parts[0] == "assets":
        return len(parts) >= 2 and parts[1] in {"css", "js", "img", "data"} and Path(path).suffix.lower() in PUBLIC_SUFFIXES
    if path in PUBLIC_FILES:
        return True
    if parts[0] in {"data", "scripts", "docs", "deployment", "tests", "node_modules"}:
        return False
    return not Path(path).suffix or Path(path).suffix.lower() == ".html"


class PreviewHandler(SimpleHTTPRequestHandler):
    server_version = "StorefrontPreview"
    sys_version = ""

    def __init__(self, *args, **kwargs):
        self.nonce = secrets.token_urlsafe(24)
        super().__init__(*args, **kwargs)

    def end_headers(self):
        path = urlsplit(self.path).path
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
        self.send_header("X-Robots-Tag", "noindex, nofollow, noarchive")
        self.send_header("Permissions-Policy", "camera=(), microphone=(), geolocation=(), payment=()")
        host = (self.headers.get("Host") or "").split(":", 1)[0].lower()
        forwarded = (self.headers.get("X-Forwarded-Proto") or "").split(",", 1)[0].strip().lower()
        secure = forwarded == "https" or host.endswith(".e2b.app")
        if secure:
            self.send_header("Strict-Transport-Security", "max-age=31536000")
        # Arena embeds the preview. CSP remains the framing authority in that case;
        # X-Frame-Options is still sent for direct requests and the deployment example.
        if not host.endswith(".e2b.app") or self.headers.get("Sec-Fetch-Dest") == "document":
            self.send_header("X-Frame-Options", "SAMEORIGIN")
        csp = [
            "default-src 'self'", "base-uri 'self'", "object-src 'none'",
            "script-src 'self' 'nonce-" + self.nonce + "'", "style-src 'self' 'unsafe-inline'",
            "img-src 'self' data:", "font-src 'self'", "connect-src 'self'",
            "media-src 'self'", "frame-src 'self' https://www.youtube.com https://www.youtube-nocookie.com",
            "frame-ancestors 'self' https://arena.ai https://*.arena.ai https://*.e2b.app",
            "form-action 'self'",
        ]
        if secure:
            csp.append("upgrade-insecure-requests")
        self.send_header("Content-Security-Policy", "; ".join(csp))
        if path.startswith("/api/") or path == "/__preview_version" or path.endswith(("/", ".html", ".css", ".js", ".json")) or not Path(path).suffix:
            self.send_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
            self.send_header("Pragma", "no-cache")
            self.send_header("Expires", "0")
        super().end_headers()

    def send_payload(self, data, content_type, status=HTTPStatus.OK):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        if status == HTTPStatus.NOT_FOUND:
            self.send_header("Cache-Control", "no-store")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def send_json(self, data, status=HTTPStatus.OK):
        self.send_payload(json.dumps(data, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8", status)

    def send_head(self):
        request_path = unquote(urlsplit(self.path).path)
        if request_path == "/__preview_version":
            self.send_payload(fingerprint().encode(), "text/plain; charset=utf-8")
            return None
        if request_path == "/robots.txt":
            self.send_payload(ROBOTS, "text/plain; charset=utf-8")
            return None
        if request_path == "/sitemap.xml":
            self.send_payload(EMPTY_SITEMAP, "application/xml; charset=utf-8")
            return None
        if request_path.startswith("/api/"):
            if request_path == "/api/search/full":
                self.send_payload(b'{"items":[],"total":0,"sandbox":true}', "application/json; charset=utf-8")
            else:
                self.send_json({"ok": False, "sandbox": True, "message": "This preview does not send data or create orders."}, HTTPStatus.SERVICE_UNAVAILABLE)
            return None
        if not public_path(request_path):
            self.send_error(HTTPStatus.NOT_FOUND)
            return None
        local = (ROOT / request_path.lstrip("/")).resolve()
        if not local.is_relative_to(ROOT):
            self.send_error(HTTPStatus.NOT_FOUND)
            return None
        if local.is_dir():
            if not request_path.endswith("/") and request_path:
                self.send_response(HTTPStatus.MOVED_PERMANENTLY)
                query = urlsplit(self.path).query
                self.send_header("Location", request_path + "/" + (("?" + query) if query else ""))
                self.send_header("Content-Length", "0")
                self.end_headers()
                return None
            local = local / "index.html"
        if local.is_file() and local.suffix.lower() == ".html":
            content = local.read_text(encoding="utf-8")
            version = fingerprint()
            content = ASSET_REFERENCE.sub(lambda match: match.group(1) + "?v=" + version, content)
            content = re.sub(r'<meta name="robots" content="[^"]*">', '<meta name="robots" content="noindex, nofollow, noarchive">', content, flags=re.I)
            content = re.sub(r'<script(?=[^>]*\btype=["\']application/(?:ld\+)?json["\'])(?![^>]*\bnonce=)', '<script nonce="' + self.nonce + '"', content, flags=re.I)
            content = re.sub(r'<body(?=[\s>])', '<body data-preview="true"', content, count=1, flags=re.I)
            if "</body>" in content and "data-preview-reload" not in content:
                content = content.replace("</body>", LIVE_RELOAD.replace("__NONCE__", self.nonce) + "\n</body>", 1)
            self.send_payload(content.encode("utf-8"), "text/html; charset=utf-8")
            return None
        if not local.is_file():
            self.send_error(HTTPStatus.NOT_FOUND)
            return None
        return super().send_head()

    def list_directory(self, path):
        self.send_error(HTTPStatus.NOT_FOUND)
        return None

    def do_POST(self):
        path = urlsplit(self.path).path
        if path not in FORM_ENDPOINTS:
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        origin = self.headers.get("Origin")
        if origin:
            host = (self.headers.get("Host") or "").lower()
            if urlsplit(origin).netloc.lower() != host:
                self.send_json({"ok": False, "message": "Cross-origin submissions are not accepted."}, HTTPStatus.FORBIDDEN)
                return
        now = time.monotonic()
        window = RATE_WINDOWS[self.client_address[0]]
        while window and window[0] < now - 60:
            window.popleft()
        if len(window) >= 30:
            self.send_response(HTTPStatus.TOO_MANY_REQUESTS)
            self.send_header("Retry-After", "60")
            self.send_header("Content-Type", "application/json; charset=utf-8")
            payload = b'{"ok":false,"message":"Too many requests. Please try again in a minute."}'
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(payload)
            return
        window.append(now)
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = -1
        if length < 0 or length > 6 * 1024 * 1024:
            self.send_json({"ok": False, "message": "Request exceeds the preview upload limit."}, HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
            return
        # Deliberately discard bodies: the preview never stores or forwards submissions.
        if length:
            self.rfile.read(length)
        self.send_json({"ok": False, "sandbox": True, "message": "This preview does not send data or create orders."}, HTTPStatus.SERVICE_UNAVAILABLE)

    def log_message(self, fmt, *args):
        # Do not log form bodies or personal information; standard request logs are sufficient.
        if self.path.startswith("/api/"):
            return
        super().log_message(fmt, *args)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bind", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    handler = partial(PreviewHandler, directory=str(ROOT))
    with ThreadingHTTPServer((args.bind, args.port), handler) as server:
        print(f"Serving private Asghar Furniture preview at http://{args.bind}:{args.port} (no production API)", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
