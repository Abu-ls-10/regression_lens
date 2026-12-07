"""Owner-only HTTPS screenshot capture through a public-address-only TLS tunnel.

The browser gets a fresh profile, sandbox and minimal environment. This local
pilot is not a multi-tenant capture service or a container isolation boundary.
"""

import ipaddress
import json
import os
from pathlib import Path
import select
import signal
import socket
from socketserver import StreamRequestHandler, ThreadingTCPServer
import subprocess
import threading
import time
from urllib.parse import urlsplit
from urllib.parse import urlencode
import urllib.request

from .service import ROOT


def validate_url(url):
    try:
        value = urlsplit(url)
        if (
            len(url) > 2048
            or value.scheme != "https"
            or not value.hostname
            or value.username is not None
            or value.password is not None
            or value.port not in (None, 443)
        ):
            raise ValueError()
        value.hostname.encode("idna")
    except (ValueError, UnicodeError):
        raise ValueError(
            "Enter a public HTTPS URL without credentials or a custom port"
        ) from None
    return value.hostname


def public_connection(host):
    try:
        addresses = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    except socket.gaierror:
        # A TLS-verified DNS fallback for owner machines with unavailable system DNS.
        query = urlencode({"name": host.encode("idna").decode("ascii"), "type": "A"})
        request = urllib.request.Request(
            "https://cloudflare-dns.com/dns-query?" + query,
            headers={"Accept": "application/dns-json"},
        )
        with urllib.request.urlopen(request, timeout=8) as response:
            data = json.load(response)
        addresses = [
            (socket.AF_INET, socket.SOCK_STREAM, 0, "", (row["data"], 443))
            for row in data.get("Answer", [])
            if row.get("type") == 1
        ]

    def allowed(address):
        ip = ipaddress.ip_address(address)
        return ip.is_global and not ip.is_multicast and not ip.is_reserved

    if not addresses or any(not allowed(row[4][0]) for row in addresses):
        raise ValueError(
            "Capture cannot connect to local, private or reserved addresses"
        )
    # Connect to the validated IP, not to the hostname again (DNS rebinding).
    for family, kind, protocol, _, address in addresses:
        connection = socket.socket(family, kind, protocol)
        connection.settimeout(8)
        try:
            connection.connect(address)
            return connection
        except OSError:
            connection.close()
    raise ValueError("The public website could not be reached")


class Tunnel(StreamRequestHandler):
    timeout = 10

    def handle(self):
        upstream = None
        try:
            line = self.rfile.readline(4097).decode("ascii").strip().split()
            if len(line) != 3 or line[0] != "CONNECT":
                raise ValueError()
            authority = line[1]
            parsed = urlsplit("https://" + authority)
            if parsed.port != 443 or parsed.path or parsed.query or parsed.fragment:
                raise ValueError()
            host = validate_url("https://" + authority)
            for _ in range(64):
                header = self.rfile.readline(4097)
                if len(header) > 4096:
                    raise ValueError()
                if header == b"\r\n":
                    break
            else:
                raise ValueError()
            upstream = public_connection(host)
            self.connection.sendall(b"HTTP/1.1 200 Connection Established\r\n\r\n")
            deadline = time.monotonic() + 40
            while time.monotonic() < deadline:
                readable, _, _ = select.select([self.connection, upstream], [], [], 0.5)
                for source in readable:
                    data = source.recv(65536)
                    if not data:
                        return
                    target = upstream if source is self.connection else self.connection
                    target.sendall(data)
        except (OSError, ValueError, UnicodeError):
            try:
                self.connection.sendall(
                    b"HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\nConnection: close\r\n\r\n"
                )
            except OSError:
                pass
        finally:
            if upstream:
                upstream.close()


class Proxy(ThreadingTCPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self):
        self.slots = threading.BoundedSemaphore(16)
        super().__init__(("127.0.0.1", 0), Tunnel)

    def process_request(self, request, client_address):
        if not self.slots.acquire(blocking=False):
            request.close()
            return
        super().process_request(request, client_address)

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self.slots.release()


def run_worker(args, env):
    process = subprocess.Popen(
        ["node", str(ROOT / "apps/capture/capture.mjs")],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        env=env,
        start_new_session=os.name != "nt",
    )
    try:
        stdout, _ = process.communicate(json.dumps(args), timeout=45)
    except subprocess.TimeoutExpired:
        # Terminate the owned browser family, not only the Node parent.
        if process.poll() is None:
            if os.name == "nt":
                subprocess.run(
                    ["taskkill", "/PID", str(process.pid), "/T", "/F"],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=5,
                )
            else:
                os.killpg(process.pid, signal.SIGKILL)
        process.communicate(timeout=5)
        raise ValueError(
            "Website capture timed out; the existing screenshot was preserved"
        ) from None
    if process.returncode:
        raise ValueError(
            "Capture failed. Check that the HTTPS page is public and reachable; sign-in and private-network pages are unsupported."
        )
    return json.loads(stdout)


def capture(url, width, height):
    host = validate_url(url)
    if any(
        isinstance(x, bool) or not isinstance(x, (int, float)) or int(x) != x
        for x in (width, height)
    ):
        raise ValueError("Viewport dimensions must be whole numbers")
    width, height = int(width), int(height)
    if (
        min(width, height) < 320
        or max(width, height) > 4096
        or width * height > 2_000_000
    ):
        raise ValueError(
            "Use a viewport of at least 320 × 320 and at most two megapixels"
        )
    # Fail before launching a browser if the initial host is not public.
    connection = public_connection(host)
    connection.close()
    with Proxy() as proxy:
        thread = threading.Thread(target=proxy.serve_forever, daemon=True)
        thread.start()
        try:
            env = {
                key: value
                for key, value in os.environ.items()
                if key.upper()
                in {
                    "PATH",
                    "SYSTEMROOT",
                    "WINDIR",
                    "TEMP",
                    "TMP",
                    "LOCALAPPDATA",
                    "PROGRAMFILES",
                    "PROGRAMFILES(X86)",
                }
            }
            args = dict(
                url=url,
                width=width,
                height=height,
                proxy=f"http://127.0.0.1:{proxy.server_address[1]}",
            )
            return run_worker(args, env)
        finally:
            proxy.shutdown()
            thread.join(timeout=2)
