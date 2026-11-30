#!/usr/bin/env python3
"""Build the GitHub Pages version of the game into docs/.

index.html is written as a page body (that is how the claude.ai artifact expects it).
This wraps it in a full HTML document and adds what a phone needs to treat it like an
app: a web app manifest, home-screen icons and a service worker for offline play.

Run from the repository root:  python3 tools/build_pages.py
(icons are made separately by tools/make_icons.js and only need re-making if the art changes)
"""
import json, pathlib, re, hashlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "index.html"
OUT = ROOT / "docs"
NAME = "멍멍이 키우기"

body = SRC.read_text(encoding="utf-8")
version = hashlib.sha1(body.encode("utf-8")).hexdigest()[:10]

head = f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover, user-scalable=no">
<meta name="theme-color" content="#FFE6EE">
<meta name="description" content="강아지를 골라 이름을 짓고, 밥 주고 씻기고 놀아주며 키우는 펫 게임">
<link rel="manifest" href="manifest.webmanifest">
<link rel="icon" type="image/png" href="icon-192.png">
<link rel="apple-touch-icon" href="icon-180.png">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="{NAME}">
<meta name="apple-mobile-web-app-status-bar-style" content="default">
<style>
/* same base reset the artifact viewer gives the page */
:root {{ padding-top: env(safe-area-inset-top, 0px); padding-bottom: env(safe-area-inset-bottom, 0px); }}
body {{ margin: 0; font-size: 14px; font-family: system-ui, -apple-system, sans-serif; }}
img {{ max-width: 100%; }}
[hidden] {{ display: none !important; }}
html {{ -webkit-text-size-adjust: 100%; overscroll-behavior: none; }}
</style>
"""

tail = f"""
<script>
if ("serviceWorker" in navigator) {{
  window.addEventListener("load", function () {{ navigator.serviceWorker.register("sw.js").catch(function () {{}}); }});
}}
</script>
</body>
</html>
"""

# the page's own <title>/<meta>/<link>/<style> can stay where they are: browsers accept them in body,
# but moving the leading <title> into <head> keeps the document tidy.
m = re.match(r"\s*<title>.*?</title>\s*", body, re.S)
title = m.group(0).strip() if m else f"<title>{NAME}</title>"
rest = body[m.end():] if m else body

(OUT).mkdir(exist_ok=True)
(OUT / "index.html").write_text(head + title + "\n</head>\n<body>\n" + rest + tail, encoding="utf-8")

manifest = {
    "name": NAME,
    "short_name": NAME,
    "description": "강아지를 키우는 펫 게임",
    "lang": "ko",
    "start_url": "./",
    "scope": "./",
    "display": "standalone",
    "orientation": "portrait",
    "background_color": "#FFE6EE",
    "theme_color": "#FFE6EE",
    "icons": [
        {"src": "icon-192.png", "sizes": "192x192", "type": "image/png"},
        {"src": "icon-512.png", "sizes": "512x512", "type": "image/png"},
        {"src": "icon-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
    ],
}
(OUT / "manifest.webmanifest").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

sw = f"""// Offline support: keep the game files on the phone. The cache name changes with every build,
// so a new version replaces the old one the next time the game is opened online.
const CACHE = "mungmung-{version}";
const FILES = ["./", "index.html", "manifest.webmanifest", "icon-180.png", "icon-192.png", "icon-512.png"];
self.addEventListener("install", e => {{
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(FILES)).then(() => self.skipWaiting()));
}});
self.addEventListener("activate", e => {{
  e.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(k => k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim()));
}});
self.addEventListener("fetch", e => {{
  const req = e.request;
  if (req.method !== "GET") return;
  // game page: try the network first so updates arrive, fall back to the saved copy offline
  if (req.mode === "navigate") {{
    e.respondWith(fetch(req).then(r => {{ const copy = r.clone(); caches.open(CACHE).then(c => c.put("index.html", copy)); return r; }})
      .catch(() => caches.match("index.html")));
    return;
  }}
  // everything else (icons, fonts): saved copy first, then network (and remember it)
  e.respondWith(caches.match(req).then(hit => hit || fetch(req).then(r => {{
    if (r && (r.ok || r.type === "opaque")) {{ const copy = r.clone(); caches.open(CACHE).then(c => c.put(req, copy)); }}
    return r;
  }}).catch(() => hit)));
}});
"""
(OUT / "sw.js").write_text(sw, encoding="utf-8")
(OUT / ".nojekyll").write_text("", encoding="utf-8")
print("built docs/ version", version)
