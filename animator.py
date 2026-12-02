"""Animation engine. Turns a story (characters + scenes + lines) into an MP4 with:
moving cartoon characters (idle breathing, blinking, lip-sync from the real voice audio, gestures),
animated backgrounds, counting props that pop in with sounds, word-by-word highlighted subtitles,
intro/outro, iris-wipe transitions, voices per character and generated music."""
import math
import os
import random
import subprocess
import zlib
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFont

import cta
import sound
from characters import SPECIES, draw_character
from scenery import Scenery, prop_sprite

FPS = 24
HERE = os.path.dirname(os.path.abspath(__file__))
TRANS = 0.55          # iris-wipe length
LEAD = 0.75           # time before the first line of a scene
GAP = 0.45            # pause between lines


# ------------------------------------------------------------------ small helpers
@lru_cache(maxsize=32)
def font(size):
    for p in (os.path.join(HERE, "Poppins-Bold.ttf"), "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(p, size)
        except OSError:
            continue
    return ImageFont.load_default()


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease_out_back(x):
    x = clamp(x)
    c1 = 1.70158
    return 1 + (c1 + 1) * (x - 1) ** 3 + c1 * (x - 1) ** 2


def ease_out_bounce(x):
    x = clamp(x)
    n1, d1 = 7.5625, 2.75
    if x < 1 / d1:
        return n1 * x * x
    if x < 2 / d1:
        x -= 1.5 / d1
        return n1 * x * x + 0.75
    if x < 2.5 / d1:
        x -= 2.25 / d1
        return n1 * x * x + 0.9375
    x -= 2.625 / d1
    return n1 * x * x + 0.984375


def ease_inout(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def wrap(text, fnt, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if fnt.getlength(trial) <= maxw or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


PLATES = [((255, 214, 70), (255, 150, 40), (70, 50, 120)), ((120, 205, 255), (60, 130, 230), (30, 50, 120)),
          ((255, 150, 190), (235, 80, 140), (110, 30, 70)), ((150, 225, 120), (70, 170, 70), (30, 80, 40))]


@lru_cache(maxsize=96)
def plate_banner(text, maxw, size, scheme):
    fnt = font(size)
    lines = wrap(text.upper(), fnt, maxw - size)
    lh = int(size * 1.2)
    tw = max(int(fnt.getlength(l)) for l in lines)
    w, h = tw + int(size * 1.1), lh * len(lines) + int(size * 0.5)
    fill, edge, ink = PLATES[scheme % len(PLATES)]
    img = Image.new("RGBA", (w + 12, h + 12), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([6, 10, w + 6, h + 10], radius=int(size * 0.45), fill=(0, 0, 0, 60))
    d.rounded_rectangle([6, 6, w + 6, h + 6], radius=int(size * 0.45), fill=fill, outline=edge, width=max(4, size // 10))
    y = 6 + int(size * 0.25)
    for l in lines:
        d.text((w // 2 + 6, y + lh // 2), l, font=fnt, fill=ink, anchor="mm")
        y += lh
    return img


@lru_cache(maxsize=16)
def title_banner(text, maxw, size):
    fnt = font(size)
    lines = wrap(text, fnt, maxw)
    lh = int(size * 1.25)
    tw = max(int(fnt.getlength(l)) for l in lines)
    pad = int(size * 0.3)
    img = Image.new("RGBA", (tw + pad * 2, lh * len(lines) + pad * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    sw = max(5, size // 9)
    y = pad + lh // 2
    for l in lines:
        d.text((img.width // 2 + 4, y + 6), l, font=fnt, fill=(40, 60, 130), anchor="mm", stroke_width=sw, stroke_fill=(40, 60, 130))
        d.text((img.width // 2, y), l, font=fnt, fill=(255, 255, 255), anchor="mm", stroke_width=sw, stroke_fill=(60, 90, 190))
        y += lh
    return img


@lru_cache(maxsize=1200)
def subtitle_img(text, active, maxw, size):
    fnt = font(size)
    words = text.split()
    sp = fnt.getlength(" ")
    lines, cur, curw = [], [], 0.0
    for i, w in enumerate(words):
        ww = fnt.getlength(w)
        if cur and curw + sp + ww > maxw:
            lines.append(cur)
            cur, curw = [], 0.0
        cur.append((i, w, ww))
        curw += (sp if len(cur) > 1 else 0) + ww
    if cur:
        lines.append(cur)
    lh = int(size * 1.3)
    wmax = max(sum(x[2] for x in l) + sp * (len(l) - 1) for l in lines)
    pad = int(size * 0.45)
    W, H = int(wmax + pad * 2), lh * len(lines) + int(pad * 0.8)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, W - 1, H - 1], radius=int(size * 0.5), fill=(20, 25, 60, 150))
    y = int(pad * 0.4)
    for l in lines:
        lw = sum(x[2] for x in l) + sp * (len(l) - 1)
        x = (W - lw) / 2
        for i, w, ww in l:
            col = (255, 226, 60) if i == active else (255, 255, 255)
            d.text((x, y + lh * 0.1), w, font=fnt, fill=col, stroke_width=max(2, size // 14), stroke_fill=(30, 30, 70))
            x += ww + sp
        y += lh
    return img


# ------------------------------------------------------------------ planning
def pick_cast(characters, scenes, max_cast):
    """Characters shown on screen (those who speak first), plus a map for speakers that do not fit."""
    ids = []
    for sc in scenes:
        for ln in sc["lines"]:
            if ln["who"] != "narrator" and ln["who"] not in ids:
                ids.append(ln["who"])
    by_id = {c["id"]: c for c in characters}
    cast = [by_id[i] for i in ids if i in by_id][:max_cast]
    for c in characters:
        if len(cast) >= min(max_cast, 2) and len(cast) >= 1:
            break
        if c not in cast:
            cast.append(c)
    if not cast:
        cast = characters[:1]
    ids_in = [c["id"] for c in cast]
    remap = {}
    k = 0
    for i in ids:
        if i not in ids_in:
            remap[i] = ids_in[k % len(ids_in)]
            k += 1
    return cast, remap


def build_plan(scenes, cast, remap, kind, title, outro_text, workdir, seed):
    ids = [c["id"] for c in cast]
    species_of = {c["id"]: c["species"] for c in cast}
    rnd = random.Random(seed)
    scs = list(scenes)
    # --- call-to-action scenes (kid-safe: they speak to the grown-up)
    if kind == "long" and len(scs) >= 5:
        m = max(2, int(round(len(scs) * 0.4)))
        ref = scs[m - 1]
        scs.insert(m, {"setting": ref["setting"], "time": ref.get("time", "day"), "cta": "full", "chapter": "",
                       "lines": cta.make_cta("mid3", ids, rnd)})
    ref = scs[-1]
    scs.append({"setting": ref["setting"], "time": ref.get("time", "day"),
                "cta": "full" if kind == "long" else "sub", "chapter": "Thank you and goodbye" if kind == "long" else "",
                "lines": cta.make_cta("end3" if kind == "long" else "short2", ids, rnd)})

    jobs, refs = [], []
    for sc in scs:
        for ln in sc["lines"]:
            who = remap.get(ln["who"], ln["who"])
            ln["who"] = who
            key = "narrator" if who == "narrator" else species_of.get(who, "bear")
            jobs.append((len(jobs), ln["text"], key))
            refs.append(ln)
    audios = sound.make_voices(jobs, workdir)
    for ln, a_ in zip(refs, audios):
        ln["audio"], ln["dur"] = a_, len(a_) / sound.SR
        ln["lips"] = sound.lip_levels(a_, FPS)

    segs, voice, fx, chapters = [], [], [], []
    t = 0.0
    if kind == "long":
        segs.append(dict(type="intro", start=0.0, end=3.2, setting=scs[0]["setting"], tod=scs[0].get("time", "day"),
                         lines=[], text=title, cta=None, chapter=""))
        fx.append((0.35, "tada", 1.0))
        chapters.append((0.0, "Welcome"))
        t = 3.2
    for si, sc in enumerate(scs):
        seg = dict(type="scene", start=t, setting=sc["setting"], tod=sc.get("time", "day"), lines=sc["lines"],
                   cta=sc.get("cta"), chapter=str(sc.get("chapter") or "").strip())
        if si > 0 or kind == "long":
            fx.append((t + 0.02, "whoosh", 1.0))
        if seg["chapter"] and kind == "long" and t - chapters[-1][0] >= 12:
            chapters.append((t, seg["chapter"][:60]))
        t += LEAD
        for ln in sc["lines"]:
            ln["t0"] = t
            if ln.get("song"):
                ln["action"] = "dance"
            pause = clamp(float(ln.get("pause") or 0), 0.0, 3.5)
            choices = ln.get("choices") or []
            if choices:
                pause = max(pause, 2.0)
            ln["pause"] = pause
            ln["t1"] = t + ln["dur"]
            need = ln["dur"] + pause
            n = int(ln.get("count") or 0)
            if choices:
                need = max(need, 0.3 + len(choices) * 0.4 + 0.7)
                ln["times"] = [t + 0.3 + i * 0.4 for i in range(len(choices))]
                ln["reveal"] = t + need
                for ti in ln["times"]:
                    fx.append((ti, "pop", 1.0))
                fx.append((ln["reveal"], "ding", 1.0))
            elif ln.get("prop") and n:
                need = max(need, 0.35 + n * 0.42 + 0.5)
                step = clamp((need - 0.5) / max(1, n), 0.28, 0.55)
                ln["times"] = [t + 0.3 + i * step for i in range(n)]
                for i, ti in enumerate(ln["times"]):
                    fx.append((ti, "pop", 1.0 + 0.07 * i))
            ln["hold"] = t + need
            voice.append((ln["t0"], ln["audio"]))
            if ln.get("big"):
                fx.append((t + 0.1, "sparkle", 1.0))
            if ln.get("action") in ("jump", "cheer"):
                fx.append((t + 0.1, "boing", 1.0))
            t = t + need + GAP
        if sc["lines"][-1].get("choices"):
            t += 1.8            # keep the scene on screen while the answer is revealed
        if sc.get("cta"):
            first, last = sc["lines"][0], sc["lines"][-1]
            span = max(1.0, last["t1"] - first["t0"])
            seg["t_show"] = first["t0"] + 0.1
            seg["t_like"] = first["t0"] + span * 0.50
            seg["t_sub"] = first["t0"] + span * (0.82 if sc["cta"] == "full" else 0.45)
            fx += [(seg["t_show"], "pop", 1.0), (seg["t_sub"], "click", 1.0), (seg["t_sub"] + 0.08, "ding", 1.0)]
            if sc["cta"] == "full":
                fx.append((seg["t_like"], "click", 1.0))
        seg["end"] = t + 0.4
        t = seg["end"]
        segs.append(seg)
    out_len = 3.4 if kind == "long" else 1.8
    segs.append(dict(type="outro", start=t, end=t + out_len, setting=scs[-1]["setting"], tod=scs[-1].get("time", "day"),
                     lines=[], text=outro_text, cta=None, chapter=""))
    fx.append((t + 0.3, "tada", 1.0))
    return segs, voice, fx, t + out_len, chapters


# ------------------------------------------------------------------ rendering
class Actor:
    def __init__(self, ch, idx, x, u, foot_y):
        self.ch, self.idx, self.x, self.u, self.foot_y = ch, idx, x, u, foot_y
        self.species = ch["species"] if ch["species"] in SPECIES else "bear"
        self.id = ch["id"]
        self.phase = (zlib.crc32(ch["id"].encode()) % 997) / 997.0


def _action_pose(action, tl, emotion):
    """returns (arm_l, arm_r, tilt, yoff_u, extra_bob_u)"""
    s = math.sin
    if action == "wave":
        return 12, 150 + 25 * s(2 * math.pi * 3 * tl), 0, 0, 0
    if action == "jump":
        ph = (tl * 1.5) % 1.0
        return 120, 120, 0, -0.5 * abs(s(math.pi * ph)), 0
    if action == "dance":
        return 80 + 55 * s(2 * math.pi * 2 * tl), 80 - 55 * s(2 * math.pi * 2 * tl), 7 * s(2 * math.pi * 2 * tl), -0.06 * abs(s(2 * math.pi * 2 * tl)), 0
    if action == "cheer":
        return 140 + 15 * s(2 * math.pi * 3 * tl), 140 - 15 * s(2 * math.pi * 3 * tl), 0, -0.12 * abs(s(2 * math.pi * 2.2 * tl)), 0
    if action == "nod":
        return 12, 12, 5 * s(2 * math.pi * 2.2 * tl), 0, 0
    if action == "point":
        return 12, 95, 3, 0, 0
    if action == "clap":
        return 45 + 18 * s(2 * math.pi * 4 * tl), 45 - 18 * s(2 * math.pi * 4 * tl), 0, 0, 0
    # natural talking gesture
    return 12, 18 + 30 * max(0.0, s(2 * math.pi * 1.3 * tl)), 3 * s(2 * math.pi * 0.9 * tl), 0, 0


def actor_sprite(a, t, seg, active, waiting=None):
    """Pick the right cached sprite + vertical offset for this actor at time t."""
    u = a.u
    tl = max(0.0, t - seg["start"])
    speaking = active is not None and active["who"] == a.id
    emotion = active.get("emotion", "happy") if active else "happy"
    mouth = 0
    arm_l, arm_r, tilt, yoff = 10, 10, 0.0, 0.0
    brow, sad, look = 1, 0, 0
    eyes = 2 if ((t + a.phase * 3.1) % 3.3) < 0.12 else 0
    if seg["type"] in ("intro", "outro"):
        act = "wave" if seg["type"] == "intro" else "cheer"
        arm_l, arm_r, tilt, yoff, _ = _action_pose(act, tl + a.idx * 0.15, "happy")
        if seg["type"] == "intro":
            arm_l = 12 + 20 * math.sin(2 * math.pi * 1.3 * tl)
        mouth = 2 if (int(tl * 6) % 2 == 0) else 1
    elif speaking:
        idx = int((t - active["t0"]) * FPS)
        lips = active["lips"]
        mouth = int(lips[idx]) if 0 <= idx < len(lips) else 0
        arm_l, arm_r, tilt, yoff, _ = _action_pose(active.get("action", "none"), t - active["t0"], emotion)
        if emotion == "excited":
            yoff -= 0.07 * abs(math.sin(2 * math.pi * 2.2 * tl))
        if emotion == "surprised":
            brow, mouth = 3, max(mouth, 2)
        if emotion == "sad":
            brow, sad, tilt = 2, 1, tilt - 4
    elif waiting is not None:
        # asked the audience a question: look at the camera, head tilted, listening
        tilt = 5 * (1 if a.idx % 2 == 0 else -1) + 1.5 * math.sin(tl * 2 + a.idx)
        arm_l = 10 + 4 * math.sin(tl * 2 + a.idx)
        arm_r = 10 + 4 * math.cos(tl * 2 + a.idx)
    else:
        if active is not None and active["who"] != "narrator":
            sp_x = next((x.x for x in seg["actors"] if x.id == active["who"]), a.x)
            look = 0 if abs(sp_x - a.x) < 4 else (1 if sp_x > a.x else -1)
            tilt = 2.5 * look
            if active.get("emotion") == "sad":
                brow, sad = 2, 1
        arm_l = 8 + 3 * math.sin(tl * 1.7 + a.phase * 6)
        arm_r = 8 + 3 * math.sin(tl * 1.3 + a.phase * 5)
    bob = 0.012 * math.sin(2 * math.pi * (t * 0.9 + a.phase)) + (0.015 * math.sin(2 * math.pi * 5 * t) if mouth > 1 else 0)
    appear = clamp((tl - 0.12 * a.idx) / 0.7)
    drop = -(1 - ease_out_bounce(appear)) * a.foot_y if appear < 1 else 0
    q = lambda v, k: int(round(v / k) * k)
    spr = draw_character(a.species, a.u, mouth, eyes, brow, q(arm_l, 6), q(arm_r, 6), q(tilt, 2), look, sad)
    return spr, (yoff + bob) * u + drop


def render_video(scenes, characters, title, kind, out_path, workdir, size, out_size, seed=1,
                 mood="happy", outro_text="Thanks for watching!"):
    """Render one video. Returns {"duration": seconds, "chapters": [(seconds, title), ...]}."""
    W, H = size
    portrait = H > W
    max_cast = 2 if portrait else 3
    cast, remap = pick_cast(characters, scenes, max_cast)
    segs, voice, fx, total, chapters = build_plan(scenes, cast, remap, kind, title, outro_text, workdir, seed)

    gy = int(H * (0.68 if portrait else 0.76))
    foot_y = gy + int(H * (0.04 if portrait else 0.06))
    n = len(cast)
    xs = {1: [0.5], 2: [0.30, 0.70] if portrait else [0.32, 0.68], 3: [0.2, 0.5, 0.8]}[n]
    u = int(W * 0.44) if portrait else int(H * (0.30 if n < 3 else 0.27))
    actors = [Actor(c, i, int(W * xs[i]), u, foot_y) for i, c in enumerate(cast)]
    props_y = int(H * (0.255 if portrait else 0.27))
    banner_y = int(H * (0.105 if portrait else 0.10))
    sub_y = int(H * (0.835 if portrait else 0.915))
    sub_size = int((W * 0.058) if portrait else (H * 0.056))
    sub_w = int(W * 0.88)

    os.makedirs(workdir, exist_ok=True)
    wav = os.path.join(workdir, f"{kind}.wav")
    sound.mix_track(total, voice, fx, seed, wav, mood)

    for i, sg in enumerate(segs):
        sg["scenery"] = Scenery(sg["setting"], sg["tod"], W, H, gy, seed=seed + i)
        sg["actors"] = actors
        sg["dir"] = 1 if i % 2 == 0 else -1
        sg["scheme"] = (seed + i) % 4

    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", wav, "-vf", f"scale={out_size[0]}:{out_size[1]}:flags=lanczos,format=yuv420p",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-r", str(FPS), "-c:a", "aac", "-b:a", "160k",
           "-movflags", "+faststart", "-t", f"{total:.3f}", out_path]
    errlog = os.path.join(workdir, f"ffmpeg_{kind}.log")
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=open(errlog, "wb"))

    nframes = int(total * FPS)
    seg_i, prev_last, last = 0, None, None
    cx, cy, rmax = W // 2, H // 2, math.hypot(W, H) / 2 * 1.05
    try:
        for fi in range(nframes):
            t = fi / FPS
            while seg_i + 1 < len(segs) and t >= segs[seg_i + 1]["start"]:
                prev_last = last
                seg_i += 1
            seg = segs[seg_i]
            tl = t - seg["start"]
            prog = clamp(tl / max(0.1, seg["end"] - seg["start"]))
            f = seg["scenery"].frame(t, prog, seg["dir"])
            active, waiting = None, None
            for ln in seg["lines"]:
                if ln["t0"] - 0.05 <= t < ln["t1"] + 0.25:
                    active = ln
            if active is None:
                for ln in seg["lines"]:
                    if ln.get("pause") and ln["t1"] <= t < ln["t1"] + ln["pause"] + 0.2:
                        waiting = ln
            for a in seg["actors"]:
                spr, dy = actor_sprite(a, t, seg, active, waiting)
                sh_w = int(a.u * 0.62)
                sh = Image.new("RGBA", (sh_w, int(sh_w * 0.22)), (0, 0, 0, 0))
                ImageDraw.Draw(sh).ellipse([0, 0, sh.width - 1, sh.height - 1], fill=(0, 0, 0, 55))
                f.paste(sh, (a.x - sh_w // 2, a.foot_y - sh.height // 2 - 2), sh)
                f.paste(spr, (int(a.x - 1.0 * a.u), int(a.foot_y - 1.75 * a.u + dy)), spr)
            seg["scenery"].foreground(f, t, prog, seg["dir"])

            if seg["type"] == "scene":
                _draw_props(f, seg, t, W, H, props_y)
                if seg.get("cta"):
                    _draw_cta(f, seg, t, W, H, props_y, portrait)
                _draw_big_text(f, seg, t, W, banner_y, int(H * (0.065 if not portrait else 0.05)))
                if waiting is not None and not waiting.get("prop") and not waiting.get("choices") and not seg.get("cta"):
                    bs = int(H * 0.11)
                    bub = cta.question_bubble(bs)
                    f.paste(bub, (W // 2 - bs // 2, int(props_y - bs / 2 + 8 * math.sin(t * 5))), bub)
                if active is not None and t < active["t1"] + 0.3:
                    p = clamp((t - active["t0"]) / max(0.2, active["dur"]))
                    words = active["text"].split()
                    lens = [len(w) + 1 for w in words]
                    cum, acc = [], 0
                    for l in lens:
                        acc += l
                        cum.append(acc / sum(lens))
                    idx = next((i for i, c in enumerate(cum) if p <= c), len(words) - 1)
                    sub = subtitle_img(active["text"], idx, sub_w, sub_size)
                    f.paste(sub, (W // 2 - sub.width // 2, sub_y - sub.height // 2), sub)
            elif seg["type"] == "intro":
                ban = title_banner(seg["text"], int(W * 0.82), int(H * (0.10 if not portrait else 0.065)))
                s_ = ease_out_back((tl - 0.1) / 0.55)
                if s_ > 0:
                    b2 = ban.resize((max(2, int(ban.width * s_)), max(2, int(ban.height * s_))), Image.BILINEAR)
                    f.paste(b2, (W // 2 - b2.width // 2, int(H * 0.22) - b2.height // 2 + int(5 * math.sin(t * 3))), b2)
            else:  # outro
                ban = title_banner(seg["text"], int(W * 0.84), int(H * (0.075 if not portrait else 0.055)))
                s_ = ease_out_back((tl - 0.1) / 0.5)
                if s_ > 0:
                    b2 = ban.resize((max(2, int(ban.width * s_)), max(2, int(ban.height * s_))), Image.BILINEAR)
                    f.paste(b2, (W // 2 - b2.width // 2, int(H * 0.2) - b2.height // 2), b2)
                hs = prop_sprite("heart", int(H * 0.07))
                for i in range(6):
                    py = H * 0.62 - ((tl * 90 + i * 70) % (H * 0.45))
                    px = W * (0.12 + i * 0.15) + math.sin(tl * 3 + i) * 12
                    f.paste(hs, (int(px), int(py)), hs)

            if seg_i > 0 and tl < TRANS and prev_last is not None:
                r = rmax * ease_inout(tl / TRANS)
                m = Image.new("L", (W, H), 0)
                ImageDraw.Draw(m).ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
                f = Image.composite(f, prev_last, m)
            last = f
            proc.stdin.write(f.tobytes())
            if fi % (nframes // 10 or 1) == 0:
                print(f"[render {kind}] {int(100 * fi / nframes)}%")
        proc.stdin.close()
        if proc.wait() != 0:
            raise RuntimeError("ffmpeg failed: " + open(errlog, errors="ignore").read()[-800:])
    except BrokenPipeError:
        proc.wait()
        raise RuntimeError("ffmpeg stopped early: " + open(errlog, errors="ignore").read()[-800:])
    return {"duration": total, "chapters": chapters}


def _draw_props(f, seg, t, W, H, props_y):
    for ln in seg["lines"]:
        if ln.get("choices") and ln.get("times"):
            _draw_choices(f, ln, t, W, H, props_y)
            continue
        if not ln.get("prop") or not ln.get("times"):
            continue
        n = len(ln["times"])
        end = ln["hold"] + 0.9
        if not (ln["times"][0] <= t < end):
            continue
        per_row = 5
        rows = (n + per_row - 1) // per_row
        sz = int(min(H * (0.15 if rows == 1 else 0.11), W * 0.80 / min(n, per_row) / 1.15))
        gap = int(sz * 1.15)
        for i, ti in enumerate(ln["times"]):
            age = t - ti
            if age < 0:
                continue
            s = ease_out_back(age / 0.3)
            rem = end - t
            if rem < 0.25:
                s *= clamp(rem / 0.25)
            r, c = divmod(i, per_row)
            cols = min(per_row, n - r * per_row)
            x = W / 2 + (c - (cols - 1) / 2) * gap
            y = props_y + (r - (rows - 1) / 2) * gap + math.sin(t * 2.4 + i) * sz * 0.03
            spr = prop_sprite(ln["prop"], sz)
            if s < 0.99 or s > 1.01:
                spr = spr.resize((max(2, int(sz * s)), max(2, int(sz * s))), Image.BILINEAR)
            f.paste(spr, (int(x - spr.width / 2), int(y - spr.height / 2)), spr)
            if n > 1 and s > 0.6:
                d = ImageDraw.Draw(f)
                d.text((x, y + sz * 0.62), str(i + 1), font=font(int(sz * 0.42)), fill=(255, 255, 255), anchor="mm",
                       stroke_width=max(3, sz // 22), stroke_fill=(50, 70, 150))


def _draw_choices(f, ln, t, W, H, props_y):
    """'Which one is...?' game: 2-3 objects appear, the child thinks, then the answer is revealed."""
    items, times, reveal = ln["choices"], ln["times"], ln["reveal"]
    end = reveal + 2.4
    if not (times[0] <= t < end):
        return
    n = len(items)
    sz = int(min(H * 0.19, W * 0.82 / n / 1.2))
    gap = int(sz * 1.25)
    ans = items.index(ln["answer"]) if ln.get("answer") in items else 0
    after = t - reveal
    for i, ti in enumerate(times):
        age = t - ti
        if age < 0:
            continue
        s = ease_out_back(age / 0.3)
        if end - t < 0.3:
            s *= clamp((end - t) / 0.3)
        x = W / 2 + (i - (n - 1) / 2) * gap
        y = props_y + math.sin(t * 2.4 + i) * sz * 0.03
        dim = False
        if after >= 0:
            if i == ans:
                s *= 1 + 0.3 * ease_out_back(after / 0.4)
                g = cta.glow(int(sz * 1.9))
                f.paste(g, (int(x - g.width / 2), int(y - g.height / 2)), g)
            else:
                s *= 1 - 0.4 * ease_inout(after / 0.3)
                dim = True
        spr = prop_sprite(items[i], sz)
        spr = spr.resize((max(2, int(sz * s)), max(2, int(sz * s))), Image.BILINEAR)
        if dim:
            spr = spr.copy()
            spr.putalpha(spr.getchannel("A").point(lambda v: int(v * 0.45)))
        f.paste(spr, (int(x - spr.width / 2), int(y - spr.height / 2)), spr)


def _draw_cta(f, seg, t, W, H, props_y, portrait):
    """Animated 'ask a grown-up' lesson: buttons pop in, a hand presses Like then Subscribe."""
    full = seg["cta"] == "full"
    t_show, t_like, t_sub = seg["t_show"], seg["t_like"], seg["t_sub"]
    if t < t_show:
        return
    if full:
        bw = int(W * (0.62 if portrait else 0.34))
        pos = {"like": (W / 2, H * 0.19) if portrait else (W * 0.30, props_y),
               "sub": (W / 2, H * 0.30) if portrait else (W * 0.70, props_y)}
    else:
        bw = int(W * (0.72 if portrait else 0.46))
        pos = {"sub": (W / 2, H * 0.26 if portrait else props_y)}
    bh = int(bw * 0.34)
    clicks = {"like": t_like, "sub": t_sub}
    for kind in (["like"] if full else []) + ["sub"]:
        x, y = pos[kind]
        ts = t_show + (0.3 if (kind == "sub" and full) else 0.0)
        age = t - ts
        if age < 0:
            continue
        tc = clicks[kind]
        s = ease_out_back(age / 0.4)
        if tc - 0.08 <= t <= tc + 0.18:
            s *= 0.9
        state = 1 if t >= tc + 0.06 else 0
        btn = (like_btn if kind == "like" else sub_btn)(bw, state)
        b2 = btn.resize((max(2, int(btn.width * s)), max(2, int(btn.height * s))), Image.BILINEAR)
        f.paste(b2, (int(x - b2.width / 2), int(y - b2.height / 2)), b2)
        if tc <= t < tc + 0.5:                       # click ripple + sparkles
            r = (t - tc) / 0.5
            rad = bh * 0.5 + r * bw * 0.22
            ImageDraw.Draw(f).ellipse([x - rad, y - rad, x + rad, y + rad], outline=(255, 255, 255), width=max(2, int(5 * (1 - r))))
            st = prop_sprite("star", int(H * 0.045))
            for k in range(6):
                ang = math.radians(k * 60 + 15)
                px, py = x + math.cos(ang) * (bw * 0.3 + r * bw * 0.35), y + math.sin(ang) * (bh * 0.5 + r * bh * 1.2)
                f.paste(st, (int(px - st.width / 2), int(py - st.height / 2)), st)
    # label: teach that a grown-up should press (placed ABOVE the buttons, clear of the characters)
    ban = plate_banner("ASK A GROWN-UP", int(W * 0.8), int(H * (0.034 if portrait else 0.045)), 1)
    top_y = min(p[1] for p in pos.values()) - bh * 0.5
    ly = max(int(H * 0.012), int(top_y - ban.height - H * 0.01))
    f.paste(ban, (int(W / 2 - ban.width / 2), ly), ban)
    # the pressing hand
    hs = int(H * (0.12 if not portrait else 0.085))
    tip = (0.40 * hs, 0.08 * hs)
    first = pos["like"] if full else pos["sub"]
    keys = [(t_show + 0.2, (W * 1.05, first[1] + H * 0.18))]
    if full:
        keys += [(t_like - 0.5, pos["like"]), (t_like + 0.35, pos["like"])]
    keys += [(t_sub - 0.5, pos["sub"]), (t_sub + 0.4, pos["sub"]), (t_sub + 1.1, (W * 1.05, pos["sub"][1] + H * 0.18))]
    keys.sort(key=lambda k: k[0])
    if keys[0][0] <= t <= keys[-1][0]:
        hx = hy = None
        for (ta, pa), (tb, pb) in zip(keys, keys[1:]):
            if ta <= t <= tb:
                e = ease_inout((t - ta) / max(1e-3, tb - ta))
                hx, hy = pa[0] + (pb[0] - pa[0]) * e, pa[1] + (pb[1] - pa[1]) * e
                break
        if hx is not None:
            hand = cta.hand_cursor(hs)
            f.paste(hand, (int(hx - tip[0]), int(hy - tip[1])), hand)


def like_btn(w, state):
    return cta.like_button(w, state)


def sub_btn(w, state):
    return cta.sub_button(w, state)


def _draw_big_text(f, seg, t, W, y, size):
    for ln in seg["lines"]:
        txt = ln.get("big")
        if not txt:
            continue
        a, b = ln["t0"] + 0.1, ln["hold"] + 0.7
        if not (a <= t < b):
            continue
        s = ease_out_back((t - a) / 0.35)
        if b - t < 0.25:
            s *= clamp((b - t) / 0.25)
        img = plate_banner(txt[:24], int(W * 0.84), size, seg["scheme"])
        img = img.resize((max(2, int(img.width * s)), max(2, int(img.height * s))), Image.BILINEAR)
        f.paste(img, (W // 2 - img.width // 2, y - img.height // 2 + int(4 * math.sin(t * 3))), img)


def render_thumbnail(setting, tod, cast, text, prop, path, seed=1):
    """Calm, clear 1280x720 thumbnail: friendly closed-mouth smiles (YouTube penalises shouting faces on kids videos),
    one object that matches the story, and 2-3 big words."""
    W, H = 1280, 720
    sc = Scenery(setting, tod, W, H, int(H * 0.76), seed=seed)
    f = sc.frame(1.0, 0.3)
    u = int(H * 0.44)
    foot = int(H * 0.97)
    pair = cast[:2] if len(cast) >= 2 else cast * 2
    specs = [(0.22, pair[0], 12, 150, 3, 1), (0.78, pair[1], 150, 12, -3, -1)]
    for xr, ch, al, ar, tl_, lk in specs:
        sp = ch["species"] if ch["species"] in SPECIES else "bear"
        spr = draw_character(sp, u, 0, 0, 1, al, ar, tl_, lk, 0)
        f.paste(spr, (int(W * xr - 1.0 * u), int(foot - 1.75 * u)), spr)
    if prop:
        sz = int(H * 0.36)
        g = cta.glow(int(sz * 1.5))
        f.paste(g, (W // 2 - g.width // 2, int(H * 0.60) - g.height // 2), g)
        p = prop_sprite(prop, sz)
        f.paste(p, (W // 2 - sz // 2, int(H * 0.60) - sz // 2), p)
    sc.foreground(f, 1.0, 0.3)
    size = int(H * 0.15)
    fnt = font(size)
    lines = wrap(text.upper(), fnt, int(W * 0.92))[:2]
    lh = int(size * 1.15)
    d = ImageDraw.Draw(f)
    y = int(H * 0.13) + 0
    for i, l in enumerate(lines):
        yy = y + i * lh
        d.text((W // 2 + 5, yy + 7), l, font=fnt, fill=(30, 40, 110), anchor="mm", stroke_width=size // 8, stroke_fill=(30, 40, 110))
        d.text((W // 2, yy), l, font=fnt, fill=(255, 236, 80), anchor="mm", stroke_width=size // 8, stroke_fill=(40, 60, 150))
    f.convert("RGB").save(path, quality=90)
