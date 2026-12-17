"""Generated launcher icons — pure Python PNG (zlib/struct), no PIL.

Each generated app gets its own icon: app colour background, a darker
diagonal shade, and a white geometric glyph per template
(tasks/notes/expenses/habits/catalog/booking). Rendered with
supersampling for clean edges at every mipmap density.
"""
import math
import struct
import zlib

DENSITIES = {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}
SS = 3  # supersampling factor


def _hex(color):
    color = color.lstrip("#")
    return tuple(int(color[i:i + 2], 16) for i in (0, 2, 4))


def _shade(rgb, factor):
    return tuple(max(0, min(255, int(c * factor))) for c in rgb)


def _mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


WHITE = (255, 255, 255)


def _in_rounded_rect(x, y, x0, y0, x1, y1, r):
    cx = min(max(x, x0 + r), x1 - r)
    cy = min(max(y, y0 + r), y1 - r)
    return (x - cx) ** 2 + (y - cy) ** 2 <= r * r


def _in_circle(x, y, cx, cy, r):
    return (x - cx) ** 2 + (y - cy) ** 2 <= r * r


def _on_segment(x, y, x0, y0, x1, y1, w):
    dx, dy = x1 - x0, y1 - y0
    length2 = dx * dx + dy * dy or 1.0
    t = max(0.0, min(1.0, ((x - x0) * dx + (y - y0) * dy) / length2))
    px, py = x0 + t * dx, y0 + t * dy
    return (x - px) ** 2 + (y - py) ** 2 <= (w / 2) ** 2


def _check(x, y, cx, cy, s, w):
    return (_on_segment(x, y, cx - 0.55 * s, cy + 0.02 * s, cx - 0.12 * s, cy + 0.45 * s, w)
            or _on_segment(x, y, cx - 0.12 * s, cy + 0.45 * s, cx + 0.6 * s, cy - 0.5 * s, w))


def _glyph(template, x, y, primary):
    """Return glyph colour at normalized point (0..1) or None."""
    # coordinates centred at 0.5,0.5; glyph box roughly 0.24..0.76
    if template == "tasks":
        for i, cy in enumerate((0.34, 0.50, 0.66)):
            if _check(x, y, 0.335, cy, 0.11, 0.045):
                return WHITE
            if _in_rounded_rect(x, y, 0.46, cy - 0.028, 0.74 - i * 0.05, cy + 0.028, 0.028):
                return WHITE
    elif template == "notes":
        if _in_rounded_rect(x, y, 0.30, 0.22, 0.70, 0.78, 0.05):
            if x > 0.585 and y < 0.335 and (x - 0.585) + (0.335 - y) > 0.115:
                return None  # folded corner cut
            for i, cy in enumerate((0.42, 0.54, 0.66)):
                if _in_rounded_rect(x, y, 0.39, cy - 0.024, 0.62 - i * 0.04, cy + 0.024, 0.024):
                    return primary
            return WHITE
    elif template == "expenses":
        if _in_circle(x, y, 0.5, 0.5, 0.27):
            if _in_circle(x, y, 0.5, 0.5, 0.205):
                # coin inner: vertical bar + two arcs approximated by ring segments
                if _on_segment(x, y, 0.5, 0.36, 0.5, 0.64, 0.05):
                    return WHITE
                if _on_segment(x, y, 0.42, 0.43, 0.58, 0.43, 0.045):
                    return WHITE
                if _on_segment(x, y, 0.42, 0.57, 0.58, 0.57, 0.045):
                    return WHITE
                return _mix(WHITE, primary, 0.35)
            return WHITE
    elif template == "habits":
        d = math.hypot(x - 0.5, y - 0.5)
        if 0.205 <= d <= 0.27:
            ang = math.atan2(y - 0.5, x - 0.5)
            if ang < -0.4:  # progress gap at top-right
                return _mix(WHITE, primary, 0.55)
            return WHITE
        if _check(x, y, 0.5, 0.5, 0.24, 0.065):
            return WHITE
    elif template == "catalog":
        for gx in (0.28, 0.535):
            for gy in (0.28, 0.535):
                if _in_rounded_rect(x, y, gx, gy, gx + 0.185, gy + 0.185, 0.04):
                    if _in_circle(x, y, gx + 0.0925, gy + 0.0925, 0.038):
                        return primary
                    return WHITE
    elif template == "booking":
        if _in_rounded_rect(x, y, 0.25, 0.27, 0.75, 0.77, 0.05):
            if y < 0.42:
                if _in_circle(x, y, 0.37, 0.345, 0.032) or _in_circle(x, y, 0.63, 0.345, 0.032):
                    return primary
                return WHITE
            for gx in (0.345, 0.5, 0.655):
                for gy in (0.545, 0.675):
                    if _in_circle(x, y, gx, gy, 0.04):
                        return primary
            return _mix(WHITE, primary, 0.18)
        # calendar hangers
        if _on_segment(x, y, 0.37, 0.20, 0.37, 0.32, 0.05) or _on_segment(x, y, 0.63, 0.20, 0.63, 0.32, 0.05):
            return WHITE
    else:
        if _check(x, y, 0.5, 0.5, 0.34, 0.08):
            return WHITE
    return None


def _pixel(template, primary, x, y):
    # background: primary with a subtle diagonal shade (darker bottom-right)
    t = (x + y) / 2.0
    bg = _mix(_shade(primary, 1.12), _shade(primary, 0.78), t)
    g = _glyph(template, x, y, primary)
    return g if g is not None else bg


def render_png(template, color_hex, size):
    primary = _hex(color_hex)
    raw = bytearray()
    for py in range(size):
        raw.append(0)  # filter: none
        for px in range(size):
            r = g = b = 0
            for sy in range(SS):
                for sx in range(SS):
                    x = (px + (sx + 0.5) / SS) / size
                    y = (py + (sy + 0.5) / SS) / size
                    cr, cg, cb = _pixel(template, primary, x, y)
                    r += cr; g += cg; b += cb
            n = SS * SS
            raw += bytes((r // n, g // n, b // n, 255))
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    ihdr = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)  # RGBA
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))


def icon_pngs(spec):
    """{density_name: png_bytes} for mipmap folders."""
    return {name: render_png(spec["template"], spec["color"], size)
            for name, size in DENSITIES.items()}


def preview_png(spec, size=192):
    return render_png(spec["template"], spec["color"], size)
