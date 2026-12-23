"""UART detection and AI Thinker ESP32-CAM live preview over a private Wi-Fi AP."""
import network
import select
from machine import UART
from vision import classify, TAGS
import socket
from time import sleep_ms
from camera import Camera, FrameSize, PixelFormat, GrabMode

SSID = "MazeRobot-CAM"
from wifi_config import PASSWORD
TARGETS = {name.encode(): name for name in TAGS}

PAGE = """<!doctype html>
<html lang="ar" dir="rtl"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>كاميرا العربية</title>
<style>
body{background:#10191d;color:white;margin:0 auto;padding:16px;max-width:960px;font:18px Arial}
header{display:flex;align-items:center;justify-content:space-between}
h1{font-size:24px}small{color:#76e8ca}
canvas{height:auto;display:block;width:100%;aspect-ratio:4/3;background:#080d10;border-radius:10px;object-fit:contain}
</style>
<header><h1>كاميرا العربية</h1><small id="state">جاري الاتصال…</small></header>
<canvas id="view" width="320" height="240"></canvas>
<script>
const canvas=document.getElementById('view');
const ctx=canvas.getContext('2d');
const state=document.getElementById('state');
let frames=0, last=0, controller;
const delay=ms=>new Promise(resolve=>setTimeout(resolve,ms));
async function draw(bytes){
  const url=URL.createObjectURL(new Blob([bytes],{type:'image/jpeg'}));
  try{
    const image=new Image();
    image.src=url;
    await image.decode();
    ctx.drawImage(image,0,0);
    last=Date.now();
    state.textContent='مباشر · '+(++frames);
  }finally{URL.revokeObjectURL(url)}
}
async function readStream(response){
  const reader=response.body.getReader();
  let frame=new Uint8Array(100000), size=0, previous=0;
  while(true){
    const {value,done}=await reader.read();
    if(done) throw Error('closed');
    for(const byte of value){
      if(!size && previous===255 && byte===216) frame[size++]=255;
      if(size){
        if(size===frame.length) throw Error('oversize');
        frame[size++]=byte;
        if(previous===255 && byte===217){
          await draw(frame.subarray(0,size));
          size=0;
        }
      }
      previous=byte;
    }
  }
}
async function preview(){
  let single=!window.ReadableStream;
  while(true){
    if(document.hidden){await delay(400);continue}
    controller=new AbortController();
    last=Date.now();
    const timer=setInterval(()=>{
      if(document.hidden || Date.now()-last>3500) controller.abort();
    },300);
    try{
      const response=await fetch(single?'/frame.jpg':'/stream',
        {cache:'no-store',signal:controller.signal});
      if(!response.ok) throw Error('camera');
      if(single) await draw(await response.arrayBuffer());
      else await readStream(response);
    }catch(error){
      state.textContent='إعادة الاتصال…';
      single=true;
      await delay(500);
    }finally{clearInterval(timer)}
  }
}
preview();
</script></html>""".encode()


def respond(client, status, mime, data):
    header = ("HTTP/1.1 %s\r\nContent-Type: %s\r\nContent-Length: %d\r\n"
              "Cache-Control: no-store\r\nConnection: close\r\n\r\n")
    write_all(client, (header % (status, mime, len(data))).encode())
    write_all(client, data)


def write_all(client, data):
    view = memoryview(data)
    while view:
        count = client.write(view)
        if not count:
            raise OSError("Disconnected")
        view = view[count:]


def detect(cam: Camera, target: str) -> bytes:
    votes = []
    try:
        cam.reconfigure(frame_size=FrameSize.QQVGA,
                        pixel_format=PixelFormat.GRAYSCALE, fb_count=1)
        for index in range(5):
            frame = cam.capture()
            try:
                if index >= 2:
                    votes.append(classify(bytes(frame), target))
            finally:
                cam.free_buffer()
    finally:
        cam.reconfigure(frame_size=FrameSize.QVGA,
                        pixel_format=PixelFormat.JPEG, fb_count=2)
    for result in (b"MATCH", b"OFFCENTER"):
        if votes.count(result) >= 2:
            return result
    return b"NONE"


def service_camera(uart, cam):
    if not uart.any():
        return
    line = uart.readline()
    if not line or not line.endswith(b"\n"):
        return
    fields = line.split()
    if len(fields) != 3 or not fields[1].isdigit():
        return
    command, seq, name = fields
    if command == b"PING":
        result = b"READY"
    elif command == b"CHECK" and name in TARGETS:
        try:
            result = detect(cam, TARGETS[name])
        except Exception as error:
            print("Detection error", error)
            result = b"CAPTURE_FAULT"
    else:
        result = b"UNKNOWN_TARGET"
    uart.write(b"RESULT " + seq + b" " + result + b"\n")


def stream(client, cam, uart):
    write_all(client, b"HTTP/1.1 200 OK\r\n"
              b"Content-Type: application/octet-stream\r\n"
              b"Cache-Control: no-store\r\nConnection: close\r\n\r\n")
    while True:
        service_camera(uart, cam)
        frame = cam.capture()
        if not frame:
            return
        try:
            header = b"--frame\r\nContent-Type: image/jpeg\r\nContent-Length: %d\r\n\r\n" % len(frame)
            write_all(client, header)
            write_all(client, frame)
            write_all(client, b"\r\n")
        finally:
            cam.free_buffer()


def handle(client, cam, uart):
    client.settimeout(3)
    request = client.readline().split()
    if len(request) != 3:
        return
    for _ in range(40):
        if client.readline() in (b"\r\n", b"\n", b""):
            break
    if request[1].split(b'?', 1)[0] == b'/stream':
        stream(client, cam, uart)
    elif request[1].split(b'?', 1)[0] == b'/':
        respond(client, "200 OK", "text/html; charset=utf-8", PAGE)
    elif request[1] == b"/frame.jpg":
        frame = cam.capture()
        if not frame:
            respond(client, "503 Busy", "text/plain", b"Camera busy")
            return
        try:
            respond(client, "200 OK", "image/jpeg", frame)
        finally:
            cam.free_buffer()
    else:
        respond(client, "404 Not Found", "text/plain", b"Not found")


def main():
    cam = Camera(frame_size=FrameSize.QVGA, pixel_format=PixelFormat.JPEG,
                 jpeg_quality=60, fb_count=2, grab_mode=GrabMode.LATEST)
    uart = UART(1, 115200, tx=14, rx=13, timeout=30, timeout_char=10)
    ap = network.WLAN(network.WLAN.IF_AP)
    server = socket.socket()
    try:
        ap.active(True)
        ap.config(ssid=SSID, security=network.WLAN.SEC_WPA2, key=PASSWORD)
        sleep_ms(500)
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind(("0.0.0.0", 80))
        server.listen(3)
        poll = select.poll()
        poll.register(server, select.POLLIN)
        print(SSID, "http://%s/" % ap.ifconfig()[0])
        while True:
            service_camera(uart, cam)
            if not poll.poll(30):
                continue
            client, _ = server.accept()
            try:
                handle(client, cam, uart)
            except Exception as error:
                print("Preview:", error)
            finally:
                client.close()
    finally:
        server.close()
        ap.active(False)
        cam.deinit()


if __name__ == "__main__":
    main()
