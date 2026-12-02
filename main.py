"""One full cycle: episode script -> animated long video (4-5 min) + animated Short -> upload -> save history."""
import argparse
import copy
import json
import os
import random
import shutil
from datetime import datetime, timedelta, timezone

import animator
import config
import generate


def load_history():
    if os.path.exists(config.HISTORY_FILE):
        with open(config.HISTORY_FILE, encoding="utf-8") as f:
            return json.load(f)
    return []


def save_history(history):
    with open(config.HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, indent=2)


def read_ideas(history):
    """Your own ideas (ideas.txt) come first: they are the original touch of the channel."""
    if not os.path.exists(config.IDEAS_FILE):
        return None
    used = {h.get("topic") for h in history}
    with open(config.IDEAS_FILE, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and line not in used:
                return line
    return None


def pick_format(history):
    last = [h.get("format") for h in history[-2:]]
    pool = [(k, v[0]) for k, v in config.FORMATS.items() if k not in last[-1:]]
    names, weights = zip(*pool)
    return random.choices(names, weights=weights)[0]


def pick_topic(history, fmt):
    idea = read_ideas(history)
    if idea:
        return idea
    pool = config.BEDTIME_TOPICS if fmt == "bedtime" else config.TOPICS
    recent = [h.get("topic") for h in history[-(len(pool) - 1):]] if len(pool) > 1 else []
    fresh = [t for t in pool if t not in recent]
    return random.choice(fresh or pool)


def pick_cast(history):
    last_guest = history[-1].get("guest") if history else None
    guests = [g for g in config.GUESTS if g["id"] != last_guest] or config.GUESTS
    guest = random.choice(guests)
    return config.HOSTS + [guest], guest["id"]


def ts(sec):
    sec = int(sec)
    return f"{sec // 60}:{sec % 60:02d}"


def build_description(script, chapters):
    parts = [script["description"].strip()]
    if script.get("lesson"):
        parts.append(f"Today's little lesson: {script['lesson']}")
    if len(chapters) >= 3:
        parts.append("Chapters:\n" + "\n".join(f"{ts(t)} {name}" for t, name in chapters))
    parts.append(f"{config.CHANNEL_NAME} makes fun, gentle learning videos for toddlers and preschoolers: stories, songs, "
                 "counting, colors and good habits. Ask a grown-up to press Subscribe for new videos.")
    parts.append("Made for kids. Animated with the help of AI tools.")
    parts.append(config.HASHTAGS)
    return "\n\n".join(parts)[:4800]


def build_tags(script):
    tags, total = [], 0
    for t in script["tags"] + config.CORE_TAGS:
        t = t.strip().lower()
        if t and t not in tags and total + len(t) + 1 <= 450:
            tags.append(t)
            total += len(t) + 1
    return tags


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="make the videos but do NOT upload")
    ap.add_argument("--force", action="store_true", help="ignore the double-run protection")
    args = ap.parse_args()

    history = load_history()
    if history and not args.force and not args.dry_run:
        last = datetime.fromisoformat(history[-1]["time"])
        if datetime.now(timezone.utc) - last < timedelta(hours=config.MIN_HOURS_BETWEEN_RUNS):
            print("Last run was too recent. Skipping. (use --force to override)")
            return

    fmt = pick_format(history)
    topic = pick_topic(history, fmt)
    cast, guest_id = pick_cast(history)
    sparks = random.sample(config.SPARKS, 2)
    print(f"Format: {fmt} | Topic: {topic} | Guest: {guest_id} | Sparks: {sparks}")
    script = generate.make_script(topic, fmt, cast, sparks, [h.get("logline", "") for h in history if h.get("logline")])
    n_lines = sum(len(s["lines"]) for s in script["scenes"])
    print(f"Title: {script['title']} | {len(script['scenes'])} scenes, {n_lines} lines")

    shutil.rmtree(config.OUT_DIR, ignore_errors=True)
    os.makedirs(config.OUT_DIR)
    seed = random.randint(1, 10**6)
    mood = config.FORMATS[fmt][1]
    long_path = os.path.join(config.OUT_DIR, "long.mp4")
    short_path = os.path.join(config.OUT_DIR, "short.mp4")
    thumb = os.path.join(config.OUT_DIR, "thumb.jpg")

    hook = script["title"].split("|")[0].strip() or script["title"]
    info = animator.render_video(copy.deepcopy(script["scenes"]), cast, hook, "long", long_path,
                                 os.path.join(config.OUT_DIR, "work_long"), (1280, 720), (1920, 1080), seed,
                                 mood=mood, outro_text="See you next time!")
    print(f"Long video: {info['duration'] / 60:.1f} minutes")
    animator.render_video(copy.deepcopy(script["short"]["scenes"]), cast, script["short"]["title"], "short", short_path,
                          os.path.join(config.OUT_DIR, "work_short"), (720, 1280), (1080, 1920), seed + 7,
                          mood=mood, outro_text="More fun soon!")
    first = script["scenes"][0]
    animator.render_thumbnail(first["setting"], first["time"], cast, script["thumbnail_text"], script["thumbnail_prop"], thumb, seed)
    for d in ("work_long", "work_short"):
        shutil.rmtree(os.path.join(config.OUT_DIR, d), ignore_errors=True)

    if args.dry_run:
        print(f"Dry run finished. Files are in ./{config.OUT_DIR}/")
        print(build_description(script, info["chapters"]))
        return

    import upload  # imported here so --dry-run works without the Google libraries
    desc = build_description(script, info["chapters"])
    tags = build_tags(script)
    entry = {"time": datetime.now(timezone.utc).isoformat(), "topic": topic, "format": fmt, "guest": guest_id,
             "title": script["title"], "logline": script["logline"], "privacy": config.PRIVACY}

    print("Uploading long video...")
    entry["long_id"] = upload.upload(long_path, script["title"], desc, tags, "long", thumbnail=thumb)
    history.append(entry)
    save_history(history)

    print("Uploading Short...")
    short_desc = f"{script['description'].strip()}\n\nWatch the full episode on {config.CHANNEL_NAME}. Made for kids. Animated with the help of AI tools."
    try:
        entry["short_id"] = upload.upload(short_path, script["short"]["title"], short_desc, tags, "short")
    except Exception as e:
        print(f"Short upload failed: {e}")
    save_history(history)
    print("All done.")


if __name__ == "__main__":
    main()
