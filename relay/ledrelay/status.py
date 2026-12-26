"""Status page (Unraid's WebUI button): what the relay receives and sends, with a live preview
of the frames going to the panel. Also /status (JSON) and /healthz (for the Docker health check)."""
from __future__ import annotations

import json
import logging
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

log = logging.getLogger(__name__)

STALL_SECONDS = 10.0          # /healthz fails if the relay loop hasn't run for this long

PAGE = """<!doctype html>
<html><head><meta charset="utf-8"><title>ledmatrix relay</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
 body { background:#111; color:#ddd; font:14px/1.5 system-ui, sans-serif; margin:2rem; }
 h1 { font-size:1.2rem; color:#fff; margin:0 0 1rem; }
 .wrap { display:flex; gap:2rem; flex-wrap:wrap; align-items:flex-start; }
 img { width:384px; height:384px; image-rendering:pixelated; background:#000;
       border:1px solid #333; }
 table { border-collapse:collapse; } td { padding:.15rem .8rem .15rem 0; vertical-align:top; }
 td:first-child { color:#888; } .on { color:#4c4; } .off { color:#c84; }
</style></head><body>
<h1>ledmatrix relay</h1>
<div class="wrap"><img id="frame" alt="frame sent to the panel"><table id="t"></table></div>
<script>
const rows = [["streaming", s => s.streaming ? "<span class=on>yes</span>" : "<span class=off>no</span>"],
  ["source", s => s.source + (s.source_name ? " &rarr; " + s.source_name : "")],
  ["source frames", s => s.source_connected ? (s.source_size || "") + ", " + s.source_fps + " fps"
                                             : "<span class=off>none</span>"],
  ["to the Pi", s => s.target + " (" + s.panel + ", " + s.fit + ")"],
  ["frame rate", s => s.fps + " fps (cap " + s.max_fps + "; " + s.unchanged_frames + " unchanged frames skipped)"],
  ["frame size", s => s.kb_per_frame + " KB, JPEG quality " + s.jpeg_quality],
  ["bandwidth", s => s.mbps + " Mbit/s (cap " + s.max_mbps + ")"],
  ["uptime", s => s.uptime_s + " s"]];
async function tick() {
  try {
    const s = await (await fetch("status")).json();
    document.getElementById("t").innerHTML =
      rows.map(([k, f]) => "<tr><td>" + k + "</td><td>" + f(s) + "</td></tr>").join("");
  } catch (e) {}
}
setInterval(tick, 1000); tick();
const img = document.getElementById("frame");
setInterval(() => { img.src = "frame.jpg?" + Date.now(); }, 200);
</script></body></html>
"""


def serve(stats, port: int) -> ThreadingHTTPServer:
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            path = self.path.split("?")[0]
            if path == "/":
                self._reply(200, "text/html; charset=utf-8", PAGE.encode())
            elif path == "/status":
                self._reply(200, "application/json", json.dumps(stats.snapshot()).encode())
            elif path == "/frame.jpg":
                with stats.lock:
                    jpeg = stats.last_jpeg
                if jpeg:
                    self._reply(200, "image/jpeg", jpeg)
                else:
                    self._reply(404, "text/plain", b"no frame yet")
            elif path == "/healthz":
                age = stats.snapshot()["loop_age_s"]
                ok = age < STALL_SECONDS
                self._reply(200 if ok else 503, "text/plain",
                            b"ok" if ok else f"relay loop stalled {age} s".encode())
            else:
                self._reply(404, "text/plain", b"not found")

        def _reply(self, code: int, kind: str, body: bytes) -> None:
            self.send_response(code)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):          # keep the container log for the relay itself
            pass

    server = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, name="status", daemon=True).start()
    log.info("status page on http://<this host>:%d/", server.server_address[1])
    return server
