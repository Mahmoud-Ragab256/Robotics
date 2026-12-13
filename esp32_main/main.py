from time import sleep_ms
from hardware import Car
from link import CameraLink
from navigation import explore

car = Car()
try:
    print("STARTING")
    sleep_ms(3000)
    print(explore(car, CameraLink()))
except Exception as exc:
    print("FAULT", repr(exc))
finally:
    car.stop()
