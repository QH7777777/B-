import csi
import image
import time
import pyb
import os

# OpenMV Cam H7 Plus, OpenMV IDE
# P4 (UART3 TX) -> STM32 PC11 (USART3 RX)
# P5 (UART3 RX) <- STM32 PC10 (USART3 TX)
# Shared GND is required. The UART signal level is 3.3 V.

TEMPLATE_SIZE = 32
MIN_BLOB_SIDE = 8
ACCEPT_SCORE = 0.84
MIN_SCORE_GAP = 0.08
STABLE_FRAMES = 4
READ_TIMEOUT_MS = 5000
LETTERS = ("A", "B", "C", "D", "E")
TEMPLATE_DIR = "/flash/templates_v2"
REQUIRED_LETTERS = ("A", "B", "C", "D")
EXPECTED_HOLES = {"A": 1, "B": 2, "C": 0, "D": 1, "E": 0}
# Reference ink masks extracted from question Figure 2; rotations -16 to +16 deg.
REFERENCE_MASKS = {
    "A": [
        (0x00000000, 0x00000000, 0x06000000, 0x3f000000, 0x3f800000, 0x3fc00000, 0x3fe00000, 0x3fe00000, 0x3ff80000, 0x3ffc0000, 0x3efe0000, 0x3e3f0000, 0x3f3f0000, 0x3f1fc000, 0x3f0fe000, 0x3f07f000, 0x3f03f800, 0x3f01fc00, 0x3f00fe00, 0x3f0fff00, 0x3fffff80, 0x3fffffc0, 0x3fffcfe0, 0x3ff80ff0, 0x3f0007f8, 0x3f0003f0, 0x3f000000, 0x3f000000, 0x3f000000, 0x3e000000, 0x00000000, 0x00000000),
        (0x00000000, 0x00000000, 0x00300000, 0x01f80000, 0x01fc0000, 0x01fc0000, 0x01fe0000, 0x01ff0000, 0x01ff0000, 0x03ff8000, 0x03efc000, 0x03e7e000, 0x03e7e000, 0x07e3f000, 0x07c3f800, 0x07c1f800, 0x0fc0fc00, 0x0fc0fc00, 0x0fc07f00, 0x0fc03f00, 0x0fffff80, 0x0fffff80, 0x1fffffc0, 0x1fffffe0, 0x1ff007e0, 0x1f8007f0, 0x1f8003f0, 0x3f0001fc, 0x3f000000, 0x3f000000, 0x00000000, 0x00000000),
        (0x00000000, 0x00000000, 0x0007c000, 0x0007c000, 0x000fe000, 0x000fe000, 0x000fe000, 0x001ff000, 0x003ff000, 0x003ff800, 0x003ef800, 0x007efc00, 0x007efc00, 0x007c7c00, 0x00fc7e00, 0x01f83e00, 0x01f83f00, 0x01f83f00, 0x03f01f80, 0x03f01f80, 0x03f01f80, 0x07ffffc0, 0x0fffffc0, 0x0fffffe0, 0x0fffffe0, 0x1fc007f0, 0x1f8003f0, 0x1f8003f0, 0x3f8003f8, 0x3f0001f8, 0x00000000, 0x00000000),
        (0x00000000, 0x00000000, 0x00003800, 0x00003e00, 0x00007e00, 0x0000ff00, 0x0000ff00, 0x0001ff00, 0x0003ff00, 0x0007ff80, 0x0007ff80, 0x000fdf80, 0x000fcf80, 0x001f8f80, 0x003f0fc0, 0x003f0fc0, 0x007e07c0, 0x00fe07c0, 0x01f807e0, 0x01f807e0, 0x03ffffe0, 0x03ffffe0, 0x07fffff0, 0x0ffffff0, 0x0fc01ff0, 0x1fc003f0, 0x3f8003f0, 0x3f0003f8, 0x000001f8, 0x000001f8, 0x00000000, 0x00000000),
        (0x00000000, 0x00000000, 0x00000080, 0x000001f0, 0x000003f8, 0x000007f8, 0x00000ff8, 0x00001ff8, 0x00003ff8, 0x00007ff8, 0x0000fff8, 0x0001f9f8, 0x0003f9f8, 0x0007f1f8, 0x000fe1f8, 0x001fc1f8, 0x003f81f8, 0x007f01f8, 0x00fe01f8, 0x01ffe1f8, 0x03fffff8, 0x07fffff8, 0x0fe7fff8, 0x1fc03ff8, 0x3fc001f8, 0x1f8001f8, 0x000001fc, 0x000001f8, 0x000001f8, 0x000000f8, 0x00000000, 0x00000000),
    ],
    "B": [
        (0x00000000, 0x00000000, 0x00003000, 0x0001f000, 0x003ff800, 0x01fff800, 0x0ffff800, 0x1ffffc00, 0x3fe0fc00, 0x3f007c00, 0x3e007e00, 0x3e007e00, 0x3f003f00, 0x1f003f00, 0x1f80ff00, 0x0fffff80, 0x07ffff80, 0x01ffffc0, 0x00fe0fc0, 0x01f007c0, 0x03f007e0, 0x03e003e0, 0x03f003e0, 0x03f003f0, 0x03f001f0, 0x01f807f8, 0x01fffff8, 0x00fffffc, 0x007fff80, 0x003ff000, 0x00000000, 0x00000000),
        (0x00000000, 0x00000000, 0x00000100, 0x0001ff00, 0x01ffff00, 0x0fffff00, 0x1fffff80, 0x3ffe3f80, 0x3f801f80, 0x3f001f80, 0x3f001fc0, 0x3f001fc0, 0x3f000fc0, 0x3f800fc0, 0x1fe0ffc0, 0x0fffffe0, 0x03ffffe0, 0x00ffffe0, 0x03f807e0, 0x07e007f0, 0x0fc007f0, 0x1fc003f0, 0x0fc003f0, 0x0fc003f0, 0x0fe003f0, 0x0ff003f8, 0x07fffff8, 0x07fffff8, 0x01fffffc, 0x00fffe00, 0x00000000, 0x00000000),
        (0x00000000, 0x00000000, 0x000ffffc, 0x01fffffc, 0x07fffffc, 0x1ffffffc, 0x1ffffffc, 0x3fe003fc, 0x3fc003fc, 0x3f8003fc, 0x3f8003fc, 0x3f8003fc, 0x3fc003fc, 0x1fe003fc, 0x0ffffffc, 0x01fffffc, 0x01fffffc, 0x07fffffc, 0x1ff003fc, 0x3fc003fc, 0x3f8003fc, 0x3f8003fc, 0x3f8003fc, 0x3f8003fc, 0x3f8003fc, 0x3fc003fc, 0x3ffffffc, 0x3ffffffc, 0x0ffffffc, 0x03fffffc, 0x00000000, 0x00000000),
        (0x00000000, 0x00000000, 0x00000000, 0x003ffe00, 0x00fffffc, 0x01fffff8, 0x03fffff8, 0x07f801f8, 0x07e003f0, 0x07e003f0, 0x07e003f0, 0x07e003f0, 0x03e007f0, 0x03f807f0, 0x00ffffe0, 0x007fffe0, 0x03ffffe0, 0x0ffbffe0, 0x1fc00fc0, 0x1f800fc0, 0x3f000fc0, 0x3f000fc0, 0x3f000fc0, 0x3f001f80, 0x3f801f80, 0x3ff81f80, 0x1fffff80, 0x07ffff80, 0x01ffff00, 0x0001ff00, 0x00000000, 0x00000000),
        (0x00000000, 0x00000000, 0x00000000, 0x001ff000, 0x003fff80, 0x007ffffc, 0x00fffff8, 0x00fc1ff8, 0x01f801f0, 0x01f803f0, 0x01f003e0, 0x01f003e0, 0x00f807e0, 0x007e07c0, 0x003fefc0, 0x03ffffc0, 0x0fffff80, 0x0fc1ff80, 0x1f801f00, 0x1f003f00, 0x3f003f00, 0x3f003e00, 0x3f007e00, 0x3f007c00, 0x3fc07c00, 0x1ffefc00, 0x0ffff800, 0x03fff800, 0x001ff800, 0x0001f000, 0x00000000, 0x00000000),
    ],
    "C": [
        (0x00000000, 0x00000000, 0x00050000, 0x00ffe000, 0x03fff000, 0x0ffffc00, 0x1ffffe00, 0x3fe1fe00, 0x3f807f00, 0x3f003f80, 0x3f001f80, 0x3f001fc0, 0x3f001fc0, 0x20000fc0, 0x00000fe0, 0x000007e0, 0x000007f0, 0x000003f0, 0x000003f0, 0x000003f8, 0x000001f8, 0x000001fc, 0x000001fc, 0x00f801fc, 0x03fc03f8, 0x00ff0ff8, 0x00fffff0, 0x007fffe0, 0x001fff80, 0x000ffe00, 0x00000000, 0x00000000),
        (0x00000000, 0x00000000, 0x00068000, 0x00fff000, 0x03fffe00, 0x0fffff00, 0x1fffff80, 0x3fc03fc0, 0x3fc01fc0, 0x3f800fe0, 0x3f800fe0, 0x3f800fe0, 0x00000fe0, 0x000007f0, 0x000007f0, 0x000007f0, 0x000007f0, 0x000003f8, 0x000003f8, 0x000003f8, 0x000003f8, 0x000001f8, 0x03e003fc, 0x07f003f8, 0x07f807f8, 0x03fc0ff8, 0x03fffff0, 0x01ffffe0, 0x007fff80, 0x001ffc00, 0x00000000, 0x00000000),
        (0x00000000, 0x00000000, 0x000fc000, 0x00fffe00, 0x03ffff80, 0x07ffffe0, 0x1ffffff0, 0x1ff01ff0, 0x3fe00ff8, 0x3fc007f8, 0x3f8003f8, 0x000003fc, 0x000003fc, 0x000003fc, 0x000003fc, 0x000003fc, 0x000003fc, 0x000003fc, 0x000003fc, 0x000003fc, 0x000003fc, 0x000003fc, 0x3f8003f8, 0x3fc007f8, 0x3fe007f8, 0x1ff01ff0, 0x1ffffff0, 0x07ffffe0, 0x03ffff80, 0x00fffe00, 0x00000000, 0x00000000),
        (0x00000000, 0x00000000, 0x0003c000, 0x001ffe00, 0x00ffff80, 0x01ffffe0, 0x03fffff0, 0x07f807f8, 0x07f007f8, 0x0ff003f8, 0x006001f8, 0x000001f8, 0x000003f8, 0x000003f8, 0x000003f8, 0x000003f8, 0x000007f0, 0x000007f0, 0x000007f0, 0x000007f0, 0x00000fe0, 0x3f800fe0, 0x3f800fe0, 0x3f801fc0, 0x3fc01fc0, 0x1fe07f80, 0x1fffff80, 0x0fffff00, 0x03fffe00, 0x007ff000, 0x00000000, 0x00000000),
        (0x00000000, 0x00000000, 0x00004000, 0x000ffe00, 0x001fff80, 0x007fffe0, 0x00fffff0, 0x00ff0ff8, 0x01fc03f8, 0x00f801fc, 0x000001fc, 0x000001fc, 0x000001f8, 0x000003f8, 0x000003f0, 0x000003f0, 0x000007f0, 0x000007e0, 0x00000fe0, 0x20000fc0, 0x3f001fc0, 0x3f001fc0, 0x3f001f80, 0x3f003f80, 0x3f807f00, 0x3fe1fe00, 0x1ffffe00, 0x0ffffc00, 0x03fff800, 0x00ffe000, 0x00000000, 0x00000000),
    ],
    "D": [
        (0x00000000, 0x00000000, 0x00001000, 0x0001f000, 0x003ff800, 0x01fff800, 0x07fff800, 0x0ffefc00, 0x1fe07c00, 0x3f807c00, 0x3f007e00, 0x3f003e00, 0x3f003f00, 0x1f003f00, 0x1f001f00, 0x1f801f80, 0x0f800f80, 0x0fc00f80, 0x0fc00fc0, 0x07c007c0, 0x07e007e0, 0x03e007e0, 0x03e003e0, 0x03f003f0, 0x01f001f0, 0x01f807f8, 0x01fffff8, 0x00fffffc, 0x007fffc0, 0x001ff800, 0x00000000, 0x00000000),
        (0x00000000, 0x00000000, 0x00000100, 0x0001ff00, 0x00ffff00, 0x07ffff00, 0x0fffff80, 0x1ffc1f80, 0x3fc01f80, 0x3f801f80, 0x3f001fc0, 0x3f001fc0, 0x3f000fc0, 0x3f800fc0, 0x3f800fc0, 0x1f800fe0, 0x1f8007e0, 0x1f8007e0, 0x1fc007e0, 0x1fc007f0, 0x0fc007f0, 0x0fc003f0, 0x0fc003f0, 0x0fc003f0, 0x07e003f0, 0x07f801f8, 0x07fffff8, 0x01fffff8, 0x00fffffc, 0x003ffe00, 0x00000000, 0x00000000),
        (0x00000000, 0x00000000, 0x0007fffc, 0x00fffffc, 0x07fffffc, 0x0ffffffc, 0x1ffffffc, 0x3fe003fc, 0x3fc003fc, 0x3f8003fc, 0x3f8003fc, 0x3f8003fc, 0x3f8003fc, 0x3f8003fc, 0x3f8003fc, 0x3f8003fc, 0x3f8003fc, 0x3f8003fc, 0x3f8003fc, 0x3f8003fc, 0x3f8003fc, 0x3f8003fc, 0x3f8003fc, 0x3f8003fc, 0x3fc003fc, 0x3fe003fc, 0x1ffffffc, 0x0ffffffc, 0x07fffffc, 0x00fffffc, 0x00000000, 0x00000000),
        (0x00000000, 0x00000000, 0x0007c000, 0x003fffc0, 0x01fffffc, 0x03fffff8, 0x07fffff8, 0x07f001f8, 0x07e003f0, 0x0fc003f0, 0x0fc003f0, 0x0fc003f0, 0x0fc007f0, 0x1fc007f0, 0x1fc007e0, 0x1f8007e0, 0x1f8007e0, 0x1f800fe0, 0x3f800fc0, 0x3f800fc0, 0x3f000fc0, 0x3f001fc0, 0x3f001fc0, 0x3f801f80, 0x3fc01f80, 0x1fff1f80, 0x0fffff80, 0x07ffff00, 0x00ffff00, 0x0001ff00, 0x00000000, 0x00000000),
        (0x00000000, 0x00000000, 0x00028000, 0x001ff800, 0x007fffc0, 0x00fffffc, 0x01fffff8, 0x01f803f8, 0x01f001f0, 0x03f003f0, 0x03e003e0, 0x03e007e0, 0x07e007e0, 0x07c007c0, 0x0fc00fc0, 0x0fc00f80, 0x0f800f80, 0x1f801f80, 0x1f001f00, 0x1f003f00, 0x3f003f00, 0x3f003e00, 0x3f007e00, 0x3f807c00, 0x1fe07c00, 0x0ffffc00, 0x07fff800, 0x01fff800, 0x003ff800, 0x0001f000, 0x00000000, 0x00000000),
    ],
}


