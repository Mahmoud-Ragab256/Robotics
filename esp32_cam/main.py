from machine import UART
from time import sleep_ms
from camera import Camera, FrameSize, PixelFormat
from vision import classify, TAGS


def detect(cam, target):
    votes = []
    for i in range(4):
        frame = cam.capture()
        try:
            if i:  # discard the frame queued before this request
                votes.append(classify(frame, target))
        finally:
            cam.free_buffer()
    if votes.count(b"MATCH") >= 2:
        return b"MATCH"
    if votes.count(b"OFFCENTER") >= 2:
        return b"OFFCENTER"
    return b"NONE"


def serve(cam):
    uart = UART(1, 115200, tx=14, rx=13, timeout=0)
    line = bytearray()
    while True:
        for ch in uart.read(64) or b"":
            if ch == 10:
                fields = bytes(line).split()
                line = bytearray()
                if len(fields) != 3 or fields[0] != b"CHECK" or not fields[1].isdigit():
                    continue
                try:
                    name = fields[2].decode()
                    result = detect(cam, name) if name in TAGS else b"UNKNOWN_TARGET"
                except Exception as exc:
                    print("CAPTURE_FAULT", repr(exc))
                    result = b"CAPTURE_FAULT"
                uart.write(b"RESULT " + fields[1] + b" " + result + b"\n")
            elif len(line) < 96:
                line.append(ch)
        sleep_ms(5)


cam = Camera(frame_size=FrameSize.QQVGA, pixel_format=PixelFormat.GRAYSCALE,
             fb_count=1)
try:
    # The camera constructor initializes the sensor.
    sleep_ms(800)
    serve(cam)
finally:
    cam.deinit()
