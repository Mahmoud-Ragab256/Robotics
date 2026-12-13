# Upright 5x5 tag, dark = 1. Keep the solid outer border and white margin.
TAGS = {"crate": ("11111", "11001", "10101", "10001", "11111")}
W, H = 160, 120
DARK, LIGHT = 75, 155
CENTER_TOL = 14


def classify(frame, name):
    if len(frame) != W * H:
        raise ValueError("expected QQVGA grayscale")
    tag = TAGS[name]
    off_axis = False
    for y in range(2, H - 15, 2):
        row = y * W
        x = 2
        while x < W - 2:
            if frame[row + x] > DARK:
                x += 1
                continue
            left = x
            while x < W and frame[row + x] <= DARK:
                x += 1
            size = x - left
            if not 15 <= size <= 85 or x >= W - 1:
                continue
            # Locate top of the solid upper border from its midpoint.
            middle = left + size // 2
            top = y
            while top and frame[(top - 1) * W + middle] <= DARK:
                top -= 1
            if top < 2 or top + size + 1 >= H:
                continue
            if min(frame[(top-2)*W+middle], frame[(top+size+1)*W+middle],
                   frame[row+left-2], frame[row+x+1]) < LIGHT:
                continue
            valid = True
            for j in range(5):
                base = (top + (2*j+1)*size//10)*W + left
                for i in range(5):
                    value = frame[base + (2*i+1)*size//10]
                    if (value > DARK if tag[j][i] == "1" else value < LIGHT):
                        valid = False
                        break
                if not valid:
                    break
            if valid:
                if abs(middle - W//2) <= CENTER_TOL:
                    return b"MATCH"
                off_axis = True
    return b"OFFCENTER" if off_axis else b"NONE"