# Calibrate these independently after checking the OpenMV IDE preview.
# Coordinates are for QVGA (320 x 240).
VIEW_CONFIG = {
    "TOP": {
        "roi": (0, 0, 320, 240),
        "red_lab": (20, 100, 15, 127, 0, 127),
        "min_pixels": 65,
        "min_area": 90,
    },
    "EYE": {
        "roi": (0, 0, 320, 240),
        "red_lab": (20, 100, 15, 127, 0, 127),
        "min_pixels": 65,
        "min_area": 90,
    },
}

cam = csi.CSI()
cam.reset()
cam.pixformat(csi.RGB565)
cam.framesize(csi.QVGA)
# Indoor starting point. Recalibrate color thresholds after changing these.
cam.contrast(1)
cam.brightness(1)
cam.auto_exposure(True)
cam.auto_gain(True, gain_db_ceiling=24.0)
cam.auto_whitebal(True)
cam.snapshot(time=3000)
print("CAMERA exposure_us=%d gain_db=%.1f" % (cam.exposure_us(), cam.gain_db()))

# The H7 Plus supports OV5640 autofocus modules. Fixed-focus modules may
# reject this request, so keep the preview usable and report manual focus.
try:
    cam.ioctl(csi.IOCTL_TRIGGER_AUTO_FOCUS)
    cam.ioctl(csi.IOCTL_WAIT_ON_AUTO_FOCUS, 5000)
    cam.snapshot(time=500)
    print("AUTOFOCUS_OK")
