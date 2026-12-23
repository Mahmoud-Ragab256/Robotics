from time import sleep_ms
import config as c

VECTORS = ((0, 1), (1, 0), (0, -1), (-1, 0))


def pickup(car, camera):
    carrying = False
    try:
        result = camera.check()
    except RuntimeError as error:
        print("CAMERA UNAVAILABLE", error)
        return False
    if result == b"OFFCENTER":
        raise RuntimeError("TARGET_OUTSIDE_GRIP_AXIS")
    if result == b"MATCH":
        steps = 0
        while car.distance() > c.GRIP_CM:
            if (steps + 1) * c.STEP_MS > c.CELL_MS:
                break  # distant marker; approach through ordinary grid travel
            car.drive(1, 1, c.STEP_MS)
            steps += 1
            if camera.check() != b"MATCH":
                raise RuntimeError("TARGET_LOST")
        else:
            car.grip.angle(c.HOLD_ANGLE)
            carrying = True
        for _ in range(steps):
            car.drive(-1, -1, c.STEP_MS)
    return carrying


def retrace(car, incoming, remaining):
    direction = (incoming + 2) % 4
    while remaining:
        remaining -= car.cell(direction, remaining)
        if remaining:
            car.scan_sides()
            print("WAIT RETURN_BLOCKED", remaining)
            sleep_ms(500)


def explore(car, camera):
    # Position, incoming direction, actual drive time, checked directions.
    stack = [(c.START, None, 0, set())]
    visited = {c.START}
    carrying = False
    while stack:
        (x, y), incoming, elapsed, checked = stack[-1]
        if carrying or len(checked) == 4:
            if incoming is None:
                car.face(c.START_HEADING)
                return "TARGET_RETURNED" if carrying else "MAZE_BLOCKED_OR_EXHAUSTED"
            retrace(car, incoming, elapsed)
            stack.pop()
            continue

        heading = car.heading
        front = car.sample()
        order = [heading, (heading + 1) % 4, (heading - 1) % 4, (heading + 2) % 4]
        if (front is None or front <= c.SCAN_CM) and heading not in checked:
            right, left = car.scan_sides()
            if (left or 0) > (right or 0):
                order[1], order[2] = order[2], order[1]
            front = car.sample()
            if front is None:
                if max(right or 0, left or 0) <= c.SCAN_CM:
                    print("WAIT SONAR_NO_ECHO")
                    sleep_ms(500)
                    continue
                # Recheck the side with the chassis facing it before driving.
                checked.add(heading)
            elif front <= c.SCAN_CM:
                print("OBSTACLE", front)
                carrying = pickup(car, camera)
                checked.add(heading)
                if carrying:
                    continue

        for direction in order:
            if direction in checked:
                continue
            dx, dy = VECTORS[direction]
            dest = (x + dx, y + dy)
            if direction != heading:
                car.face(direction)
                break
            if dest in visited or not (0 <= dest[0] < c.WIDTH and 0 <= dest[1] < c.HEIGHT):
                checked.add(direction)
                continue
            moved = car.cell(direction)
            if moved:
                checked.add(direction)
                visited.add(dest)
                stack.append((dest, direction, moved, set()))
                print("CELL", dest, moved)
            break
