"""Animated backgrounds (meadow, forest, beach, night, snow, underwater, room) and small prop sprites."""
import math
import random
from functools import lru_cache
from PIL import Image, ImageDraw, ImageChops

SETTINGS = ["meadow", "forest", "beach", "night", "snow", "underwater", "room"]
TIMES = ["day", "sunset", "night"]
PROPS = ["apple", "star", "heart", "balloon", "ball", "flower", "fish", "cake", "gift", "carrot",
         "banana", "strawberry", "cupcake", "sun", "moon", "butterfly", "toothbrush", "book"]

SKY = {
    "day": ((105, 190, 255), (215, 240, 255)),
    "sunset": ((120, 110, 200), (255, 190, 140)),
    "night": ((18, 22, 66), (70, 70, 130)),
}


def _grad(w, h, top, bot):
    col = Image.new("RGB", (1, h))
    px = col.load()
    for y in range(h):
        t = y / max(1, h - 1)
        px[0, y] = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
    return col.resize((w, h))


def _hill(d, w, y0, amp, color, seed, h_total, freq=1.0):
    rnd = random.Random(seed)
    p1, p2 = rnd.random() * 6, rnd.random() * 6
    pts = [(0, h_total)]
    for x in range(0, w + 8, 8):
        y = y0 + amp * (math.sin(x / w * math.pi * 2 * freq + p1) * 0.6 + math.sin(x / w * math.pi * 5 * freq + p2) * 0.4)
        pts.append((x, y))
    pts.append((w, h_total))
    d.polygon(pts, fill=color)


def _round_tree(d, x, yb, h, leaf, trunk=(120, 80, 50)):
    d.rounded_rectangle([x - h * 0.06, yb - h * 0.45, x + h * 0.06, yb], radius=3, fill=trunk)
    for dx, dy, r in [(0, -0.62, 0.30), (-0.2, -0.48, 0.22), (0.2, -0.48, 0.22)]:
        d.ellipse([x + dx * h - r * h, yb + dy * h - r * h, x + dx * h + r * h, yb + dy * h + r * h], fill=leaf)


def _pine(d, x, yb, h, leaf, snow=False):
    d.rectangle([x - h * 0.04, yb - h * 0.15, x + h * 0.04, yb], fill=(110, 75, 50))
    for i in range(3):
        top = yb - h * (0.95 - i * 0.26)
        bot = yb - h * (0.55 - i * 0.26) + h * 0.12
        wd = h * (0.20 + i * 0.07)
        d.polygon([(x, top), (x - wd, bot), (x + wd, bot)], fill=leaf)
        if snow:
            d.polygon([(x, top), (x - wd * 0.5, top + (bot - top) * 0.5), (x + wd * 0.5, top + (bot - top) * 0.5)],
                      fill=(250, 252, 255))


