"""Lampa Torrent Bridge — Windows, Python 3.10+."""
import ipaddress
import os
import re
import secrets
import socket
import subprocess
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

QB = Path(os.environ.get("LTB_QB", r"C:\Program Files\qBittorrent\qbittorrent.exe"))
LAN = [ipaddress.ip_network(n) for n in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")]
PLUGIN = Path(__file__).with_name("plugin.js").read_text(encoding="utf-8-sig")


def allowed(link, parser):
    if re.search(r'[\x00-\x20"\\\x7f]', link):
        return False
    if link.lower().startswith("magnet:?"):
        return bool(re.search(r"[?&]xt=urn:(btih:([0-9a-f]{40}|[a-z2-7]{32})|btmh:1220[0-9a-f]{64})(&|$)", link, re.I))
    url = urlsplit(link)
    return bool(parser and url.scheme in ("https", "http") and url.hostname
                and not url.username and "@" not in url.netloc
                and url.scheme + "://" + url.netloc == parser)


class Handler(BaseHTTPRequestHandler):
    timeout = 10

    def log_message(self, *args):
        pass  # URLs contain the pairing secret.

    def reply(self, status, body=b""):
        self.send_response(status)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Private-Network", "true")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Type", "application/javascript; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def authorized(self, suffix):
        path = self.path.partition("?")[0]
        return (self.headers.get("Host") == self.server.host
                and secrets.compare_digest(path.encode(), (self.server.prefix + suffix).encode()))

    def do_OPTIONS(self):
        self.reply(204)

    def do_GET(self):
        if not self.authorized(".js"):
            return self.reply(403)
        endpoint = "http://" + self.server.host + self.server.prefix + "/add"
        self.reply(200, PLUGIN.replace("__BRIDGE_URL__", endpoint).encode())

    def do_POST(self):
        if not self.authorized("/add"):
            return self.reply(403)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 16384:
                return self.reply(413)
            data = self.rfile.read(size)
            link = data.decode()
            if len(data) != size or not allowed(link, self.server.parser):
                return self.reply(422)
        except ValueError:
            return self.reply(422)
        try:
            subprocess.Popen([str(QB), "--skip-dialog=true", link])
        except OSError:
            return self.reply(503)
        self.reply(202)


def main():
    if not QB.is_file():
        raise SystemExit(f"Укажите путь в LTB_QB. Не найден {QB}")
    addresses = [ip for ip in socket.gethostbyname_ex(socket.gethostname())[2]
                 if any(ipaddress.ip_address(ip) in net for net in LAN)]
    print("Адреса ПК:", ", ".join(addresses))
    ip = os.getenv("LTB_IP") or (addresses[0] if len(addresses) == 1 else input("IPv4 ПК в сети ТВ: ").strip())
    if not any(ipaddress.ip_address(ip) in net for net in LAN):
        raise SystemExit("Нужен локальный IPv4")
    key = Path(os.getenv("LOCALAPPDATA", Path.home())) / "LampaTorrentBridge" / "key"
    key.parent.mkdir(exist_ok=True)
    if not key.exists():
        key.write_text(secrets.token_hex(10))
    token = key.read_text().strip()
    if not re.fullmatch("[0-9a-f]{20}", token):
        raise SystemExit(f"Проверьте файл {key}")
    with ThreadingHTTPServer((ip, 8765), Handler) as server:
        server.host = f"{ip}:8765"
        server.prefix = "/" + token
        server.parser = os.getenv("LTB_PARSER", "").rstrip("/")
        print(f"Личная ссылка для Lampa: http://{server.host}/{token}.js")
        print("Оставьте окно открытым. Остановка — Ctrl+C")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
