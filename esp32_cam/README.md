# Vision board

Use an AI Thinker ESP32-CAM with OV2640 and PSRAM. Flash the board-specific mpy_cam-v1.27.0-AI_THINKER firmware following the archive instructions. Its camera module provides the board pin defaults, Camera.capture and free_buffer. [Camera firmware releases](https://github.com/cnadler86/micropython-camera-API/releases)

With GPIO0 released after flashing, upload from this directory using the actual adapter port.

    mpremote connect COM6 fs cp vision.py main.py :

Reset in normal boot mode. Use a regulated 5 V supply at the CAM 5V input and 3.3 V logic on the programming adapter. Keep the microSD slot empty. UART0 remains available for programming and diagnostics. UART1 uses GPIO13 RX from main GPIO17 TX and GPIO14 TX to main GPIO16 RX plus common ground.

Print crate.svg at actual size, keep the white margin and mount upright on the pickup face. The default target is the object bearing this tag. Use matte stock and even lighting. The black square must appear approximately frontal, upright, fully visible and 15 to 85 pixels wide in a 160 by 120 frame. Adjust print size, camera focus and mount height for the approach and grip distances. Tune DARK, LIGHT and CENTER_TOL in vision.py with the actual print. A reflective or unmarked object requires a different detector.

For another marked object, register its five-row binary pattern under a single ASCII word in TAGS, use a solid black border and a white center cell in the first interior row, print the matching design, and set TARGET on the main board. Use distinguishable patterns.

The main sends ASCII CHECK followed by a decimal sequence number and target name, separated by spaces and terminated by LF. The camera discards one pending frame and classifies three fresh frames. It replies with RESULT, the same sequence number and MATCH, NONE, OFFCENTER, UNKNOWN_TARGET or CAPTURE_FAULT. For example, CHECK 12 crate can receive RESULT 12 MATCH. Two centered matches confirm a target. The controller retries a timed-out request once while stationary.
