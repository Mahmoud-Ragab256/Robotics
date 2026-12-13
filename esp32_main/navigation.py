import config as c

VECTORS = ((0, 1), (1, 0), (0, -1), (-1, 0))


def explore(car, camera):
    # Each stack frame stores position, next direction and incoming edge.
    stack = [[c.START, 0, None]]
    visited = {c.START}
    carrying = False
    while stack:
        frame = stack[-1]
        (x, y), direction, incoming = frame
        if carrying or direction == 4:
            if incoming is None:
                car.face(c.START_HEADING)
                return "TARGET_RETURNED" if carrying else "MAZE_BLOCKED_OR_EXHAUSTED"
            car.cell((incoming + 2) % 4)
            stack.pop()
            continue

        frame[1] += 1
        dx, dy = VECTORS[direction]
        dest = (x + dx, y + dy)
        # Inspect all four faces, including targets beside perimeter walls.
        clearance = car.scan(direction)
        car.face(direction)
        result = camera.check()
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
            if carrying:
                continue

        if (0 <= dest[0] < c.WIDTH and 0 <= dest[1] < c.HEIGHT
                and dest not in visited and clearance >= c.OPEN_CM):
            car.cell(direction)
            visited.add(dest)
            stack.append([dest, 0, direction])