@lru_cache(maxsize=8)
def cloud_sprite(w):
    s = w / 3.0
    img = Image.new("RGBA", (int(w * 1.0), int(s * 2.05)), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx, cy = img.width / 2, s * 1.1
    for dx, dy, r in [(-0.9, 0.2, 0.55), (-0.35, -0.2, 0.75), (0.35, -0.1, 0.7), (0.9, 0.2, 0.5)]:
        d.ellipse([cx + dx * s - r * s, cy + dy * s - r * s, cx + dx * s + r * s, cy + dy * s + r * s], fill=(255, 255, 255, 235))
    d.rounded_rectangle([cx - 1.4 * s, cy, cx + 1.4 * s, cy + 0.7 * s], radius=int(0.35 * s), fill=(255, 255, 255, 235))
    return img


class Scenery:
    """frame(t) -> background RGB image (WxH); fg(t) -> RGBA foreground strip drawn after characters."""

    def __init__(self, setting, tod, W, H, gy, seed=1):
        self.setting = setting if setting in SETTINGS else "meadow"
        self.tod = tod if tod in TIMES else "day"
        if self.setting == "night":
            self.tod = "night"
        self.W, self.H, self.gy = W, H, int(gy)
        self.K = H if W >= H else int(W * 0.78)   # size unit for decorations
        self.rnd = random.Random(seed)
        self.pan = int(W * 0.10)
        self.BW = W + self.pan
        self.parts = [(self.rnd.random(), self.rnd.random(), self.rnd.random()) for _ in range(60)]
        self._build()

    # ------------------------------------------------------------------ build
    def _build(self):
        W, H, gy, BW = self.W, self.H, self.gy, self.BW
        K = self.K
        top, bot = SKY[self.tod]
        st = self.setting
        if st == "underwater":
            top, bot = (40, 150, 215), (120, 215, 235)
        if st == "snow":
            top, bot = ((190, 215, 245), (235, 245, 255)) if self.tod != "night" else ((30, 40, 90), (100, 110, 170))
        if st == "room":
            top, bot = (255, 226, 190), (255, 238, 215)
            if self.tod == "night":
                top, bot = (90, 80, 140), (130, 115, 175)
        img = _grad(BW, H, top, bot)
        d = ImageDraw.Draw(img)
        night = self.tod == "night"
        dim = 0.55 if night else (0.9 if self.tod == "sunset" else 1.0)

        def c(col):
            return tuple(int(v * dim) for v in col) if not night else (int(col[0] * 0.45), int(col[1] * 0.5), int(col[2] * 0.75))

        if st in ("meadow", "forest", "beach", "night"):
            if self.tod == "day" and st != "forest":
                self._sun(d, int(BW * 0.78), int(H * 0.16), int(K * 0.075))
            elif self.tod == "sunset":
                self._sun(d, int(BW * 0.7), int(gy * 0.78), int(K * 0.09), col=(255, 150, 90))
            elif night:
                self._moon(d, int(BW * 0.75), int(H * 0.16), int(K * 0.07))
        if st == "meadow":
            _hill(d, BW, gy - H * 0.22, H * 0.05, c((150, 210, 130)), 11, H)
            _hill(d, BW, gy - H * 0.10, H * 0.04, c((120, 200, 100)), 12, H)
            for x in (0.1, 0.45, 0.9):
                _round_tree(d, int(BW * x), int(gy - H * 0.08), int(K * 0.30), c((86, 170, 80)))
            d.rectangle([0, gy - 6, BW, H], fill=c((110, 195, 90)))
            self._flowers(d, BW, gy, H, c)
        elif st == "forest":
            d.rectangle([0, 0, BW, H], fill=None)
            img.paste(_grad(BW, H, c((120, 190, 150)), c((200, 235, 190))))
            d = ImageDraw.Draw(img)
            _hill(d, BW, gy - H * 0.18, H * 0.03, c((70, 150, 100)), 21, H)
            for i in range(9):
                _pine(d, int(BW * (0.04 + i * 0.115)), int(gy - H * 0.14), int(K * (0.42 + 0.1 * self.rnd.random())), c((50, 130, 85)))
            _hill(d, BW, gy - H * 0.04, H * 0.03, c((95, 170, 85)), 22, H)
            for x in (0.15, 0.62, 0.88):
                _round_tree(d, int(BW * x), int(gy - H * 0.02), int(K * 0.36), c((60, 150, 80)))
            d.rectangle([0, gy, BW, H], fill=c((105, 175, 80)))
            for i in range(7):  # mushrooms
                mx = int(BW * (0.08 + i * 0.14) + self.rnd.randint(-20, 20))
                my = gy + int(H * 0.04)
                d.rectangle([mx - 4, my, mx + 4, my + 14], fill=(250, 240, 220))
                d.pieslice([mx - 15, my - 14, mx + 15, my + 12], 180, 360, fill=(235, 70, 70))
        elif st == "beach":
            hz = int(gy - H * 0.20)
            d.rectangle([0, hz, BW, gy], fill=c((70, 175, 225)))
            d.rectangle([0, hz, BW, hz + 5], fill=c((150, 215, 240)))
            _hill(d, BW, gy + H * 0.01, H * 0.012, c((245, 222, 165)), 31, H)
            d.rectangle([0, gy + 6, BW, H], fill=c((245, 222, 165)))
            # palm tree
            px = int(BW * 0.12)
            d.line([(px, gy + 10), (px + 18, gy - H * 0.30), (px + 8, gy - H * 0.42)], fill=(140, 95, 60), width=int(H * 0.025))
            tx, ty = px + 8, gy - H * 0.42
            for ang in (-160, -120, -75, -30, 10):
                a = math.radians(ang)
                d.line([(tx, ty), (tx + math.cos(a) * H * 0.18, ty + math.sin(a) * H * 0.10 + H * 0.06)], fill=c((60, 160, 80)), width=int(H * 0.03))
            for i in range(10):  # shells
                sx = int(BW * (0.05 + i * 0.1) + self.rnd.randint(-15, 15))
                sy = gy + int(H * (0.03 + 0.1 * self.rnd.random()))
                d.pieslice([sx - 8, sy - 8, sx + 8, sy + 8], 180, 360, fill=(255, 200, 200))
            self.hz = hz
        elif st == "night":
            for _ in range(70):
                x, y = self.rnd.randint(0, BW), self.rnd.randint(0, int(gy * 0.8))
                d.ellipse([x - 1, y - 1, x + 2, y + 2], fill=(255, 255, 230))
            _hill(d, BW, gy - H * 0.20, H * 0.05, (30, 40, 95), 41, H)
            _hill(d, BW, gy - H * 0.08, H * 0.04, (25, 55, 80), 42, H)
            for x in (0.12, 0.5, 0.86):
                _round_tree(d, int(BW * x), int(gy - H * 0.05), int(K * 0.30), (25, 70, 75), trunk=(60, 45, 50))
            d.rectangle([0, gy - 6, BW, H], fill=(30, 75, 70))
        elif st == "snow":
            for i in range(8):
                _pine(d, int(BW * (0.05 + i * 0.13)), int(gy - H * 0.13), int(K * (0.36 + 0.1 * self.rnd.random())), (60, 120, 100), snow=True)
            _hill(d, BW, gy - H * 0.14, H * 0.03, (232, 240, 252), 51, H)
            _hill(d, BW, gy - H * 0.04, H * 0.03, (245, 249, 255), 52, H)
            d.rectangle([0, gy, BW, H], fill=(248, 251, 255))
        elif st == "underwater":
            for i in range(5):  # light rays
                x = int(BW * (0.1 + i * 0.2))
                ov = Image.new("RGBA", (BW, H), (0, 0, 0, 0))
                ImageDraw.Draw(ov).polygon([(x, 0), (x + 60, 0), (x + 200, H), (x - 100, H)], fill=(255, 255, 255, 28))
                img.paste(ov, (0, 0), ov)
            d = ImageDraw.Draw(img)
            _hill(d, BW, gy + H * 0.02, H * 0.03, (240, 215, 160), 61, H)
            d.rectangle([0, gy + 12, BW, H], fill=(240, 215, 160))
            for i in range(8):  # corals / rocks
                x = int(BW * (0.05 + i * 0.13) + self.rnd.randint(-20, 20))
                y = gy + int(H * 0.02)
                col = self.rnd.choice([(255, 120, 150), (255, 160, 90), (190, 120, 220)])
                for k in range(3):
                    a = math.radians(-90 + (k - 1) * 28)
                    d.line([(x, y), (x + math.cos(a) * H * 0.09, y + math.sin(a) * H * 0.09)], fill=col, width=int(H * 0.018))
        elif st == "room":
            d.rectangle([0, int(gy - H * 0.02), BW, H], fill=(210, 160, 110))  # floor
            for i in range(0, BW, int(W * 0.12)):
                d.line([(i, gy - H * 0.02), (i - 40, H)], fill=(190, 140, 95), width=2)
            d.rectangle([0, int(gy - H * 0.05), BW, int(gy - H * 0.02)], fill=(250, 240, 225))  # skirting
            # window
            wx0, wy0, wx1, wy1 = int(BW * 0.60), int(H * 0.10), int(BW * 0.80), int(H * 0.44)
            win = _grad(wx1 - wx0, wy1 - wy0, *SKY["night" if night else "day"])
            img.paste(win, (wx0, wy0))
            d.rectangle([wx0, wy0, wx1, wy1], outline=(250, 250, 250), width=int(H * 0.012))
            d.line([((wx0 + wx1) // 2, wy0), ((wx0 + wx1) // 2, wy1)], fill=(250, 250, 250), width=int(H * 0.01))
            d.line([(wx0, (wy0 + wy1) // 2), (wx1, (wy0 + wy1) // 2)], fill=(250, 250, 250), width=int(H * 0.01))
            if night:
                self._moon(d, (wx0 + wx1) // 2 + 20, (wy0 + wy1) // 2 - 10, int(H * 0.04))
            else:
                self._sun(d, wx0 + 60, wy0 + 50, int(H * 0.04), rays=False)
            # picture frames + rug
            for x, col in ((0.18, (255, 150, 150)), (0.34, (150, 190, 255))):
                fx0 = int(BW * x)
                d.rectangle([fx0, int(H * 0.14), fx0 + int(W * 0.08), int(H * 0.14) + int(H * 0.16)], fill=col, outline=(120, 80, 50), width=4)
            d.ellipse([int(BW * 0.25), int(gy + H * 0.03), int(BW * 0.75), int(gy + H * 0.16)], fill=(150, 200, 230), outline=(110, 160, 200), width=4)
        if night and st != "night":
            ov = Image.new("RGBA", (BW, H), (20, 25, 80, 70))
            img.paste(ov, (0, 0), ov)
        self.base = img
        # foreground strip (drawn over character feet)
        fgh = int(H * 0.10)
        fg = Image.new("RGBA", (BW, fgh), (0, 0, 0, 0))
        fd = ImageDraw.Draw(fg)
        col = {"meadow": (96, 180, 82), "forest": (88, 160, 70), "beach": (235, 208, 150), "night": (24, 62, 60),
               "snow": (240, 246, 255), "underwater": (225, 198, 140), "room": (190, 140, 95)}[st]
        col = c(col) if st not in ("night",) else col
        _hill(fd, BW, fgh * 0.45, fgh * 0.18, col, 77, fgh)
        if st in ("meadow", "forest", "night"):
            for i in range(0, BW, 14):
                hh = 8 + (i * 7919 % 13)
                fd.polygon([(i, fgh * 0.6), (i + 5, fgh * 0.6 - hh), (i + 10, fgh * 0.6)], fill=col)
        self.fgimg = fg
        self.fg_y = H - fgh
        self.cloud = cloud_sprite(int(W * 0.16))

    def _sun(self, d, x, y, r, col=(255, 214, 60), rays=True):
        if rays:
            for k in range(12):
                a = math.radians(k * 30)
                d.line([(x + math.cos(a) * r * 1.25, y + math.sin(a) * r * 1.25), (x + math.cos(a) * r * 1.7, y + math.sin(a) * r * 1.7)],
                       fill=col, width=max(3, int(r * 0.18)))
        d.ellipse([x - r, y - r, x + r, y + r], fill=col)

    def _moon(self, d, x, y, r):
        d.ellipse([x - r * 1.5, y - r * 1.5, x + r * 1.5, y + r * 1.5], fill=(70, 75, 130))
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 250, 220))
        d.ellipse([x + r * 0.2, y - r * 0.5, x + r * 0.55, y - r * 0.15], fill=(235, 230, 195))
        d.ellipse([x - r * 0.5, y + r * 0.2, x - r * 0.15, y + r * 0.5], fill=(235, 230, 195))

    def _flowers(self, d, BW, gy, H, c):
        for i in range(26):
            x = int(BW * (i / 26 + 0.02 * ((i * 7) % 5)))
            y = gy + int(H * (0.03 + 0.15 * (((i * 37) % 10) / 10)))
            col = [(255, 110, 140), (255, 215, 80), (255, 255, 255), (190, 130, 255)][i % 4]
            d.line([(x, y), (x, y + 12)], fill=(60, 140, 70), width=2)
            for a in range(5):
                ang = math.radians(a * 72)
                d.ellipse([x + math.cos(ang) * 6 - 4, y + math.sin(ang) * 6 - 4, x + math.cos(ang) * 6 + 4, y + math.sin(ang) * 6 + 4], fill=col)
            d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(255, 200, 40))

    # ------------------------------------------------------------------ per frame
    def frame(self, t, progress=0.0, direction=1):
        W, H = self.W, self.H
        ox = int(self.pan * (progress if direction > 0 else 1 - progress))
        f = self.base.crop((ox, 0, ox + W, H))
        d = ImageDraw.Draw(f)
        st, night = self.setting, self.tod == "night"
        # drifting clouds (not underwater / room)
        if st not in ("underwater", "room", "forest") and not night:
            for i in range(3):
                x = (self.parts[i][0] * W + t * (12 + 8 * i)) % (W + 400) - 250
                y = H * (0.04 + 0.075 * i) + math.sin(t * 0.5 + i) * 4
                f.paste(self.cloud, (int(x), int(y)), self.cloud)
        # twinkling stars (night)
        if night and st in ("night",):
            for i in range(25):
                x, y = self.parts[i][0] * W, self.parts[i][1] * self.gy * 0.7
                r = 2 + 2.2 * (0.5 + 0.5 * math.sin(t * 3 + i * 1.7))
                d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 220))
        if st == "beach":
            for k in range(3):
                y0 = self.hz + 12 + k * 14
                pts = [(x, y0 + math.sin(x / 40 + t * 2 + k) * 4) for x in range(0, W + 20, 20)]
                d.line(pts, fill=(200, 235, 250), width=3)
            for i in range(2):  # sea gulls
                x = (self.parts[i + 5][0] * W + t * 40) % (W + 100) - 50
                y = H * 0.18 + i * 40 + math.sin(t * 2 + i) * 6
                fl = math.sin(t * 8 + i) * 6
                d.line([(x - 14, y + fl), (x, y), (x + 14, y + fl)], fill=(255, 255, 255), width=3)
        if st in ("meadow", "forest"):  # butterflies / fireflies
            for i in range(4):
                x = (self.parts[i + 10][0] * W + math.sin(t * 0.7 + i) * 80 + t * 10) % W
                y = self.gy * (0.45 + 0.4 * self.parts[i + 10][1]) + math.sin(t * 1.3 + i * 2) * 20
                if self.tod == "night":
                    d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=(255, 255, 140))
                else:
                    wspan = 7 + 6 * abs(math.sin(t * 14 + i))
                    col = [(255, 130, 160), (255, 200, 60), (160, 140, 255), (255, 150, 70)][i]
                    d.ellipse([x - wspan, y - 5, x, y + 4], fill=col)
                    d.ellipse([x, y - 5, x + wspan, y + 4], fill=col)
        if night and st == "night":
            for i in range(10):
                x = (self.parts[i + 20][0] * W + math.sin(t * 0.8 + i) * 60) % W
                y = self.gy * (0.5 + 0.5 * self.parts[i + 20][1]) + math.sin(t * 1.5 + i) * 14
                r = 3 + math.sin(t * 4 + i) * 1.5
                d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 130))
        if st == "snow":
            for i in range(55):
                x = (self.parts[i % 60][0] * W + math.sin(t + i) * 20) % W
                y = (self.parts[i % 60][1] * H + t * (50 + (i % 5) * 18)) % H
                r = 2 + (i % 3)
                d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255))
        if st == "underwater":
            for i in range(14):  # bubbles
                x = (self.parts[i][0] * W + math.sin(t * 1.5 + i) * 14) % W
                y = H - ((self.parts[i][1] * H + t * (40 + (i % 4) * 15)) % H)
                r = 5 + (i % 4) * 3
                d.ellipse([x - r, y - r, x + r, y + r], outline=(235, 250, 255), width=2)
            for i in range(3):  # fish
                x = (self.parts[i + 30][0] * W + t * (60 + i * 20)) % (W + 200) - 100
                y = H * (0.18 + 0.16 * i) + math.sin(t * 2 + i) * 8
                col = [(255, 150, 70), (255, 230, 90), (255, 110, 150)][i]
                d.ellipse([x - 24, y - 12, x + 24, y + 12], fill=col)
                d.polygon([(x - 22, y), (x - 40, y - 12), (x - 40, y + 12)], fill=col)
                d.ellipse([x + 11, y - 5, x + 17, y + 1], fill=(40, 40, 60))
            for i in range(7):  # swaying seaweed
                bx = int(W * (0.06 + i * 0.15))
                by = self.gy + int(H * 0.05)
                pts = [(bx + math.sin(t * 2 + i + k * 0.6) * (4 + k * 3), by - k * H * 0.025) for k in range(7)]
                d.line(pts, fill=(40, 150, 90), width=int(H * 0.018), joint="curve")
        if st == "room" and not night:
            pass
        return f

    def foreground(self, f, t, progress=0.0, direction=1):
        ox = int(self.pan * 1.6 * (progress if direction > 0 else 1 - progress))
        ox = min(ox, self.fgimg.width - self.W)
        strip = self.fgimg.crop((ox, 0, ox + self.W, self.fgimg.height))
        f.paste(strip, (0, self.fg_y), strip)


