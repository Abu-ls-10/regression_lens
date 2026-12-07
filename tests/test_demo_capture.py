import socket
import threading
import io
import json

import pytest

from regression_lens.demo.capture import Proxy, capture, public_connection, validate_url
from regression_lens.demo import capture as module


def test_timeout_terminates_the_owned_browser_family(monkeypatch):
    cleaned = []

    class Process:
        pid = 12345
        attempts = 0

        def poll(self):
            return None

        def communicate(self, *args, **kwargs):
            self.attempts += 1
            if self.attempts == 1:
                raise module.subprocess.TimeoutExpired("node", 45)
            return "", ""

    monkeypatch.setattr(module.subprocess, "Popen", lambda *a, **kw: Process())
    if module.os.name == "nt":
        monkeypatch.setattr(
            module.subprocess, "run", lambda command, **kw: cleaned.append(command)
        )
    else:
        monkeypatch.setattr(
            module.os, "killpg", lambda pid, sig: cleaned.append([pid, sig])
        )
    with pytest.raises(ValueError, match="timed out"):
        module.run_worker({}, {})
    assert cleaned and "12345" in str(cleaned[0])


def test_https_dns_fallback_still_rejects_private_answers(monkeypatch):
    def unavailable(*args, **kwargs):
        raise socket.gaierror()

    monkeypatch.setattr(socket, "getaddrinfo", unavailable)
    monkeypatch.setattr(
        module.urllib.request,
        "urlopen",
        lambda *a, **kw: io.BytesIO(
            json.dumps({"Answer": [{"type": 1, "data": "127.0.0.1"}]}).encode()
        ),
    )
    with pytest.raises(ValueError, match="private or reserved"):
        public_connection("example.com")


@pytest.mark.parametrize(
    "url",
    [
        "http://example.com",
        "file:///etc/passwd",
        "https://user:password@example.com",
        "https://example.com:8443",
        "https://",
        "javascript:alert(1)",
    ],
)
def test_capture_rejects_unsupported_urls(url):
    with pytest.raises(ValueError, match="HTTPS"):
        validate_url(url)


@pytest.mark.parametrize(
    "ip",
    [
        "127.0.0.1",
        "10.0.0.1",
        "169.254.169.254",
        "192.168.1.1",
        "::1",
        "fe80::1",
        "224.0.0.1",
        "0.0.0.0",
    ],
)
def test_capture_rejects_private_dns_results(monkeypatch, ip):
    monkeypatch.setattr(
        socket,
        "getaddrinfo",
        lambda *a, **k: [(socket.AF_INET, socket.SOCK_STREAM, 0, "", (ip, 443))],
    )
    with pytest.raises(ValueError, match="private or reserved"):
        public_connection("example.com")


def test_capture_pins_the_validated_ip_without_a_second_dns_lookup(monkeypatch):
    lookups, connected = [], []

    def resolve(*args, **kwargs):
        lookups.append(args[0])
        return [(socket.AF_INET, socket.SOCK_STREAM, 0, "", ("93.184.215.14", 443))]

    class Connection:
        def settimeout(self, value):
            pass

        def connect(self, address):
            connected.append(address)

    monkeypatch.setattr(socket, "getaddrinfo", resolve)
    monkeypatch.setattr(socket, "socket", lambda *args: Connection())
    public_connection("example.com")
    assert lookups == ["example.com"] and connected == [("93.184.215.14", 443)]


def test_capture_proxy_rejects_private_tunnel_and_plain_http():
    with Proxy() as proxy:
        thread = threading.Thread(target=proxy.serve_forever, daemon=True)
        thread.start()
        try:
            for request in [
                b"CONNECT 127.0.0.1:443 HTTP/1.1\r\n\r\n",
                b"GET http://127.0.0.1/ HTTP/1.1\r\n\r\n",
            ]:
                with socket.create_connection(
                    proxy.server_address, timeout=3
                ) as client:
                    client.sendall(request)
                    assert b"403 Forbidden" in client.recv(4096)
        finally:
            proxy.shutdown()
            thread.join(timeout=2)


@pytest.mark.parametrize("size", [(200, 800), (1920, 2000), (512.5, 800), (True, 800)])
def test_capture_rejects_unbounded_or_invalid_viewports(size):
    with pytest.raises(ValueError, match="Viewport|viewport"):
        capture("https://example.com", *size)


def test_mobile_capture_preserves_the_requested_viewport(monkeypatch):
    class Connection:
        def close(self):
            pass

    monkeypatch.setattr(module, "public_connection", lambda host: Connection())
    monkeypatch.setattr(module, "run_worker", lambda args, env: args)
    result = capture("https://example.com", 390, 844)
    assert (result["width"], result["height"]) == (390, 844)
