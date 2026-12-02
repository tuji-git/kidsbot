"""Cartoon animal characters drawn with code (original designs, no copyrighted material).
draw_character() returns a transparent sprite; the animator moves/caches them."""
import math
from functools import lru_cache
from PIL import Image, ImageDraw

SS = 2  # supersampling

SPECIES = {
    "bear":  dict(fur=(176, 112, 66),  belly=(238, 205, 165), inner=(120, 72, 42),  nose=(70, 45, 40),  feet=(150, 95, 55)),
    "bunny": dict(fur=(246, 242, 248), belly=(255, 255, 255), inner=(255, 175, 195), nose=(255, 125, 155), feet=(236, 230, 240)),
    "cat":   dict(fur=(255, 172, 84),  belly=(255, 238, 210), inner=(255, 150, 165), nose=(255, 125, 145), feet=(240, 150, 70)),
    "duck":  dict(fur=(255, 226, 72),  belly=(255, 241, 150), inner=(255, 200, 60),  nose=(255, 150, 40),  feet=(255, 150, 40)),
    "panda": dict(fur=(250, 250, 250), belly=(255, 255, 255), inner=(40, 40, 46),    nose=(40, 40, 46),   feet=(40, 40, 46)),
    "pig":   dict(fur=(255, 178, 194), belly=(255, 205, 214), inner=(240, 135, 155), nose=(236, 120, 145), feet=(240, 150, 170)),
}
INK = (60, 42, 52)
ANCHOR = (1.0, 1.75)  # feet position inside the sprite, in units of u


def _dark(c, k=0.55):
    return tuple(int(v * k) for v in c)


def _rot(px, py, cx, cy, deg):
    a = math.radians(deg)
    dx, dy = px - cx, py - cy
    return cx + dx * math.cos(a) - dy * math.sin(a), cy + dx * math.sin(a) + dy * math.cos(a)