# ------------------------------------------------------------------ props
@lru_cache(maxsize=64)
def prop_sprite(kind, size):
    """Small cartoon object, size x size px RGBA."""
    S = 3
    n = size * S
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    o = (80, 50, 60)
    w = max(3, n // 40)
    cx = cy = n / 2
    r = n * 0.38

    def circ(x, y, rr, fill, out=o):
        d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=fill, outline=out, width=w)

    if kind == "apple":
        red, w2 = (235, 60, 60), w
        for grow, col in ((w2, o), (0, red)):      # outline pass, then fill pass -> one clean shape, no inner lines
            for dx in (-0.25, 0.25):
                rr = r * 0.78 + grow
                d.ellipse([cx + dx * r - rr, cy + r * 0.1 - rr, cx + dx * r + rr, cy + r * 0.1 + rr], fill=col)
            d.ellipse([cx - r * 0.5 - grow, cy - r * 0.1 - grow, cx + r * 0.5 + grow, cy + r * 0.9 + grow], fill=col)
        d.line([(cx, cy - r * 0.6), (cx + r * 0.1, cy - r * 1.0)], fill=(110, 70, 40), width=w * 2)
        d.ellipse([cx + r * 0.1, cy - r * 1.05, cx + r * 0.6, cy - r * 0.75], fill=(90, 190, 80), outline=o, width=w)
        d.ellipse([cx - r * 0.55, cy - r * 0.35, cx - r * 0.3, cy - r * 0.05], fill=(255, 150, 150))   # shine
    elif kind == "star":
        pts = [(cx + math.cos(math.radians(-90 + k * 36)) * (r * 1.15 if k % 2 == 0 else r * 0.5),
                cy + math.sin(math.radians(-90 + k * 36)) * (r * 1.15 if k % 2 == 0 else r * 0.5)) for k in range(10)]
        d.polygon(pts, fill=(255, 214, 50), outline=o)
        d.line(pts + [pts[0]], fill=o, width=w, joint="curve")
    elif kind == "heart":
        circ(cx - r * 0.45, cy - r * 0.2, r * 0.58, (255, 90, 130), out=None); circ(cx + r * 0.45, cy - r * 0.2, r * 0.58, (255, 90, 130), out=None)
        d.polygon([(cx - r * 1.0, cy - r * 0.05), (cx + r * 1.0, cy - r * 0.05), (cx, cy + r * 1.0)], fill=(255, 90, 130))
    elif kind == "balloon":
        d.ellipse([cx - r * 0.75, cy - r * 1.1, cx + r * 0.75, cy + r * 0.55], fill=(255, 80, 110), outline=o, width=w)
        d.polygon([(cx - 8, cy + r * 0.55), (cx + 8, cy + r * 0.55), (cx, cy + r * 0.7)], fill=(255, 80, 110), outline=o)
        d.line([(cx, cy + r * 0.7), (cx - 10, cy + r * 1.1), (cx + 8, cy + r * 1.3)], fill=o, width=w // 2 + 1)
        d.ellipse([cx - r * 0.45, cy - r * 0.85, cx - r * 0.2, cy - r * 0.55], fill=(255, 200, 215))
    elif kind == "ball":
        circ(cx, cy, r, (80, 160, 255))
        d.pieslice([cx - r, cy - r, cx + r, cy + r], 200, 250, fill=(255, 220, 70))
        d.pieslice([cx - r, cy - r, cx + r, cy + r], 20, 70, fill=(255, 110, 110))
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=o, width=w)
    elif kind == "flower":
        for k in range(6):
            a = math.radians(k * 60)
            circ(cx + math.cos(a) * r * 0.6, cy + math.sin(a) * r * 0.6, r * 0.38, (255, 130, 180))
        circ(cx, cy, r * 0.34, (255, 214, 70))
    elif kind == "fish":
        d.polygon([(cx - r * 0.7, cy), (cx - r * 1.2, cy - r * 0.5), (cx - r * 1.2, cy + r * 0.5)], fill=(255, 150, 60), outline=o)
        d.ellipse([cx - r * 0.95, cy - r * 0.6, cx + r * 0.95, cy + r * 0.6], fill=(255, 170, 70), outline=o, width=w)
        circ(cx + r * 0.5, cy - r * 0.15, r * 0.16, (255, 255, 255)); circ(cx + r * 0.55, cy - r * 0.15, r * 0.07, o, out=None)
    elif kind == "cake":
        d.rounded_rectangle([cx - r, cy, cx + r, cy + r * 0.9], radius=w * 2, fill=(250, 200, 150), outline=o, width=w)
        d.rounded_rectangle([cx - r, cy - r * 0.15, cx + r, cy + r * 0.35], radius=w * 3, fill=(255, 150, 190), outline=o, width=w)
        for dx in (-0.5, 0, 0.5):
            d.rectangle([cx + dx * r - w, cy - r * 0.7, cx + dx * r + w, cy - r * 0.15], fill=(120, 190, 255), outline=o)
            d.ellipse([cx + dx * r - w * 1.5, cy - r * 0.95, cx + dx * r + w * 1.5, cy - r * 0.7], fill=(255, 200, 60))
    elif kind == "gift":
        d.rectangle([cx - r * 0.9, cy - r * 0.2, cx + r * 0.9, cy + r * 0.9], fill=(120, 160, 255), outline=o, width=w)
        d.rectangle([cx - r * 1.0, cy - r * 0.5, cx + r * 1.0, cy - r * 0.15], fill=(90, 130, 235), outline=o, width=w)
        d.rectangle([cx - r * 0.12, cy - r * 0.5, cx + r * 0.12, cy + r * 0.9], fill=(255, 215, 80))
        circ(cx - r * 0.3, cy - r * 0.7, r * 0.28, (255, 215, 80)); circ(cx + r * 0.3, cy - r * 0.7, r * 0.28, (255, 215, 80))
    elif kind == "carrot":
        d.polygon([(cx - r * 0.5, cy - r * 0.5), (cx + r * 0.5, cy - r * 0.5), (cx, cy + r * 1.1)], fill=(255, 150, 50), outline=o)
        d.line([(cx - r * 0.5, cy - r * 0.5), (cx, cy + r * 1.1), (cx + r * 0.5, cy - r * 0.5), (cx - r * 0.5, cy - r * 0.5)], fill=o, width=w)
        for dx in (-0.3, 0, 0.3):
            d.ellipse([cx + dx * r - r * 0.15, cy - r * 1.05, cx + dx * r + r * 0.15, cy - r * 0.45], fill=(90, 190, 80), outline=o, width=w)
    elif kind == "banana":
        m = Image.new("L", (n, n), 0)
        md = ImageDraw.Draw(m)
        md.ellipse([cx - r * 1.1, cy - r * 1.25, cx + r * 1.1, cy + r * 0.85], fill=255)
        md.ellipse([cx - r * 0.75, cy - r * 1.55, cx + r * 1.5, cy + r * 0.55], fill=0)
        from PIL import ImageFilter
        edge = ImageChops.subtract(m.filter(ImageFilter.MaxFilter(w * 2 + 1)), m)
        img.paste((80, 50, 60, 255), (0, 0), edge)
        img.paste((255, 225, 70, 255), (0, 0), m)
        d.ellipse([cx - r * 0.05, cy + r * 0.62, cx + r * 0.22, cy + r * 0.88], fill=(110, 75, 45))
    elif kind == "strawberry":
        d.polygon([(cx - r * 0.8, cy - r * 0.5), (cx + r * 0.8, cy - r * 0.5), (cx, cy + r * 1.0)], fill=(240, 60, 80), outline=o)
        d.ellipse([cx - r * 0.8, cy - r * 0.9, cx + r * 0.8, cy + r * 0.3], fill=(240, 60, 80))
        for dx, dy in ((-0.4, -0.2), (0.3, -0.3), (0, 0.1), (-0.15, 0.4), (0.3, 0.2)):
            d.ellipse([cx + dx * r - 4, cy + dy * r - 4, cx + dx * r + 4, cy + dy * r + 4], fill=(255, 230, 120))
        d.polygon([(cx - r * 0.5, cy - r * 0.8), (cx, cy - r * 0.5), (cx + r * 0.5, cy - r * 0.8), (cx, cy - r * 1.1)], fill=(80, 180, 80), outline=o)
    elif kind == "cupcake":
        d.polygon([(cx - r * 0.8, cy), (cx + r * 0.8, cy), (cx + r * 0.55, cy + r * 1.0), (cx - r * 0.55, cy + r * 1.0)], fill=(255, 190, 120), outline=o)
        circ(cx, cy - r * 0.1, r * 0.85, (255, 160, 200)); circ(cx, cy - r * 0.65, r * 0.5, (255, 200, 225))
        circ(cx, cy - r * 1.1, r * 0.16, (240, 60, 70))
    elif kind == "sun":
        for k in range(12):
            a = math.radians(k * 30)
            d.line([(cx + math.cos(a) * r * 0.85, cy + math.sin(a) * r * 0.85), (cx + math.cos(a) * r * 1.25, cy + math.sin(a) * r * 1.25)], fill=(255, 190, 50), width=w * 2)
        circ(cx, cy, r * 0.7, (255, 214, 60))
    elif kind == "moon":
        circ(cx, cy, r, (255, 245, 200)); circ(cx + r * 0.55, cy - r * 0.2, r * 0.85, (0, 0, 0, 0), out=None)
        # carve the crescent
        mask = Image.new("L", (n, n), 255)
        ImageDraw.Draw(mask).ellipse([cx + r * 0.0, cy - r * 1.0, cx + r * 1.7, cy + r * 0.7], fill=0)
        img.putalpha(ImageChops.multiply(img.getchannel("A"), mask))
    elif kind == "butterfly":
        for sx in (-1, 1):
            circ(cx + sx * r * 0.55, cy - r * 0.3, r * 0.55, (170, 140, 255)); circ(cx + sx * r * 0.45, cy + r * 0.4, r * 0.4, (255, 150, 200))
        d.rounded_rectangle([cx - w * 1.5, cy - r * 0.6, cx + w * 1.5, cy + r * 0.7], radius=w, fill=o)
    elif kind == "toothbrush":
        d.rounded_rectangle([cx - r * 0.12, cy - r * 0.2, cx + r * 0.12, cy + r * 1.0], radius=w * 2, fill=(110, 200, 255), outline=o, width=w)
        d.rounded_rectangle([cx - r * 0.3, cy - r * 1.0, cx + r * 0.3, cy - r * 0.2], radius=w, fill=(255, 255, 255), outline=o, width=w)
        for k in range(4):
            d.line([(cx - r * 0.2 + k * r * 0.13, cy - r * 1.05), (cx - r * 0.2 + k * r * 0.13, cy - r * 0.75)], fill=(110, 200, 255), width=w)
    elif kind == "book":
        d.rounded_rectangle([cx - r * 0.9, cy - r * 0.7, cx + r * 0.9, cy + r * 0.8], radius=w * 2, fill=(255, 130, 90), outline=o, width=w)
        d.rectangle([cx - r * 0.75, cy - r * 0.55, cx + r * 0.7, cy + r * 0.65], fill=(255, 250, 235), outline=o, width=w)
        d.line([(cx, cy - r * 0.55), (cx, cy + r * 0.65)], fill=o, width=w)
    else:
        return prop_sprite("star", size)
    return img.resize((size, size), Image.LANCZOS)
