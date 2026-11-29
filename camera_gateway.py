#!/usr/bin/env python3
"""Bramka kamery dla panelu OctoLaser: RTSP -> MJPEG (przez ffmpeg).

Przegladarka nie odtworzy RTSP, wiec panel (zakladka Kamera) wstawia
<img src="http://<ten host>:8766/camera.mjpg?rtsp=rtsp://...">.

Uruchom:   python camera_gateway.py            (nasluchuje na 0.0.0.0:8766)
Zmienne:   CAM_PORT, CAM_BIND, FFMPEG (sciezka do ffmpeg)

Endpointy:
  /camera.mjpg?rtsp=<url>[&w=640&fps=10]   strumien MJPEG (tylko rtsp://, rtsps://, test://)
  /health                                  "ok"
test://  = wzorzec testowy z ffmpeg (do sprawdzenia calego toru bez kamery).
"""
import http.server
import os
import shutil
import socketserver
import subprocess
import sys
import threading
import time
import urllib.parse

PORT = int(os.environ.get("CAM_PORT", "8766"))
BIND = os.environ.get("CAM_BIND", "0.0.0.0")
FFMPEG = os.environ.get("FFMPEG") or shutil.which("ffmpeg") or "ffmpeg"
BOUNDARY = "ffmpeg"


def build_cmd(url, width, fps):
    vf = f"scale={width}:-2,fps={fps}"
    if url.startswith("test://"):
        src = ["-re", "-f", "lavfi", "-i", "testsrc2=size=640x480:rate=15"]
    else:
        src = ["-rtsp_transport", "tcp", "-timeout", "8000000", "-fflags", "nobuffer", "-flags", "low_delay", "-i", url]
    return [FFMPEG, "-hide_banner", "-loglevel", "error", *src, "-an", "-vf", vf,
            "-q:v", "5", "-f", "mpjpeg", "-boundary_tag", BOUNDARY, "pipe:1"]


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):  # nie loguj URL-i (zawieraja haslo do kamery)
        pass

    def _plain(self, code, text):
        body = text.encode()
        self.send_response(code)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/health":
            return self._plain(200, "ok")
        if parsed.path != "/camera.mjpg":
            return self._plain(404, "not found")
        qs = urllib.parse.parse_qs(parsed.query)
        url = qs.get("rtsp", [""])[0].strip()
        if not url.lower().startswith(("rtsp://", "rtsps://", "test://")):
            return self._plain(400, "podaj adres rtsp://...")
        try:
            width = max(160, min(1920, int(qs.get("w", ["640"])[0])))
            fps = max(1, min(30, int(qs.get("fps", ["10"])[0])))
        except ValueError:
            return self._plain(400, "bad w/fps")
        proc = first = None
        err = []
        for attempt in range(2):  # kamera (yi-hack) przy zimnym starcie czasem odrzuca 1. polaczenie
            try:
                proc = subprocess.Popen(build_cmd(url, width, fps), stdout=subprocess.PIPE,
                                        stderr=subprocess.PIPE, stdin=subprocess.DEVNULL)
            except OSError as e:
                return self._plain(500, f"nie moge uruchomic ffmpeg: {e}")
            # watchdog: jesli kamera nie odda zadnych danych w 20 s, ubij ffmpeg
            got_data = threading.Event()
            threading.Timer(20, lambda p=proc, g=got_data: None if g.is_set() else p.kill()).start()
            first = proc.stdout.read(4096)
            got_data.set()
            if first:
                break
            err = [l for l in proc.stderr.read().decode(errors="replace").strip().splitlines()
                   if l.strip() and "Last message repeated" not in l]
            proc.kill()
            proc.wait()
            if attempt == 0 and not any("401" in l or "Unauthorized" in l for l in err):
                time.sleep(1.5)
                continue
            break
        if not first:
            return self._plain(502, "ffmpeg: " + (err[-1].strip() if err else "brak danych z kamery"))
        try:
            self.send_response(200)
            self.send_header("Content-Type", f"multipart/x-mixed-replace;boundary={BOUNDARY}")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(first)
            while True:
                chunk = proc.stdout.read1(65536)
                if not chunk:
                    break
                self.wfile.write(chunk)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
            pass
        finally:
            proc.kill()
            proc.wait()


class Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


if __name__ == "__main__":
    if not shutil.which(FFMPEG) and not os.path.exists(FFMPEG):
        print("UWAGA: nie znaleziono ffmpeg (ustaw FFMPEG=...)", file=sys.stderr)
    print(f"Bramka kamery: http://{BIND}:{PORT}/camera.mjpg?rtsp=rtsp://...  (ffmpeg: {FFMPEG})")
    Server((BIND, PORT), Handler).serve_forever()
