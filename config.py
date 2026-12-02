"""All settings in one place. Most can be overridden with environment variables."""
import os

CHANNEL_NAME = "Tiny Rainbow Kids"

# ---------------------------------------------------------------- characters
# Two recurring HOSTS (kids learn to recognise them) + one rotating GUEST per episode (variety).
HOSTS = [
    {"id": "benny", "name": "Benny", "species": "bear", "bio": "kind, gentle and a little clumsy; loves honey, hugs and helping"},
    {"id": "lily", "name": "Lily", "species": "bunny", "bio": "curious, clever and full of energy; loves carrots and asking questions"},
]
GUESTS = [
    {"id": "dotty", "name": "Dotty", "species": "duck", "bio": "cheerful; loves splashing in puddles and quacking jokes"},
    {"id": "mimi", "name": "Mimi", "species": "cat", "bio": "gentle and a little shy; loves music and cozy corners"},
    {"id": "pip", "name": "Pip", "species": "panda", "bio": "sleepy and funny; loves bamboo snacks and big yawns"},
    {"id": "rosie", "name": "Rosie", "species": "pig", "bio": "playful and brave; loves dancing and trying new things"},
]

# ---------------------------------------------------------------- episode formats (rotated so videos differ)
# weight, music mood, instructions for the writer
FORMATS = {
    "story": (3, "happy",
              "A STORY episode with a complete narrative: warm hello and a goal (3 scenes) -> a journey with two gentle "
              "obstacles solved by teamwork and clever thinking, with learning moments (6-8 scenes) -> happy ending, a clear "
              "kind lesson and goodbye (3 scenes)."),
    "song": (2, "party",
             "A SING-ALONG episode: 3 or 4 short songs/chants about the topic. Each song is 4-6 short rhyming lines with a "
             "repeated chorus line (mark every sung line with \"song\": true). Between songs add short chatty scenes that "
             "explain and invite the child to join in (use \"pause\"). End with everyone dancing."),
    "game": (2, "happy",
             "A GUESSING-GAME episode: 5-6 mini games like 'Which one is the ...?'. For each, one line asks the question and "
             "shows 2 or 3 objects with \"choices\" and the correct \"answer\", with \"pause\": 2.5 so the child can answer; "
             "the next line celebrates the answer and teaches one fact. Keep a simple story frame (a rainy day game show, "
             "a picnic quiz...)."),
    "learn": (2, "happy",
              "A LEARNING episode about the topic, step by step: introduce each new thing with a prop, count or name it "
              "twice (repetition), ask the child to repeat with \"pause\", then review everything at the end."),
    "bedtime": (1, "calm",
                "A CALM BEDTIME story: night or evening scenes (settings night, room, snow), slow gentle sentences, soft "
                "feelings, a small cozy problem, and everyone falling asleep at the end. Few jumps, mostly 'none', 'nod' or 'wave'."),
}

# ---------------------------------------------------------------- topics and creative sparks (anti-repetition)
TOPICS = [
    "learning colors", "counting from 1 to 10", "farm animals and their sounds", "shapes around us",
    "good manners and saying thank you", "brushing teeth every day", "the days of the week", "sharing with friends",
    "ocean animals", "fruits and vegetables", "the four seasons", "kind words and helping others",
    "baby animals and their mommies", "the weather: sun, rain and snow", "zoo animals", "being brave and trying new things",
    "making a new friend", "cleaning up our toys", "counting stars at night", "a birthday surprise",
    "saying sorry and forgiving", "washing hands before eating", "the five senses", "feelings: happy, sad, angry, calm",
    "big and small, up and down", "healthy snacks", "the alphabet A to F", "going to the doctor without fear",
    "recycling and keeping nature clean", "waiting for our turn", "insects in the garden", "what grows in a garden",
    "transport: cars, boats and planes", "different homes animals live in", "counting from 10 to 20", "rhyming words",
]
BEDTIME_TOPICS = ["getting ready for bed", "counting sleepy stars", "a goodnight walk around the garden",
                  "the moon says goodnight", "a lullaby for a little duckling", "saying goodnight to everyone we love"]
SPARKS = [
    "a lost balloon", "a mysterious seed that grows", "a picnic interrupted by rain", "a shy new neighbour arrives",
    "a treasure map made of crayons", "a tiny stage show", "baking a cake together", "a baby bird that needs help",
    "building a sandcastle", "a snowman that needs a nose", "a talking rainbow", "a lost mitten", "a magic paintbrush",
    "a very hiccupy afternoon", "a trip in a cardboard boat", "a missing sock", "a firefly lantern parade",
    "a puddle jumping contest", "a kite that will not fly", "a quiet library day", "a bubble-blowing contest",
]
BAD_WORDS = ["kill", "die", "dead", "death", "blood", "gun", "weapon", "hate", "stupid", "idiot", "shut up", "damn", "hell",
             "monster", "ghost", "scary", "nightmare"]

GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")   # only a fallback; the code auto-detects models

# ---------------------------------------------------------------- YouTube
PRIVACY = os.getenv("PRIVACY", "private")   # private | unlisted | public
CATEGORY_ID = "27"                           # Education
MADE_FOR_KIDS = True
MIN_HOURS_BETWEEN_RUNS = 6
CORE_TAGS = ["cartoons for kids", "learning videos for kids", "kids songs", "preschool learning", "toddler learning"]
HASHTAGS = "#kidsvideos #learningforkids #cartoonsforkids"

OUT_DIR = "out"
HISTORY_FILE = "history.json"
IDEAS_FILE = "ideas.txt"      # your own ideas, one per line: they are used first (your original spin on the channel)
