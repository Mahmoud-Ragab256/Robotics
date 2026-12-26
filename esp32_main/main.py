from time import sleep_ms
import sonar_web
from hardware import Car
from link import CameraLink
from navigation import explore

car = Car()
try:
    print("STARTING")
    try:
        sonar_web.start()
    except Exception as error:
        print("SONAR WIFI", error)
    for _ in range(60):
        sonar_web.poll()
        sleep_ms(50)
    print(explore(car, CameraLink()))
except Exception as exc:
    print("FAULT", repr(exc))
finally:
    car.stop()

sonar_web.idle()
