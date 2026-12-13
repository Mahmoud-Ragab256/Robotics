# Main controller

Use a classic ESP32-WROOM DevKit with MicroPython 1.27. Copy this folder's five .py files to the board filesystem root. With both boards connected to separate USB serial ports, substitute their actual port names in the commands below. Upload helpers before the startup file.

    mpremote connect COM5 fs cp config.py hardware.py link.py navigation.py main.py :

Run this command inside esp32_main. Boot the camera first, then reset the main board. The car starts after three seconds. Read STARTING, TARGET_RETURNED, MAZE_BLOCKED_OR_EXHAUSTED or FAULT on the main USB console. After a fault reposition the car at the entrance before resetting. Path memory is in RAM.

| Main GPIO | Connection |
|---|---|
| 25, 26, 27 | L298N ENA, IN1, IN2 (left motor on OUT1/2) |
| 33, 32, 23 | ENB, IN3, IN4 (right motor on OUT3/4) |
| 18, 19 | Pan and gripper servo signals respectively |
| 21 | HC-SR04 Trig |
| 34 | Divided Echo. Echo to 10 kOhm to GPIO34, then another 10 kOhm from GPIO34 to ground |
| 17 TX, 16 RX | CAM GPIO13 RX, GPIO14 TX respectively |
| GND | Both boards, servo supply, sonar and driver ground |

Power sonar from regulated 5 V. The equal-resistor divider gives about 2.5 V at GPIO34 from a 5 V echo. [Adafruit HC-SR04 wiring](https://learn.adafruit.com/distance-measurement-ultrasound-hcsr04/connect-the-sensor)

Remove ENA/ENB jumpers for PWM and add 10 kOhm pulldowns on both enable inputs so reset holds the motors off. Use a motor supply rated for both motors and a separate regulated servo rail sized for simultaneous stall current. Supply driver logic according to the specific module's regulator jumper diagram. Avoid paralleling regulator outputs. Supply each ESP32 through its board-rated input. Use 3.3 V UART logic at 115200 8N1.

## Commissioning

1. Start with wheels raised. Verify each wheel drives forward with positive polarity. Swap that motor's leads if reversed. Verify pan right/front/left, and tune OPEN_ANGLE and HOLD_ANGLE within mechanical stops. The gripper must retain the load while powered and leave the sonar beam clear.
2. Use equal-size orthogonal cells with space to pivot in place. Set WIDTH, HEIGHT and START to cover the maze, with positive y pointing north. Begin centered, facing START_HEADING. Boundaries restrict grid travel. Mount sonar and camera facing along the gripper axis. Keep walls within sonar range even down clear aisles. Missing echoes stop the run.
3. On the actual floor, tune SPEED, TURN_MS for a quarter turn and CELL_MS for one center-to-center move using the programmed stop/start pulses. Measure the front distance at an adjacent wall and across an open edge. Set OPEN_CM between them. Tune STOP_CM above the stopping distance of one pulse, but below the expected clearance at a legal cell center. Recheck with the object carried. Timed odometry accumulates slip and assumes stable battery voltage and traction.
4. Place the marked object directly on a grid sightline with a clear straight approach and the marker facing the approaching camera. Set GRIP_CM to the sonar reading where the open jaws surround it. Verify that the sonar sees the object itself and the marker stays visible at that distance. An off-center detection stops the mission for alignment. Pickup is commanded open-loop; TARGET_RETURNED reports completion of the carry sequence without a grip sensor.
5. Test an empty dead end first, then a loop and a marked target. The depth-first search visits each reachable cell once on discovery, backtracks from spent branches, and uses the active stack for the loaded return. The final pose faces the original heading with the gripper holding.
