"""Like / Subscribe call-to-action.
Written for 'made for kids' videos: the characters speak to the grown-up ("ask a grown-up to press..."),
no bell and no comments (YouTube turns those off for kids videos). Several wordings so videos do not repeat."""
import random
from functools import lru_cache

from PIL import Image, ImageDraw

# roles: A, B, C = first, second, third character on screen
MID3 = [
    [("A", "Hey friends! Are you having fun with us?", "excited", "wave"),
     ("B", "Then ask a grown-up to press the Like button!", "happy", "point"),
     ("C", "And tap the red Subscribe button, so we can play again!", "happy", "cheer")],
    [("A", "Wow, we are having so much fun today!", "excited", "jump"),
     ("B", "Do you like our show? Ask a grown-up to tap Like!", "happy", "point"),
     ("C", "Then press Subscribe, and we will see you again soon!", "excited", "cheer")],
    [("A", "Quick hello to all our friends at home!", "happy", "wave"),
     ("B", "If you are smiling, ask a grown-up to tap the Like button.", "happy", "point"),
     ("C", "And press Subscribe, to be part of our family!", "happy", "cheer")],
    [("A", "Are you enjoying the story, my friends?", "happy", "nod"),
     ("B", "Ask a grown-up to press Like if you are!", "excited", "point"),
     ("C", "Then tap the red Subscribe button for more fun with us!", "happy", "cheer")],
]
END3 = [
    [("A", "Thank you for playing with us today!", "happy", "wave"),
     ("B", "Ask a grown-up to press Like and Subscribe, so you can find us again.", "happy", "point"),
     ("C", "See you next time. Bye bye, friends!", "excited", "cheer")],
    [("A", "That was so much fun. Thank you for watching!", "excited", "jump"),
     ("B", "Ask a grown-up to tap Like, then press the red Subscribe button.", "happy", "point"),
     ("C", "We will be back soon with a new adventure. Bye bye!", "happy", "wave")],
    [("A", "What a lovely day we had together!", "happy", "nod"),
     ("B", "Ask a grown-up to press Subscribe, so we never lose each other.", "happy", "point"),
     ("C", "Goodbye, friends! Sweet smiles until next time!", "happy", "cheer")],
]
SHORT2 = [
    [("A", "Did you like it? Ask a grown-up to press Subscribe!", "happy", "point"),
     ("B", "See you soon. Bye bye!", "excited", "wave")],
    [("A", "Ask a grown-up to press Like and Subscribe for more fun!", "excited", "point"),
     ("B", "Bye bye, little friends!", "happy", "wave")],
    [("A", "More stories are coming. Ask a grown-up to press Subscribe!", "happy", "point"),
     ("B", "See you next time!", "excited", "cheer")],
]
BANK = {"mid3": MID3, "end3": END3, "short2": SHORT2}


def make_cta(kind, cast_ids, rnd=None):
    """Return spoken lines (who/text/emotion/action) for this call-to-action."""
    rnd = rnd or random
    tpl = rnd.choice(BANK[kind])
    role = {"A": cast_ids[0], "B": cast_ids[1 % len(cast_ids)], "C": cast_ids[2 % len(cast_ids)]}
    return [{"who": role[r], "text": text, "emotion": emo, "action": act} for r, text, emo, act in tpl]


# ------------------------------------------------------------------ graphics
def _thumb_icon(d, x, y, s, fill):
    """Simple thumbs-up icon inside a box (x, y) .. (x+s, y+s)."""
    d.rounded_rectangle([x + 0.04 * s, y + 0.48 * s, x + 0.26 * s, y + 0.96 * s], radius=int(0.05 * s), fill=fill)
    d.rounded_rectangle([x + 0.32 * s, y + 0.44 * s, x + 0.98 * s, y + 0.96 * s], radius=int(0.1 * s), fill=fill)
    d.polygon([(x + 0.36 * s, y + 0.50 * s), (x + 0.50 * s, y + 0.06 * s), (x + 0.66 * s, y + 0.08 * s),
               (x + 0.62 * s, y + 0.50 * s)], fill=fill)
    d.ellipse([x + 0.48 * s, y + 0.02 * s, x + 0.70 * s, y + 0.18 * s], fill=fill)


