#!/usr/bin/env python
"""Lekki lokalny serwer/proxy do panelu LaserGRBL (MKS DLC32 / ESP3D).

Dlaczego proxy: ESP3D nie wysyla nagłówków CORS, więc panel HTML otwarty
jako plik lokalny (albo z innego hosta) nie mógłby odczytać odpowiedzi
z /command?plain=... w przeglądarce. Ten skrypt serwuje panel na
http://localhost:8765 i przekazuje zapytania do urządzenia po stronie
serwera (Python), gdzie CORS nie ma zastosowania.

Uzycie:
    python server.py
Potem otworz w przegladarce: http://localhost:8765

IP urzadzenia wpisujesz w polu w panelu (zapamietywane w localStorage) -
nie trzeba restartowac serwera gdy DHCP zmieni adres.
"""
import http.server
import socketserver
import urllib.request
import urllib.parse
import socket
import time
import os

PORT = 8765
HERE = os.path.dirname(os.path.abspath(__file__))

def send_grbl_command(ip, cmd, wait=1.5, connect_timeout=5):
    """Send a plain GRBL command over the RAW data port (8080) and
    collect the response. HTTP /command only understands [ESPxxx]
    meta-commands on this firmware; real GRBL ($$, ?, G1, M4...) must
    go through the raw TCP serial bridge."""
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(connect_timeout)
    s.connect((ip, 8080))
    s.settimeout(wait)
    s.sendall((cmd.rstrip("\n") + "\n").encode())
    data = b""
    try:
        while True:
            chunk = s.recv(4096)
            if not chunk:
                break
            data += chunk
    except socket.timeout:
        pass
    s.close()
    return data.decode(errors="replace")

