from machine import UART
from time import ticks_ms, ticks_diff, sleep_ms
import config as c
import sonar_web


class CameraLink:
    def __init__(self):
        self.port = UART(2, c.BAUD, tx=17, rx=16, timeout=0)
        self.seq = 0

    def check(self):
        self.request(b"PING", 600, 2, (b"READY",))
        return self.request(b"CHECK", 6000, 1, (b"MATCH", b"NONE", b"OFFCENTER"))

    def request(self, command, timeout, attempts, accepted):
        self.seq += 1
        seq = str(self.seq).encode()
        request = command + b" " + seq + b" " + c.TARGET.encode() + b"\n"
        self.port.read()
        for _ in range(attempts):
            self.port.write(request)
            start = ticks_ms()
            buf = b""
            while ticks_diff(ticks_ms(), start) < timeout:
                buf += self.port.read(64) or b""
                while b"\n" in buf:
                    line, buf = buf.split(b"\n", 1)
                    fields = line.split()
                    if len(fields) == 3 and fields[:2] == [b"RESULT", seq]:
                        if fields[2] in accepted:
                            return fields[2]
                        raise RuntimeError("CAM " + repr(fields[2]))
                if len(buf) > 128:
                    buf = b""
                sonar_web.poll()
                sleep_ms(10)
        raise RuntimeError("CAM_TIMEOUT")