@lru_cache(maxsize=16)
def like_button(w, state):
    from animator import font
    S = 3
    h = int(w * 0.34)
    img = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    col = (28, 118, 255) if state == 0 else (16, 78, 196)
    d.rounded_rectangle([0, 6 * S, w * S - 1, h * S - 1], radius=h * S // 2, fill=(0, 0, 0, 55))
    d.rounded_rectangle([0, 0, w * S - 1, h * S - 6 * S], radius=h * S // 2, fill=col, outline=(255, 255, 255), width=4 * S)
    ic = int(h * 0.62) * S
    _thumb_icon(d, int(h * 0.42) * S, int((h - 6) * S / 2 - ic / 2), ic, (255, 255, 255))
    f = font(int(h * 0.36) * S)
    d.text((int(w * 0.62) * S, int((h - 6) * S / 2)), "LIKE" if state == 0 else "LIKED", font=f, fill=(255, 255, 255), anchor="mm")
    return img.resize((w, h), Image.LANCZOS)


@lru_cache(maxsize=16)
def sub_button(w, state):
    from animator import font
    S = 3
    h = int(w * 0.34)
    img = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    col = (230, 30, 30) if state == 0 else (150, 150, 158)
    d.rounded_rectangle([0, 6 * S, w * S - 1, h * S - 1], radius=h * S // 2, fill=(0, 0, 0, 55))
    d.rounded_rectangle([0, 0, w * S - 1, h * S - 6 * S], radius=h * S // 2, fill=col, outline=(255, 255, 255), width=4 * S)
    txt = "SUBSCRIBE" if state == 0 else "SUBSCRIBED"
    f = font(int(h * 0.30) * S)
    cx = (w * S) // 2 + (0 if state == 0 else int(h * 0.18) * S)
    d.text((cx, int((h - 6) * S / 2)), txt, font=f, fill=(255, 255, 255), anchor="mm")
    if state == 1:  # check mark
        px, py, r = int(h * 0.52) * S, int((h - 6) * S / 2), int(h * 0.16) * S
        d.line([(px - r, py), (px - r * 0.3, py + r * 0.8), (px + r, py - r * 0.7)], fill=(255, 255, 255), width=int(h * 0.07) * S, joint="curve")
    return img.resize((w, h), Image.LANCZOS)


@lru_cache(maxsize=8)
def hand_cursor(size):
    """A friendly pointing-hand cursor (white glove with outline)."""
    S = 3
    n = size * S
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    o = (60, 40, 70)
    w = max(3, n // 28)
    d.rounded_rectangle([n * 0.30, n * 0.50, n * 0.86, n * 0.96], radius=int(n * 0.12), fill=(255, 255, 255), outline=o, width=w)
    d.rounded_rectangle([n * 0.30, n * 0.06, n * 0.50, n * 0.62], radius=int(n * 0.10), fill=(255, 255, 255), outline=o, width=w)
    for k in range(3):
        x0 = n * (0.52 + 0.11 * k)
        d.rounded_rectangle([x0, n * 0.40, x0 + n * 0.10, n * 0.62], radius=int(n * 0.05), fill=(255, 255, 255), outline=o, width=w)
    d.rounded_rectangle([n * 0.30, n * 0.50, n * 0.86, n * 0.62], radius=int(n * 0.04), fill=(255, 255, 255))
    return img.resize((size, size), Image.LANCZOS)


@lru_cache(maxsize=8)
def question_bubble(size):
    from animator import font
    S = 3
    n = size * S
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse([n * 0.04, n * 0.04, n * 0.96, n * 0.96], fill=(255, 214, 70), outline=(255, 150, 40), width=max(4, n // 24))
    d.text((n // 2, int(n * 0.52)), "?", font=font(int(size * 0.7) * S), fill=(110, 60, 150), anchor="mm")
    return img.resize((size, size), Image.LANCZOS)


@lru_cache(maxsize=8)
def glow(size):
    """Soft yellow glow. The RGB channels are yellow everywhere so blurring never makes a grey halo."""
    from PIL import ImageFilter
    img = Image.new("RGBA", (size, size), (255, 235, 90, 0))
    ImageDraw.Draw(img).ellipse([size * 0.12, size * 0.12, size * 0.88, size * 0.88], fill=(255, 235, 90, 215))
    return img.filter(ImageFilter.GaussianBlur(size * 0.07))
