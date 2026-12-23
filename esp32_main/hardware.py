from machine import PWM, Pin, time_pulse_us
from time import sleep_ms, sleep_us, ticks_ms, ticks_diff
import config as c


class Motor:
    def __init__(self, enable, a, b):
        self.enable = PWM(Pin(enable), freq=1000, duty_u16=0)
        self.a = Pin(a, Pin.OUT, value=0)
        self.b = Pin(b, Pin.OUT, value=0)

    def set(self, sign, duty):
        self.enable.duty_u16(0)
        self.a.value(sign > 0)
        self.b.value(sign < 0)
        self.enable.duty_u16(duty if sign else 0)


class Servo:
    def __init__(self, pin):
        self.pwm = PWM(Pin(pin), freq=50, duty_u16=0)

    def angle(self, degrees):
        pulse_us = 1000 + degrees * 1000 // 180
        self.pwm.duty_u16(pulse_us * 65535 // 20000)
        sleep_ms(350)


class Car:
    def __init__(self):
        self.left = Motor(33, 32, 23)
        self.right = Motor(25, 26, 27)
        self.pan = Servo(19)
        self.grip = Servo(18)
        self.trig = Pin(21, Pin.OUT, value=0)
        self.echo = Pin(35, Pin.IN)
        self.heading = c.START_HEADING
        self.pan.angle(c.PAN_FRONT)
        self.grip.angle(c.OPEN_ANGLE)

    def stop(self):
        self.left.set(0, 0)
        self.right.set(0, 0)

    def drive(self, left, right, ms, monitor=False):
        percent = c.TURN_PERCENT if left * right < 0 else c.SPEED_PERCENT
        duty = percent * 65535 // 100
        try:
            self.left.set(left, duty)
            self.right.set(right, duty)
            start = ticks_ms()
            while monitor and ms - ticks_diff(ticks_ms(), start) > 90:
                pulse = self.ping()
                if pulse <= 0:
                    # Stop now and let cell() recheck before resuming.
                    return max(0, ms - ticks_diff(ticks_ms(), start))
                if pulse <= c.STOP_CM * 58:
                    raise RuntimeError("TRAVEL_OBSTRUCTED")
            sleep_ms(max(0, ms - ticks_diff(ticks_ms(), start)))
        finally:
            self.stop()
        sleep_ms(80)
        return 0

    def face(self, direction):
        turns = (direction - self.heading) % 4
        sign = -1 if turns == 3 else 1
        for _ in range(min(turns, 4 - turns)):
            self.drive(sign, -sign, c.TURN_MS)
        self.heading = direction

    def ping(self):
        sleep_ms(62)
        self.trig.on()
        sleep_us(10)
        self.trig.off()
        return time_pulse_us(self.echo, 1, 25000)

    def distance(self):
        while True:
            readings = []
            for _ in range(3):
                us = self.ping()
                if us > 0:
                    readings.append(us / 58)
            if len(readings) >= 2:
                readings.sort()
                return readings[(len(readings)-1)//2]
            self.stop()
            print("WAIT SONAR_NO_ECHO")
            sleep_ms(500)

    def scan(self, direction):
        offset = (direction - self.heading) % 4
        angle = {0: c.PAN_FRONT, 1: c.PAN_RIGHT, 3: c.PAN_LEFT}.get(offset)
        if angle is None:
            self.face(direction)
            angle = c.PAN_FRONT
        self.pan.angle(angle)
        try:
            return self.distance()
        finally:
            if angle != c.PAN_FRONT:
                self.pan.angle(c.PAN_FRONT)

    def cell(self, direction):
        self.face(direction)
        remaining = c.CELL_MS
        while remaining:
            needed = c.STOP_CM + (c.OPEN_CM - c.STOP_CM) * remaining / c.CELL_MS
            if self.distance() < needed:
                self.stop()
                sleep_ms(500)
                continue
            remaining = self.drive(1, 1, remaining, monitor=True)
