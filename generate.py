"""Step 1: ask Gemini to write a complete animated episode (script) as JSON.
The recurring characters come from config.py; Gemini writes the story, songs, quiz games and learning moments."""
import json
import os
import random
import re
import time

import requests

import config

SETTINGS = ["meadow", "forest", "beach", "night", "snow", "underwater", "room"]
TIMES = ["day", "sunset", "night"]
EMOTIONS = ["happy", "excited", "surprised", "sad"]
ACTIONS = ["none", "wave", "jump", "dance", "cheer", "nod", "point", "clap"]
PROPS = ["apple", "star", "heart", "balloon", "ball", "flower", "fish", "cake", "gift", "carrot", "banana",
         "strawberry", "cupcake", "sun", "moon", "butterfly", "toothbrush", "book"]
NUMBER_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}
MIN_LINES = 40

EXAMPLE = """{
  "title": "Benny and Lily Count the Apples | Counting Story for Kids",
  "logline": "Benny and Lily count apples to bake a pie, and learn that sharing makes it taste better.",
  "lesson": "Sharing with friends makes everything sweeter.",
  "description": "Join Benny, Lily and Dotty in a gentle counting story. Little ones practise counting from one to five and learn about sharing.",
  "tags": ["counting for kids", "sharing story", "numbers 1 to 5"],
  "thumbnail_text": "COUNT WITH US",
  "thumbnail_prop": "apple",
  "scenes": [
    {"chapter": "Meet the friends", "setting": "meadow", "time": "day", "lines": [
      {"who": "benny", "text": "Hello, friends! I am Benny the bear.", "emotion": "happy", "action": "wave"},
      {"who": "lily", "text": "And I am Lily! Today we are going to bake an apple pie!", "emotion": "excited", "action": "jump", "big": "Apple pie!"}
    ]},
    {"chapter": "Counting apples", "setting": "forest", "time": "day", "lines": [
      {"who": "narrator", "text": "In the forest, they found a big apple tree.", "emotion": "happy", "action": "none"},
      {"who": "benny", "text": "Look! One, two, three red apples!", "emotion": "surprised", "action": "point", "prop": "apple", "count": 3, "big": "3 APPLES"},
      {"who": "lily", "text": "Can you count them with us? One, two, three!", "emotion": "happy", "action": "nod", "pause": 2.5}
    ]},
    {"chapter": "Which one is it?", "setting": "meadow", "time": "day", "lines": [
      {"who": "dotty", "text": "Which one is the apple? Can you point to it?", "emotion": "happy", "action": "point", "choices": ["ball", "apple", "star"], "answer": "apple"},
      {"who": "lily", "text": "Yes! The red apple. Well done!", "emotion": "excited", "action": "cheer"}
    ]},
    {"setting": "meadow", "time": "day", "lines": [
      {"who": "benny", "text": "Apples are red, apples are sweet.", "emotion": "happy", "action": "dance", "song": true},
      {"who": "lily", "text": "Apples are tasty, a yummy treat!", "emotion": "happy", "action": "dance", "song": true}
    ]}
  ],
  "short": {"title": "Count the Apples With Benny", "scenes": [
    {"setting": "meadow", "time": "day", "lines": [
      {"who": "benny", "text": "Can you count the apples with me?", "emotion": "excited", "action": "wave"},
      {"who": "lily", "text": "One, two, three, four!", "emotion": "happy", "action": "jump", "prop": "apple", "count": 4}
    ]}
  ]}
}"""


def cast_text(cast):
    return "\n".join(f"- id \"{c['id']}\": {c['name']} the {c['species']} - {c['bio']}" for c in cast)


