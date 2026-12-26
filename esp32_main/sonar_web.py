"""Read-only sonar dashboard. Service HTTP only with motor PWM off."""
import network
import socket
import os
import binascii
from time import ticks_ms, sleep_ms

_server = None
_history = []
_count = 0
_boot = binascii.hexlify(os.urandom(4)).decode()


def password():
    try:
        with open("sonar.key") as f:
            return f.read().strip()
    except OSError:
        key = binascii.hexlify(os.urandom(6)).decode()
        with open("sonar.key", "w") as f:
            f.write(key)
        return key


def start():
    global _server, _ap
    _ap = network.WLAN(network.AP_IF)
    _ap.active(True)
    key = password()
    try:
        _ap.config(essid="Maze-Sonar", authmode=3, password=key)
    except (TypeError, ValueError, OSError):
        _ap.config(ssid="Maze-Sonar", security=3, key=key)
    _ap.ifconfig(("192.168.4.1", "255.255.255.0", "192.168.4.1", "192.168.4.1"))
    sock = socket.socket()
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind(("192.168.4.1", 80))
    sock.listen(3)
    sock.setblocking(False)
    _server = sock
    print("Maze-Sonar http://192.168.4.1")


def record(stamp, angle, phase, pulse, state):
    global _count
    row = "SONAR %d %d %s %d %s" % (stamp, angle, phase, pulse, state)
    print(row)
    if _server is not None:
        _count += 1
        if len(_history) >= 96:
            _history.pop(0)
        _history.append(row)
        poll()


def response(path):
    if path.startswith("/data?"):
        params = path[6:].split("&")
        after = 0
        if "boot=" + _boot in params:
            for pair in params:
                if pair.startswith("after=") and pair[6:].isdigit():
                    after = int(pair[6:])
        size = min(len(_history), max(0, _count - after))
        rows = _history[-size:] if size else []
        body = "%s %d %d\n" % (_boot, _count, ticks_ms())
        return "text/plain", (body + "\n".join(rows)).encode()
    if path == "/":
        with open("sonar.html", "rb") as f:
            return "text/html", f.read()
    return "text/plain", b""


def poll():
    if _server is None:
        return
    try:
        client, _ = _server.accept()
    except OSError:
        return
    try:
        client.settimeout(0.15)
        req = client.recv(1024)
        if not req.startswith(b"GET "):
            return
        kind, body = response(req.split(b" ", 2)[1].decode())
        header = ("HTTP/1.1 200 OK\r\nContent-Type: %s; charset=utf-8\r\n"
                  "Cache-Control: no-store\r\nConnection: close\r\n"
                  "Content-Length: %d\r\n\r\n") % (kind, len(body))
        client.write(header.encode())
        client.write(body)
    except (OSError, ValueError, IndexError):
        pass
    finally:
        client.close()


def idle():
    while _server is not None:
        poll()
        sleep_ms(40)
