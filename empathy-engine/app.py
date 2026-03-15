from flask import Flask, request, jsonify, send_file, render_template
import os, re, uuid, math, struct, wave

app = Flask(__name__)
OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "outputs")
os.makedirs(OUTPUT_DIR, exist_ok=True)

# ── optional TTS imports ──────────────────────────────────────
try:
    from gtts import gTTS
    HAS_GTTS = True
except:
    HAS_GTTS = False

try:
    from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
    _vader = SentimentIntensityAnalyzer()
    HAS_VADER = True
except:
    HAS_VADER = False

# ── emotion profiles ─────────────────────────────────────────
EMOTIONS = {
    "joyful":     {"label":"Joyful",     "emoji":"😄","color":"#FFD93D","desc":"Bright, energetic delivery",    "rate":1.20,"pitch":1.15,"vol":1.10,"pause":0.7,"keys":["amazing","wonderful","fantastic","love","best","excellent","happy","joy","excited"]},
    "positive":   {"label":"Positive",   "emoji":"🙂","color":"#5dde7e","desc":"Warm, friendly delivery",        "rate":1.05,"pitch":1.05,"vol":1.00,"pause":0.9,"keys":["good","nice","thanks","helpful","glad","pleased"]},
    "neutral":    {"label":"Neutral",    "emoji":"😐","color":"#8a8fa8","desc":"Clear, measured delivery",       "rate":1.00,"pitch":1.00,"vol":1.00,"pause":1.0,"keys":[]},
    "inquisitive":{"label":"Inquisitive","emoji":"🤔","color":"#38d4f5","desc":"Curious, rising inflection",     "rate":0.95,"pitch":1.10,"vol":0.95,"pause":1.2,"keys":["why","how","what","when","wonder","curious","perhaps","maybe"]},
    "concerned":  {"label":"Concerned",  "emoji":"😟","color":"#f5a055","desc":"Slower, empathetic tone",        "rate":0.88,"pitch":0.92,"vol":0.95,"pause":1.3,"keys":["worry","concern","problem","sorry","afraid","fear","trouble"]},
    "frustrated": {"label":"Frustrated", "emoji":"😤","color":"#ff4458","desc":"Tense, deliberate pacing",       "rate":0.82,"pitch":0.88,"vol":1.15,"pause":1.4,"keys":["angry","frustrated","terrible","awful","horrible","worst","hate","failed"]},
    "surprised":  {"label":"Surprised",  "emoji":"😮","color":"#d070ff","desc":"Sharp pitch jump, breathless",   "rate":1.15,"pitch":1.20,"vol":1.05,"pause":0.6,"keys":["wow","unbelievable","incredible","shocking","unexpected"]},
    "calm":       {"label":"Calm",       "emoji":"😌","color":"#5acca4","desc":"Slow, soothing, reassuring",     "rate":0.88,"pitch":0.95,"vol":0.90,"pause":1.5,"keys":["relax","calm","peace","gentle","quiet","breathe","steady","ease"]},
}

def detect_emotion(text):
    tl = text.lower()
    # keyword scoring
    scores = {e: sum(1 for k in p["keys"] if k in tl) for e, p in EMOTIONS.items()}
    best_kw = max(scores, key=scores.get)

    # sentiment
    if HAS_VADER:
        vs = _vader.polarity_scores(text)
        compound = vs["compound"]
    else:
        pos = sum(1 for w in ["good","great","love","happy","best","amazing"] if w in tl)
        neg = sum(1 for w in ["bad","hate","awful","terrible","sad","angry"] if w in tl)
        compound = (pos - neg) / max(pos + neg, 1)

    hasQ = "?" in text
    hasEx = "!" in text

    if scores[best_kw] > 0:
        emotion = best_kw
    elif hasQ and compound > 0.2:   emotion = "inquisitive"
    elif hasEx and compound > 0.5:  emotion = "joyful"
    elif compound >= 0.5:           emotion = "joyful"
    elif compound >= 0.1:           emotion = "positive"
    elif compound <= -0.5:          emotion = "frustrated"
    elif compound <= -0.1:          emotion = "concerned"
    elif hasQ:                      emotion = "inquisitive"
    else:                           emotion = "neutral"

    p = EMOTIONS[emotion]
    intensity = min(abs(compound) * 1.5 + scores[emotion] * 0.1, 1.0)
    scale = 0.5 + intensity * 0.5

    return {
        "emotion": emotion,
        "label": p["label"], "emoji": p["emoji"], "color": p["color"],
        "description": p["desc"],
        "intensity": round(intensity, 3),
        "intensity_pct": round(intensity * 100),
        "vader_compound": round(compound, 4),
        "vocal_params": {
            "rate":  round(1 + (p["rate"]  - 1) * scale, 3),
            "pitch": round(1 + (p["pitch"] - 1) * scale, 3),
            "volume":round(1 + (p["vol"]   - 1) * scale, 3),
            "pause_factor": p["pause"],
        }
    }