def _prompt(topic, fmt, cast, sparks, avoid_loglines):
    weight, mood, guide = config.FORMATS[fmt]
    avoid = "\n".join(f"- {l}" for l in avoid_loglines[-25:]) or "- none yet"
    return f"""You are the head writer of a warm, high-quality animated YouTube channel for children aged 2-6 ("{config.CHANNEL_NAME}").
Everything must be gentle, kind, positive and easy to follow. No scary or sad-for-long moments, no shouting, no violence,
no brands, no real people. Characters are always kind to each other and solve problems with teamwork.

EPISODE TOPIC: {topic}
EPISODE FORMAT: {fmt}. {guide}
Weave in these small story sparks (use at least one): {", ".join(sparks)}.

CHARACTERS (use ONLY these ids in "who", plus "narrator" for an off-screen storyteller):
{cast_text(cast)}
Give each character a distinct personality in how they talk. Benny and Lily are the hosts; the guest appears in most scenes.

QUALITY RULES (YouTube's kids-content principles):
- A complete narrative with beginning, middle and end, a clear takeaway/lesson, and positive role models.
- Educational content must be 100% accurate (correct counting, colors, names, facts). Never mislead.
- Lots of friendly repetition (repeat key words and phrases), call-and-response, and questions to the child with "pause" (seconds to wait, 2-3).
- Every counted object must match what is said: if a line counts to five, set "count": 5.
- Each episode must have its OWN specific plot, problem and ending. Do NOT write a generic template. Do NOT reuse or closely resemble these earlier episodes:
{avoid}

LENGTH: write 15 to 18 scenes and 60 to 70 spoken lines in total (each line 4-14 simple words, 1-2 short sentences). This makes a 4-5 minute video.
Scenes: vary "setting" (at least 5 different ones) and "time" ({TIMES}); use "night" time for bedtime/stars, "snow" for winter, "beach"/"underwater" for sea topics.
Give about 6 scenes a short "chapter" title (2-4 words) - the first scene's chapter is the intro.
Do NOT write any 'like', 'subscribe' or 'ask a grown-up' requests, and do not say goodbye to the audience: those are added automatically. End your last scene with the story resolved and everyone happy.
Props: when objects are counted or named, add "prop" and "count" (1-10) so they pop up; optional "big" (max 3 words) to flash a key word.

Return ONLY valid JSON (no markdown) with exactly these field names. The example below only shows the JSON SHAPE (shortened) -
do NOT copy its story, names of objects or wording; write a completely new episode about the topic above:
{EXAMPLE}

Allowed values:
- who: {[c["id"] for c in cast]} or "narrator"
- setting: {SETTINGS}   time: {TIMES}   emotion: {EMOTIONS}   action: {ACTIONS}
- prop and choices items: {PROPS}   (choices = 2 or 3 objects for a "which one?" game, answer = one of them)
- "pause": number 0-3.   "song": true for sung/chanted lines.

Also write "short": a complete mini story or quick lesson (2-3 scenes, 1-2 lines each, same characters) with its own "title" (max 50 characters).
Title: max 70 characters, no emojis, use the pattern "<specific hook> | <what it teaches, e.g. Counting Story for Kids>". No keyword stuffing, no ALL CAPS, no clickbait.
thumbnail_text: 2-3 words, uppercase. thumbnail_prop: one allowed prop that matches the story.
Description: 2-3 friendly sentences for parents, in English, naturally mentioning what children learn. 8-12 specific tags."""


def _bad(text):
    low = " " + re.sub(r"[^a-z' ]", " ", text.lower()) + " "
    return next((w for w in config.BAD_WORDS if f" {w} " in low or f" {w}s " in low), None)


def _fix_count(text, count):
    """Make the number of objects on screen agree with the numbers spoken in the line."""
    nums = [NUMBER_WORDS[w] for w in re.findall(r"[a-z]+", text.lower()) if w in NUMBER_WORDS]
    nums += [int(d) for d in re.findall(r"\b(10|[1-9])\b", text)]
    if not nums:
        return count
    seq = [w for w in re.findall(r"[a-z]+|\d+", text.lower()) if w in NUMBER_WORDS or w.isdigit()]
    vals = [NUMBER_WORDS.get(w) or int(w) for w in seq]
    if len(vals) >= 2 and vals == list(range(1, len(vals) + 1)):
        return min(10, len(vals))              # "one, two, three" -> exactly three objects
    return max(count, min(10, max(nums)))      # never show fewer objects than the numbers spoken