except Exception:
    print("AUTOFOCUS_UNAVAILABLE: focus the lens/module manually")

uart = pyb.UART(3, 115200, timeout_char=20)
usb_vcp = pyb.USB_VCP()
rx_buffers = {"uart": "", "usb": ""}
rx_dropping = {"uart": False, "usb": False}
view = "TOP"
templates = {}
read_id = None
read_started = 0
stable_letter = None
stable_count = 0
last_sent_letter = None


def send_line(text):
    uart.write(text + "\n")
    print(text)


def receive_line(port, buffer_name):
    # Consume only one line per call, retaining later bytes in the UART buffer.
    while port.any():
        data = port.read(1)
        if not data:
            return None
        value = data[0]
        if value == 10:
            line = rx_buffers[buffer_name].strip()
            rx_buffers[buffer_name] = ""
            dropping = rx_dropping[buffer_name]
            rx_dropping[buffer_name] = False
            if line and not dropping:
                return line
        elif value != 13 and not rx_dropping[buffer_name]:
            if value < 32 or value > 126 or len(rx_buffers[buffer_name]) >= 64:
                rx_buffers[buffer_name] = ""
                rx_dropping[buffer_name] = True
            else:
                rx_buffers[buffer_name] += chr(value)
    return None


def pixel_is_white(pixel):
    if isinstance(pixel, tuple):
        return pixel[0] > 127
    return pixel > 127