def make_audio(text, emotion_data):
    uid = uuid.uuid4().hex[:8]
    vp  = emotion_data["vocal_params"]

    # 1. gTTS – real speech via Google
    if HAS_GTTS:
        try:
            path = os.path.join(OUTPUT_DIR, f"out_{uid}.mp3")
            gTTS(text=text, lang="en", slow=(vp["rate"] < 0.88)).save(path)
            if os.path.exists(path) and os.path.getsize(path) > 0:
                return f"out_{uid}.mp3"
        except Exception as e:
            print(f"gTTS error: {e}")

    # 2. pure-Python tone WAV (always works)
    return _make_tone(uid, emotion_data)

def _make_tone(uid, ed):
    vp = ed["vocal_params"]
    emotion = ed["emotion"]
    freq_map = {"joyful":523,"positive":440,"neutral":330,"inquisitive":392,
                "concerned":294,"frustrated":262,"surprised":587,"calm":294}
    base = freq_map.get(emotion, 330) * vp["pitch"]
    SR, dur = 22050, 3.0
    n = int(SR * dur)
    samples = []
    for i in range(n):
        t = i / SR
        env = min(t/0.1, 1.0) * min((dur-t)/0.3, 1.0)
        w = math.sin(2*math.pi*base*t) + 0.3*math.sin(2*math.pi*base*2*t)
        samples.append(max(-32767, min(32767, int(w/1.3 * env * 16000 * vp["volume"]))))
    path = os.path.join(OUTPUT_DIR, f"out_{uid}.wav")
    with wave.open(path, "w") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes(struct.pack(f"<{n}h", *samples))
    return f"out_{uid}.wav"

# ── routes ────────────────────────────────────────────────────
@app.route("/")
def index():
    return render_template("index.html",
        emotions=EMOTIONS, has_gtts=HAS_GTTS, has_vader=HAS_VADER)

@app.route("/analyze", methods=["POST"])
def analyze():
    text = (request.json or {}).get("text","").strip()
    if not text: return jsonify({"error":"No text"}), 400
    ed = detect_emotion(text)
    return jsonify({"emotion": ed})

@app.route("/synthesize", methods=["POST"])
def synthesize():
    text = (request.json or {}).get("text","").strip()
    if not text: return jsonify({"error":"No text"}), 400
    ed = detect_emotion(text)
    fname = make_audio(text, ed)
    return jsonify({"emotion": ed, "audio_url": f"/audio/{fname}"})

@app.route("/audio/<fname>")
def audio(fname):
    if not re.match(r'^[\w.\-]+$', fname): return "bad", 400
    path = os.path.join(OUTPUT_DIR, fname)
    if not os.path.exists(path): return "not found", 404
    mime = "audio/mpeg" if fname.endswith(".mp3") else "audio/wav"
    return send_file(path, mimetype=mime)

if __name__ == "__main__":
    print("\n🎙  Empathy Engine")
    print(f"   gTTS  : {'✅' if HAS_GTTS  else '❌  pip install gtts'}")
    print(f"   VADER : {'✅' if HAS_VADER else '❌  pip install vaderSentiment'}")
    print("\n   ➜  http://127.0.0.1:5000\n")
    app.run(debug=False, host="127.0.0.1", port=5000)