def _norm_line(ln, ids, default_who):
    if not isinstance(ln, dict):
        return None
    text = re.sub(r"\s+", " ", str(ln.get("text", ""))).strip()[:150]
    if not text:
        return None
    bw = _bad(text)
    if bw:
        raise ValueError(f"unsuitable word in script: {bw}")
    who = str(ln.get("who", "")).strip().lower()
    by_name = {v.lower(): k for k, v in ids.items()}
    if who not in ids and who != "narrator":
        who = by_name.get(who, default_who)
    out = {"who": who, "text": text,
           "emotion": ln.get("emotion") if ln.get("emotion") in EMOTIONS else "happy",
           "action": ln.get("action") if ln.get("action") in ACTIONS else "none"}
    try:
        p = float(ln.get("pause") or 0)
    except (TypeError, ValueError):
        p = 0.0
    if p > 0:
        out["pause"] = max(0.0, min(3.0, p))
    if ln.get("song") is True:
        out["song"] = True
    ch = [str(c).strip().lower() for c in (ln.get("choices") or []) if str(c).strip().lower() in PROPS]
    ch = list(dict.fromkeys(ch))[:3]
    if len(ch) >= 2:
        ans = str(ln.get("answer", "")).strip().lower()
        out["choices"], out["answer"] = ch, (ans if ans in ch else ch[0])
    else:
        prop = str(ln.get("prop", "")).strip().lower()
        if prop in PROPS:
            try:
                cnt = int(ln.get("count") or 1)
            except (TypeError, ValueError):
                cnt = 1
            cnt = max(1, min(10, cnt))
            out["prop"], out["count"] = prop, _fix_count(text, cnt)
    big = str(ln.get("big", "")).strip()
    if big:
        out["big"] = big[:22]
    return out


def _norm_scenes(scenes, ids, default_who, max_lines):
    out = []
    for sc in scenes or []:
        if not isinstance(sc, dict):
            continue
        lines = [x for x in (_norm_line(l, ids, default_who) for l in sc.get("lines", [])) if x][:max_lines]
        if not lines:
            continue
        out.append({"chapter": str(sc.get("chapter") or "").strip()[:50],
                    "setting": sc.get("setting") if sc.get("setting") in SETTINGS else "meadow",
                    "time": sc.get("time") if sc.get("time") in TIMES else "day", "lines": lines})
    return out


def _validate(data, cast):
    ids = {c["id"]: c["name"] for c in cast}
    default_who = cast[0]["id"]
    scenes = _norm_scenes(data.get("scenes"), ids, default_who, 6)
    n_lines = sum(len(s["lines"]) for s in scenes)
    if len(scenes) < 8 or n_lines < MIN_LINES:
        raise ValueError(f"episode too short ({len(scenes)} scenes, {n_lines} lines)")
    sh = data.get("short") if isinstance(data.get("short"), dict) else {}
    short_scenes = _norm_scenes(sh.get("scenes"), ids, default_who, 2)[:3]
    if not short_scenes:
        short_scenes = [{"chapter": "", "setting": s["setting"], "time": s["time"], "lines": s["lines"][:2]} for s in scenes[:2]]
    title = re.sub(r"\s+", " ", str(data.get("title", ""))).strip()[:95]
    if not title:
        raise ValueError("missing title")
    if _bad(title):
        raise ValueError("unsuitable title")
    used_props = [l["prop"] for s in scenes for l in s["lines"] if l.get("prop")]
    tprop = str(data.get("thumbnail_prop", "")).strip().lower()
    ttext = re.sub(r"[^A-Za-z0-9' !?]", "", str(data.get("thumbnail_text", ""))).strip().upper()
    if not ttext:
        ttext = " ".join(title.split("|")[0].split()[:3]).upper()
    return {
        "title": title,
        "logline": str(data.get("logline", "")).strip()[:300] or title,
        "lesson": str(data.get("lesson", "")).strip()[:200],
        "description": str(data.get("description", "")).strip()[:1500] or f"A fun story from {config.CHANNEL_NAME}.",
        "tags": [str(t).strip()[:30] for t in data.get("tags", []) if str(t).strip()][:12],
        "thumbnail_text": " ".join(ttext.split()[:4]),
        "thumbnail_prop": tprop if tprop in PROPS else (used_props[0] if used_props else None),
        "scenes": scenes,
        "short": {"title": str(sh.get("title") or title)[:60], "scenes": short_scenes},
    }


