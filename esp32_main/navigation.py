from time import sleep_ms
import config as c

VECTORS = ((0, 1), (1, 0), (0, -1), (-1, 0))


def pickup(car, camera):
    steps = 0
    carrying = False
    try:
        result = camera.check()
        if result == b"OFFCENTER":
            print("SKIP OFFCENTER")
        while result == b"MATCH":
            if car.distance() <= c.GRIP_CM:
                car.grip.angle(c.HOLD_ANGLE)
                carrying = True
                break
            if (steps + 1) * c.STEP_MS > c.CELL_MS:
                break
            car.drive(1, 1, c.STEP_MS)
            steps += 1
            result = camera.check()
    except RuntimeError as error:
        print("CAMERA UNAVAILABLE", error)
    for _ in range(steps):
        car.drive(-1, -1, c.STEP_MS)
    return carrying


def confirmed_close(car):
    # Keep the wheels stopped and the sensor centered during echo loss.
    return car.distance() <= c.SCAN_CM and car.distance() <= c.SCAN_CM


def retrace(car, incoming, remaining):
    direction = (incoming + 2) % 4
    scanned = False
    while remaining:
        remaining -= car.cell(direction, remaining)
        if remaining:
            if not scanned and confirmed_close(car):
                car.scan_sides()
                scanned = True
            print("WAIT RETURN_BLOCKED", remaining)
            sleep_ms(500)


def available(dest, visited):
    # The entrance may be anywhere along the south edge of the maze.
    x, y = dest
    if dest in visited or not 0 <= y < c.HEIGHT:
        return False
    xs = [pos[0] for pos in visited]
    xs.append(x)
    return max(xs) - min(xs) < c.WIDTH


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
        options = {}
        for direction in range(4):
            dx, dy = VECTORS[direction]
            dest = (x + dx, y + dy)
            if direction not in checked and available(dest, visited):
                options[direction] = dest
            else:
                checked.add(direction)
        if not options:
            continue

        if heading in options and not confirmed_close(car):
            moved = car.cell(heading)
            if moved:
                checked.add(heading)
                dest = options[heading]
                visited.add(dest)
                stack.append((dest, heading, moved, set()))
                print("CELL", dest, moved)
            continue

        # Never infer that an unvisited side is open from the map alone.
        right, left = car.scan_sides()
        if heading in options:
            if not confirmed_close(car):
                continue
            print("OBSTACLE")
            carrying = pickup(car, camera)
            if carrying or not confirmed_close(car):
                continue
            checked.add(heading)

        best = None
        clearance = c.SCAN_CM
        uncertain = False
        for turn, cm in ((1, right), (-1, left)):
            direction = (heading + turn) % 4
            if direction not in options:
                continue
            if cm is None:
                uncertain = True
            elif cm <= c.SCAN_CM:
                checked.add(direction)
            elif cm > clearance:
                best, clearance = direction, cm

        if best is not None:
            print("TURN", heading, best, clearance)
            car.face(best)
        elif uncertain:
            print("WAIT SIDE_ECHO")
            sleep_ms(500)
        elif (heading + 2) % 4 in options:
            # Rear is outside the servo arc. Inspect it before driving.
            car.face((heading + 2) % 4)