@lru_cache(maxsize=160)
def draw_character(species, u, mouth=0, eyes=0, brow=0, arm_l=8, arm_r=8, tilt=0, look=0, sad=0):
    """u = body unit in pixels. mouth 0-4, eyes 0 open/1 half/2 closed, brow 0 neutral/1 happy/
    2 sad/3 surprised, arm angles 0=down..180=up, tilt degrees, look -1/0/1, sad 0/1.
    Canvas = 2.0u wide x 1.9u tall, feet anchor at (1.0u, 1.75u)."""
    sp = SPECIES[species]
    fur, belly, inner, nose_c, feet_c = sp["fur"], sp["belly"], sp["inner"], sp["nose"], sp["feet"]
    outline = _dark(fur, 0.5) if species != "panda" else (30, 30, 36)
    brow_col = _dark(fur, 0.45) if species != "panda" else (20, 20, 24)
    U = u * SS
    W, H = int(2.0 * U), int(1.9 * U)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    fx, fy = W / 2, 1.75 * U
    lw = max(2, int(0.018 * U))

    def P(x, y):
        return fx + x * U, fy + y * U

    def ell(cx, cy, rx, ry, fill, out=outline, w=lw):
        x, y = P(cx, cy)
        d.ellipse([x - rx * U, y - ry * U, x + rx * U, y + ry * U], fill=fill,
                  outline=out if out else None, width=w if out else 0)

    pivot = (0.0, -0.46)
    C = (0.0, -0.70)

    def HP(hx, hy):  # head-local coords -> pixels, rotated by head tilt around the neck
        wx, wy = C[0] + hx, C[1] + hy
        rx_, ry_ = _rot(wx, wy, pivot[0], pivot[1], tilt)
        return P(rx_, ry_)

    def hell(hx, hy, rx, ry, fill, out=outline, w=lw):
        x, y = HP(hx, hy)
        d.ellipse([x - rx * U, y - ry * U, x + rx * U, y + ry * U], fill=fill,
                  outline=out if out else None, width=w if out else 0)

    def hpoly(pts, fill, out=outline, w=lw):
        pp = [HP(a, b) for a, b in pts]
        d.polygon(pp, fill=fill)
        if out:
            d.line(pp + [pp[0]], fill=out, width=w, joint="curve")

    def hline(pts, fill, width):
        d.line([HP(a, b) for a, b in pts], fill=fill, width=max(1, int(width * U)), joint="curve")

    # ---- tail (behind body)
    if species == "bear":
        ell(0.27, -0.14, 0.085, 0.085, fur)
    elif species == "panda":
        ell(0.27, -0.14, 0.085, 0.085, (40, 40, 46))
    elif species == "bunny":
        ell(0.27, -0.14, 0.11, 0.11, (255, 255, 255))
    elif species == "cat":
        pts = [P((1 - k) ** 2 * 0.22 + 2 * (1 - k) * k * 0.62 + k * k * 0.44, (1 - k) ** 2 * -0.12 + 2 * (1 - k) * k * -0.12 + k * k * -0.52)
               for k in [i / 14 for i in range(15)]]
        d.line(pts, fill=outline, width=int(0.14 * U), joint="curve")
        d.line(pts, fill=fur, width=int(0.10 * U), joint="curve")
    elif species == "duck":
        d.polygon([P(0.18, -0.16), P(0.40, -0.26), P(0.36, -0.10)], fill=fur, outline=outline)
    elif species == "pig":
        pts = [P(0.24, -0.16), P(0.34, -0.22), P(0.30, -0.30), P(0.38, -0.34)]
        d.line(pts, fill=outline, width=int(0.045 * U), joint="curve")

    # ---- feet
    for sx in (-1, 1):
        ell(sx * 0.14, -0.045, 0.115, 0.075, feet_c)

    # ---- body
    ell(0, -0.29, 0.26, 0.27, fur)
    ell(0, -0.27, 0.165, 0.175, belly, out=None)
    if species == "cat":
        for k in (-1, 0, 1):
            for sgn in (-1, 1):
                x0, y0 = P(0.20 * sgn, -0.30 + k * 0.08)
                d.line([(x0, y0), (x0 - sgn * 0.06 * U, y0 + 0.01 * U)], fill=_dark(fur, 0.72), width=int(0.03 * U))

    # ---- arms (in front of body)
    arm_col = (40, 40, 46) if species == "panda" else fur
    arm_out = (20, 20, 24) if species == "panda" else _dark(fur, 0.6)
    for sgn, ang in ((-1, arm_l), (1, arm_r)):
        sx, sy = 0.21 * sgn, -0.40
        a = math.radians(ang)
        ex, ey = sx + sgn * 0.23 * math.sin(a), sy + 0.23 * math.cos(a)
        p0, p1 = P(sx, sy), P(ex, ey)
        wd = int(0.125 * U)
        for col, extra in ((arm_out, lw), (arm_col, 0)):
            d.line([p0, p1], fill=col, width=wd + extra * 2)
            for p in (p0, p1):
                rr = wd / 2 + extra
                d.ellipse([p[0] - rr, p[1] - rr, p[0] + rr, p[1] + rr], fill=col)

    # ---- ears (behind head)
    if species == "bear":
        for sx in (-1, 1):
            hell(sx * 0.22, -0.23, 0.10, 0.10, fur)
            hell(sx * 0.22, -0.23, 0.055, 0.055, inner, out=None)
    elif species == "panda":
        for sx in (-1, 1):
            hell(sx * 0.23, -0.23, 0.10, 0.10, (40, 40, 46), out=(20, 20, 24))
    elif species == "bunny":
        for sx in (-1, 1):
            hell(sx * 0.13, -0.50, 0.085, 0.29, fur)
            hell(sx * 0.13, -0.50, 0.045, 0.22, inner, out=None)
    elif species == "cat":
        for sx in (-1, 1):
            hpoly([(sx * 0.27, -0.12), (sx * 0.12, -0.34), (sx * 0.30, -0.37)], fur)
            hpoly([(sx * 0.24, -0.15), (sx * 0.15, -0.28), (sx * 0.27, -0.30)], inner, out=None)
    elif species == "pig":
        for sx in (-1, 1):
            hpoly([(sx * 0.12, -0.26), (sx * 0.27, -0.33), (sx * 0.31, -0.14)], fur)
            hpoly([(sx * 0.15, -0.25), (sx * 0.25, -0.29), (sx * 0.27, -0.17)], inner, out=None)
    elif species == "duck":
        for a, b in [(-0.05, -0.34), (0.0, -0.38), (0.05, -0.34)]:
            hline([(0, -0.26), (a, b)], outline, 0.05)
            hline([(0, -0.26), (a, b)], fur, 0.03)

    # ---- head
    hell(0, 0, 0.31, 0.29, fur)
    if species == "panda":
        for sx in (-1, 1):
            hell(sx * 0.125, -0.01, 0.095, 0.125, (40, 40, 46), out=None)
    if species == "cat":
        for sx in (-1, 1):
            for k in (-1, 0, 1):
                hline([(sx * 0.27, -0.17 + k * 0.03), (sx * 0.22, -0.13 + k * 0.03)], _dark(fur, 0.72), 0.018)

    # ---- eyes, brows, cheeks
    for sx in (-1, 1):
        ex = sx * 0.125
        if eyes >= 2:
            hline([(ex - 0.06, 0.0), (ex, 0.03), (ex + 0.06, 0.0)],
                  INK if species != "panda" else (255, 255, 255), 0.022)
        else:
            ry = 0.095 if eyes == 0 else 0.055
            hell(ex, -0.01, 0.075, ry, (255, 255, 255), out=None)
            pr = 0.052
            hell(ex + look * 0.022, -0.005 + (0.012 if eyes else 0), pr, min(pr, ry), INK, out=None)
            hx_, hy_ = HP(ex + look * 0.022 + 0.017, -0.025)
            d.ellipse([hx_ - 0.016 * U, hy_ - 0.016 * U, hx_ + 0.016 * U, hy_ + 0.016 * U], fill=(255, 255, 255))
        by = -0.165
        if brow == 1:      # gentle raised arc = friendly
            hline([(ex - 0.055, by + 0.012), (ex - 0.02, by - 0.008), (ex + 0.02, by - 0.008), (ex + 0.055, by + 0.012)], brow_col, 0.015)
        elif brow == 2:    # sad: inner ends up
            hline([(ex - sx * 0.06, by + 0.025), (ex + sx * 0.06, by - 0.025)], brow_col, 0.016)
        elif brow == 3:    # surprised: high arc
            hline([(ex - 0.055, by - 0.005), (ex - 0.02, by - 0.04), (ex + 0.02, by - 0.04), (ex + 0.055, by - 0.005)], brow_col, 0.015)
        hell(sx * 0.215, 0.075, 0.048, 0.034, (255, 150, 165), out=None)

    # ---- muzzle / nose / mouth
    if species == "duck":
        hell(0, 0.095, 0.16, 0.055, (255, 150, 40))
        if mouth > 0:
            hell(0, 0.125 + 0.022 * mouth, 0.135, 0.04 + 0.006 * mouth, (225, 120, 30))
            hell(0, 0.13 + 0.020 * mouth, 0.07, 0.016 * mouth, (200, 70, 80), out=None)
    else:
        if species == "pig":
            hell(0, 0.075, 0.145, 0.105, (255, 150, 172))
            for sx in (-1, 1):
                hell(sx * 0.045, 0.07, 0.022, 0.032, (190, 80, 110), out=None)
        else:
            mz = (255, 255, 255) if species == "panda" else belly
            hell(0, 0.095, 0.145, 0.105, mz, out=outline if species != "bunny" else None)
            hell(0, 0.045, 0.048, 0.034, nose_c, out=None)
        my = 0.13 if species != "pig" else 0.14
        if mouth == 0:
            if sad:
                hline([(-0.05, my + 0.045), (0, my + 0.015), (0.05, my + 0.045)], INK, 0.02)
            else:
                hline([(-0.055, my), (-0.02, my + 0.035), (0.02, my + 0.035), (0.055, my)], INK, 0.02)
            if species == "bunny":
                a, b = HP(-0.025, my + 0.03), HP(0.025, my + 0.075)
                d.rectangle([min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])],
                            fill=(255, 255, 255), outline=outline)
        else:
            rx, ry = 0.05 + 0.012 * mouth, 0.012 + 0.028 * mouth
            hell(0, my + ry * 0.7, rx, ry, (120, 40, 60), out=INK, w=max(1, lw - 1))
            if mouth >= 2:
                hell(0, my + ry * 1.25, rx * 0.65, ry * 0.45, (255, 130, 140), out=None)
    if species == "cat":
        for sx in (-1, 1):
            for dy in (-0.015, 0.02, 0.055):
                hline([(sx * 0.12, 0.10 + dy), (sx * 0.30, 0.08 + dy * 1.6)], (110, 90, 90), 0.01)

    return img.resize((int(2.0 * u), int(1.9 * u)), Image.LANCZOS)