def template_path(mode, letter):
    return "%s/%s_%s.bmp" % (TEMPLATE_DIR, mode, letter)


def ensure_template_dir():
    try:
        os.listdir(TEMPLATE_DIR)
    except OSError:
        try:
            os.mkdir(TEMPLATE_DIR)
        except OSError as error:
            print("TEMPLATE_DIR_ERROR", error)


def binary_rows(patch):
    rows = []
    for y in range(32):
        row = 0
        for x in range(32):
            if pixel_is_white(patch.get_pixel((x, y))):
                row |= 1 << x
        rows.append(row)
    return rows


def load_templates():
    global templates
    templates = {letter: list(variants) for letter, variants in REFERENCE_MASKS.items()}
    for letter in LETTERS:
        path = template_path(view, letter)
        try:
            os.stat(path)
            template = image.Image(path, copy_to_fb=False)
            if template.width() == 32 and template.height() == 32:
                templates.setdefault(letter, []).append(binary_rows(template))
        except (OSError, ValueError):
            pass


def normalized_patch(frame, rect):
    crop = frame.copy(roi=rect)
    crop.binary([VIEW_CONFIG[view]["red_lab"]])
    patch = image.Image(32, 32, image.GRAYSCALE)
    patch.clear()
    for y in range(28):
        for x in range(28):
            if pixel_is_white(crop.get_pixel((x * crop.width() // 28, y * crop.height() // 28))):
                patch.set_pixel((x + 2, y + 2), 255)
    return patch


def blob_value(blob, name):
    value = getattr(blob, name)
    return value() if callable(value) else value


def white_surround(frame, rect):
    x, y, w, h = rect
    margin = max(3, min(w, h) // 6)
    if x - margin < 0 or y - margin < 0 or x + w + margin >= frame.width() or y + h + margin >= frame.height():
        return False
    white = [0, 0, 0, 0]
    for i in range(12):
        px = x + i * (w - 1) // 11
        py = y + i * (h - 1) // 11
        points = ((px, y - margin), (px, y + h + margin),
                  (x - margin, py), (x + w + margin, py))
        for side, point in enumerate(points):
            rgb = frame.get_pixel(point)
            low, high = min(rgb), max(rgb)
            if low >= 65 and high - low <= max(30, high * 0.35):
                white[side] += 1
    return min(white) >= 9


def glyph_candidates(frame):
    config = VIEW_CONFIG[view]
    candidates = []
    blobs = frame.find_blobs(
        [config["red_lab"]], roi=config["roi"],
        pixels_threshold=config["min_pixels"], area_threshold=config["min_area"],
        x_stride=1, y_stride=1, merge=False,
    )
    for blob in blobs:
        x, y, w, h = blob_value(blob, "rect")
        ratio = float(w) / h
        density = float(blob_value(blob, "pixels")) / (w * h)
        # Figure 2 glyphs are upright, compact, and surrounded by white margins.
        if w < 10 or h < 18 or w > 160 or h > 170:
            continue
        if ratio < 0.38 or ratio > 1.10 or density < 0.18 or density > 0.80:
            continue
        if white_surround(frame, (x, y, w, h)):
            candidates.append(blob)
    return candidates


def count_bits(value):
    value -= (value >> 1) & 0x55555555
    value = (value & 0x33333333) + ((value >> 2) & 0x33333333)
    value = (value + (value >> 4)) & 0x0F0F0F0F
    return ((value * 0x01010101) >> 24) & 0x3F


def hole_count(rows):
    visited = bytearray(1024)
    holes = 0
    for start in range(1024):
        if visited[start] or (rows[start // 32] & (1 << (start % 32))):
            continue
        stack = [start]
        visited[start] = 1
        size = 0
        border = False
        while stack:
            pixel = stack.pop()
            x, y = pixel % 32, pixel // 32
            size += 1
            if x == 0 or x == 31 or y == 0 or y == 31:
                border = True
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if not 0 <= nx < 32 or not 0 <= ny < 32:
                    continue
                next_pixel = ny * 32 + nx
                if not visited[next_pixel] and not (rows[ny] & (1 << nx)):
                    visited[next_pixel] = 1
                    stack.append(next_pixel)
        if not border and size >= 3:
            holes += 1
    return holes


def ink_score(rows, reference):
    total = sum(count_bits(row) for row in rows) + sum(count_bits(row) for row in reference)
    best = 0
    if total == 0:
        return 0.0
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            overlap = 0
            for y in range(1, 31):
                row = rows[y]
                shifted = row << dx if dx >= 0 else row >> -dx
                overlap += count_bits(shifted & reference[y + dy])
            best = max(best, overlap)
    return 2.0 * best / total


def match_patch(patch):
    rows = binary_rows(patch)
    holes = hole_count(rows)
    ranked = []
    for letter, variants in templates.items():
        if EXPECTED_HOLES[letter] != holes:
            score = 0.0
        else:
            score = max(ink_score(rows, reference) for reference in variants)
        ranked.append((score, letter))
    ranked.sort(reverse=True)
    if not ranked:
        return None, 0.0, 0.0
    score, letter = ranked[0]
    runner_up = ranked[1][0] if len(ranked) > 1 else 0.0
    gap = score - runner_up
    if score < ACCEPT_SCORE or gap < MIN_SCORE_GAP:
        return None, score, gap
    return letter, score, gap


def select_glyph(frame):
    candidates = glyph_candidates(frame)
    # Crowded scenes are ambiguous; never silently truncate to the largest blob.
    if len(candidates) > 6:
        return None, None, None, 0.0, 0.0
    accepted = []
    single = None
    for blob in candidates:
        patch = normalized_patch(frame, blob_value(blob, "rect"))
        letter, score, gap = match_patch(patch)
        single = (blob, patch, letter, score, gap)
        if letter is not None:
            accepted.append(single)
    if len(accepted) == 1:
        return accepted[0]
    if len(accepted) == 0 and len(candidates) == 1:
        return single
    return None, None, None, 0.0, 0.0


def same_target(previous, current):
    if previous is None:
        return False
    ax, ay, aw, ah = previous
    bx, by, bw, bh = current
    overlap = max(0, min(ax + aw, bx + bw) - max(ax, bx)) * max(0, min(ay + ah, by + bh) - max(ay, by))
    return overlap > 0.5 * min(aw * ah, bw * bh)


def handle_command(line, patch, blob):
    global view, read_id, read_started, stable_letter, stable_count
    global last_sent_letter
    parts = line.strip().split(",")
    command = parts[0].upper()
    if command == "PING":
        send_line("READY,%s,%d" % (view, len(templates)))
    elif command == "MODE" and len(parts) == 2:
        next_view = parts[1].upper()
        if next_view not in VIEW_CONFIG:
            send_line("ERROR,BAD_MODE")
            return
        view = next_view
        load_templates()
        read_id = None
        stable_letter = None
        stable_count = 0
        last_sent_letter = None
        send_line("MODEOK,%s" % view)
    elif command == "CAL" and len(parts) == 2:
        letter = parts[1].upper()
        if letter not in LETTERS:
            send_line("ERROR,BAD_LETTER")
        elif blob is None or patch is None:
            send_line("CALFAIL,%s,%s,NO_RED_GLYPH" % (view, letter))
        else:
            ensure_template_dir()
            try:
                patch.save(template_path(view, letter))
                load_templates()
                send_line("CALOK,%s,%s" % (view, letter))
            except OSError:
                send_line("CALFAIL,%s,%s,FLASH_WRITE" % (view, letter))
    elif command == "READ" and len(parts) == 2:
        read_id = parts[1]
        read_started = time.ticks_ms()
        stable_letter = None
        stable_count = 0
        last_sent_letter = None
        if any(letter not in templates for letter in REQUIRED_LETTERS):
            send_line("FAIL,%s,TEMPLATES_MISSING" % read_id)
            read_id = None
    elif command == "STOP":
        read_id = None
        stable_letter = None
        stable_count = 0
        last_sent_letter = None
        send_line("STOPPED")
    else:
        send_line("ERROR,UNKNOWN_COMMAND")


ensure_template_dir()
load_templates()
send_line("READY,%s,%d" % (view, len(templates)))

while True:
    frame = cam.snapshot()
    blob, patch, letter, score, gap = select_glyph(frame)
    rect = blob_value(blob, "rect") if blob is not None else None

    command_line = receive_line(uart, "uart")
    if command_line is None:
        command_line = receive_line(usb_vcp, "usb")
    if command_line:
        try:
            handle_command(command_line, patch, blob)
        except Exception as error:
            send_line("ERROR,COMMAND,%s" % str(error))
        # MODE/READ may change the interpretation of this frame.
        letter = None

    if read_id is not None:
        if letter is not None:
            if letter == stable_letter:
                stable_count += 1
            else:
                stable_letter = letter
                stable_count = 1
            stable_rect = rect
            if stable_count >= STABLE_FRAMES and last_sent_letter is None:
                send_line("RESULT,%s,%s,%d,%d,%d" % (
                    read_id, letter, int(score * 100),
                    blob_value(blob, "cx"), blob_value(blob, "cy")))
                last_sent_letter = letter
                read_id = None
        else:
            stable_letter = None
            stable_count = 0
        if read_id is not None and time.ticks_diff(time.ticks_ms(), read_started) > READ_TIMEOUT_MS:
            send_line("FAIL,%s,NO_CONFIDENT_MATCH" % read_id)
            read_id = None
            stable_letter = None
            stable_count = 0

    if blob is not None:
        frame.draw_rectangle(rect, color=(0, 255, 0), thickness=2)
        frame.draw_cross((blob_value(blob, "cx"), blob_value(blob, "cy")), color=(0, 255, 0))
        label = "%s %.2f" % (letter, score) if letter is not None else "uncertain"
        frame.draw_string((rect[0], max(0, rect[1] - 16)), label, color=(0, 255, 0), scale=1)
    frame.draw_string((2, 2), "%s templates:%d" % (view, len(templates)), color=(255, 255, 0), scale=1)