def send_esp_command(ip, cmd, timeout=8):
    url = f"http://{ip}/command?plain={urllib.parse.quote(cmd)}"
    req = urllib.request.Request(url, headers={"User-Agent": "lasergrbl-panel-proxy"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode(errors="replace")

def fetch_files_api(ip, action, filename, path, timeout=8, target="sd"):
    """List/delete files on the SD card.

    This board reports 'Direct SD' in [ESP800] - confirmed against the
    stock ESP3D WebUI bundle: direct-SD boards use /upload?path=...
    (optionally &action=delete|deletedir&filename=...) for listing and
    deleting, NOT /files?action=... (that endpoint only reports the
    internal SPIFFS flash, always empty/wrong total for this board)."""
    if action == "list" and target == "flash":
        # pamiec wewnetrzna (SPIFFS) - tu lezy index.html.gz
        url = f"http://{ip}/files?path={urllib.parse.quote(path)}"
    elif action == "list":
        url = f"http://{ip}/upload?path={urllib.parse.quote(path)}"
    else:
        url = (f"http://{ip}/upload?path={urllib.parse.quote(path)}"
               f"&action={urllib.parse.quote(action)}&filename={urllib.parse.quote(filename)}")
    req = urllib.request.Request(url, headers={"User-Agent": "lasergrbl-panel-proxy"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()

def build_device_gzip():
    """Gzip index_device.html -> bytes ready to upload as index.html.gz on the ESP3D device."""
    import gzip
    src = os.path.join(HERE, "index_device.html")
    with open(src, "rb") as f:
        data = f.read()
    return gzip.compress(data, compresslevel=9)

class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=HERE, **kwargs)

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/api/upload":
            qs = urllib.parse.parse_qs(parsed.query)
            target_ip = qs.get("ip", [""])[0]
            target = qs.get("target", ["sd"])[0]
            if not target_ip:
                self.send_response(400)
                self.end_headers()
                self.wfile.write(b"missing ip")
                return
            content_length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(content_length)
            content_type = self.headers.get("Content-Type", "")
            # Direct-SD boards (confirmed via [ESP800] "Direct SD" + stock
            # WebUI bundle) take SD-card file uploads at /upload. The
            # WebGui (index.html.gz) self-update targets the internal
            # flash/SPIFFS filesystem instead, at /files, same endpoint
            # that lists index.html.gz/preferences.json/config_default.nc
            # at the SPIFFS root.
            url = f"http://{target_ip}/files" if target == "webui" else f"http://{target_ip}/upload"
            try:
                req = urllib.request.Request(
                    url, data=body, method="POST",
                    headers={"Content-Type": content_type, "User-Agent": "lasergrbl-panel-proxy"},
                )
                with urllib.request.urlopen(req, timeout=20) as r:
                    resp_body = r.read()
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(resp_body)
            except Exception as e:
                self.send_response(502)
                self.send_header("Content-Type", "text/plain; charset=utf-8")
                self.end_headers()
                self.wfile.write(f"proxy error: {e}".encode())
            return
        self.send_response(404)
        self.end_headers()

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/api/command":
            qs = urllib.parse.parse_qs(parsed.query)
            target_ip = qs.get("ip", [""])[0]
            plain = qs.get("plain", [""])[0]
            if not target_ip or not plain:
                self.send_response(400)
                self.end_headers()
                self.wfile.write(b"missing ip or plain")
                return
            try:
                if plain.strip().startswith("["):
                    body = send_esp_command(target_ip, plain)
                else:
                    body = send_grbl_command(target_ip, plain)
                self.send_response(200)
                self.send_header("Content-Type", "text/plain; charset=utf-8")
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(body.encode())
            except Exception as e:
                self.send_response(502)
                self.send_header("Content-Type", "text/plain; charset=utf-8")
                self.end_headers()
                self.wfile.write(f"proxy error: {e}".encode())
            return
        if parsed.path == "/api/generate-build":
            try:
                body = build_device_gzip()
                self.send_response(200)
                self.send_header("Content-Type", "application/gzip")
                self.send_header("Content-Disposition", 'attachment; filename="index.html.gz"')
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(body)
            except Exception as e:
                self.send_response(500)
                self.send_header("Content-Type", "text/plain; charset=utf-8")
                self.end_headers()
                self.wfile.write(f"build error: {e}".encode())
            return
        if parsed.path == "/api/poll":
            # Zapytanie o status ('?') przez HTTP /command - nie otwiera drugiego
            # polaczenia TCP do portu 8080 w trakcie pracy. Prawdziwa odpowiedz
            # GRBL przychodzi przez WebSocket (port 81); tresc HTTP zwykle pusta.
            qs = urllib.parse.parse_qs(parsed.query)
            target_ip = qs.get("ip", [""])[0]
            try:
                body = send_esp_command(target_ip, "?", timeout=3) if target_ip else ""
                self.send_response(200)
            except Exception as e:
                body = ""
                self.send_response(502)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body.encode())
            return
        if parsed.path == "/api/sdfile":
            qs = urllib.parse.parse_qs(parsed.query)
            target_ip = qs.get("ip", [""])[0]
            fpath = qs.get("path", [""])[0]
            if not target_ip or not fpath.startswith("/"):
                self.send_response(400)
                self.end_headers()
                self.wfile.write(b"missing ip/path")
                return
            try:
                url = f"http://{target_ip}/SD" + urllib.parse.quote(fpath)
                req = urllib.request.Request(url, headers={"User-Agent": "lasergrbl-panel-proxy"})
                with urllib.request.urlopen(req, timeout=30) as r:
                    body = r.read()
                self.send_response(200)
                self.send_header("Content-Type", "text/plain; charset=utf-8")
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(body)
            except Exception as e:
                self.send_response(502)
                self.send_header("Content-Type", "text/plain; charset=utf-8")
                self.end_headers()
                self.wfile.write(f"proxy error: {e}".encode())
            return
        if parsed.path == "/api/files":
            qs = urllib.parse.parse_qs(parsed.query)
            target_ip = qs.get("ip", [""])[0]
            action = qs.get("action", ["list"])[0]
            filename = qs.get("filename", ["all"])[0]
            path = qs.get("path", ["/"])[0]
            target = qs.get("target", ["sd"])[0]
            if not target_ip:
                self.send_response(400)
                self.end_headers()
                self.wfile.write(b"missing ip")
                return
            try:
                body = fetch_files_api(target_ip, action, filename, path, target=target)
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(body)
            except Exception as e:
                self.send_response(502)
                self.send_header("Content-Type", "text/plain; charset=utf-8")
                self.end_headers()
                self.wfile.write(f"proxy error: {e}".encode())
            return
        # otherwise serve static files normally (index.html etc.)
        return super().do_GET()

class ThreadingServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True

if __name__ == "__main__":
    with ThreadingServer(("127.0.0.1", PORT), Handler) as httpd:
        print(f"LaserGRBL panel: http://localhost:{PORT}")
        httpd.serve_forever()