BASE = "https://generativelanguage.googleapis.com/v1beta"
# models we never want (not text generators)
BAD_WORDS = ("image", "tts", "audio", "live", "embed", "exp", "thinking",
             "robotics", "computer", "learnlm", "gemma", "vision", "aqa")
ROUNDS = 4          # how many full passes over the model list
TIMEOUT = 150       # seconds per request (a 5-minute script is a long answer)


def _version_key(name):
    """gemini-2.5-flash -> (2, 5); used to prefer the newest model."""
    m = re.search(r"gemini-(\d+)(?:\.(\d+))?", name)
    return (int(m.group(1)), int(m.group(2) or 0)) if m else (0, 0)


def list_candidates(key):
    """Ask Google which models this key can use. Order: stable newest first,
    previews next, 'lite' models last (cheaper and usually less busy = good fallback)."""
    forced = os.getenv("GEMINI_MODEL", "").strip()
    if forced:
        return [forced.removeprefix("models/")]
    names = []
    try:
        r = requests.get(f"{BASE}/models", params={"pageSize": 200},
                         headers={"x-goog-api-key": key}, timeout=30)
        r.raise_for_status()
        for m in r.json().get("models", []):
            name = m.get("name", "").removeprefix("models/")
            if ("generateContent" in m.get("supportedGenerationMethods", [])
                    and "gemini" in name and "flash" in name
                    and not any(w in name for w in BAD_WORDS)):
                names.append(name)
    except Exception as e:
        print(f"[generate] could not list models: {e}")
    names.sort(key=lambda n: ("lite" in n, "preview" in n,
                              tuple(-x for x in _version_key(n)), n))
    return names or [config.GEMINI_MODEL]


def make_script(topic, fmt, cast, sparks, avoid_loglines):
    key = os.environ["GEMINI_API_KEY"]
    body = {
        "contents": [{"parts": [{"text": _prompt(topic, fmt, cast, sparks, avoid_loglines)}]}],
        "generationConfig": {"responseMimeType": "application/json", "temperature": 0.95, "maxOutputTokens": 20000},
    }
    allc = list_candidates(key)
    # keep the 4 best normal models + 2 'lite' fallbacks (lite is cheaper and usually less busy)
    candidates = [m for m in allc if "lite" not in m][:4] + [m for m in allc if "lite" in m][:2]
    print(f"[generate] models to try: {candidates}")
    dead = set()          # models that answered 404/403: skip them in later rounds
    last_err = None
    for rnd in range(1, ROUNDS + 1):
        alive = [m for m in candidates if m not in dead]
        if not alive:
            break
        for model in alive:
            url = f"{BASE}/models/{model}:generateContent"
            try:
                r = requests.post(url, json=body, headers={"x-goog-api-key": key}, timeout=TIMEOUT)
                if r.status_code in (404, 403):
                    dead.add(model)                        # gone or not allowed: never retry
                    last_err = f"{model}: HTTP {r.status_code}"
                    print(f"[generate] {last_err} (skipping this model)")
                    continue
                if r.status_code == 429 or r.status_code >= 500:
                    last_err = f"{model}: HTTP {r.status_code} (busy/quota)"
                    print(f"[generate] round {rnd}: {last_err}")
                    continue                               # try the next model
                r.raise_for_status()
                text = r.json()["candidates"][0]["content"]["parts"][0]["text"]
                text = text.strip().removeprefix("```json").removesuffix("```").strip()
                data = _validate(json.loads(text), cast)
                print(f"[generate] OK with model {model} (round {rnd})")
                return data
            except Exception as e:                         # timeout, bad JSON, network...
                last_err = f"{model}: {e}"
                print(f"[generate] round {rnd}: {last_err}")
        if rnd < ROUNDS:
            wait = 20 * rnd                                # 20s, 40s, 60s between rounds
            print(f"[generate] all busy, waiting {wait}s before round {rnd + 1}...")
            time.sleep(wait)
    raise RuntimeError(f"Gemini failed on all models. Last error: {last_err}")
