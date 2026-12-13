from machine import UART
from time import ticks_ms, ticks_diff, sleep_ms
import config as c


class CameraLink:
    def __init__(self):
        self.port = UART(2, c.BAUD, tx=17, rx=16, timeout=0)
        self.seq = 0

    def check(self):
        self.seq += 1
        seq = str(self.seq).encode()
        request = b"CHECK " + seq + b" " + c.TARGET.encode() + b"\n"
        self.port.read()
        for _ in range(2):
            self.port.write(request)
            start = ticks_ms()
            buf = b""
            while ticks_diff(ticks_ms(), start) < 6000:
                buf += self.port.read(64) or b""
                while b"\n" in buf:
                    line, buf = buf.split(b"\n", 1)
                    fields = line.split()
                    if len(fields) == 3 and fields[:2] == [b"RESULT", seq]:
                        if fields[2] in (b"MATCH", b"NONE", b"OFFCENTER"):
                            return fields[2]
                        raise RuntimeError("CAM " + repr(fields[2]))
                if len(buf) > 128:
                    buf = b""
                sleep_ms(10)
        raise RuntimeError("CAM_TIMEOUT")
