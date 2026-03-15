# 🎙️ Empathy Engine

> **Emotionally Intelligent Text-to-Speech** — A service that dynamically modulates synthesized speech based on the detected emotional content of input text.

---

## 🌟 What It Does

The Empathy Engine bridges the gap between robotic TTS and genuinely expressive, human-like audio. Instead of a flat, monotonic voice, it:

1. **Detects emotion** in your text (8 granular categories with intensity scaling)
2. **Maps the emotion** to a precise vocal parameter configuration
3. **Generates audio** with modulated rate, pitch, volume, and pacing
4. **Produces SSML markup** for advanced TTS engines

---

## 🧠 Emotion Detection: 8 Granular States

| Emotion | Emoji | Rate | Pitch | Volume | Description |
|---------|-------|------|-------|--------|-------------|
| Joyful | 😄 | 1.20× | 1.15× | 1.10× | Fast, high, loud — excited energy |
| Positive | 🙂 | 1.05× | 1.05× | 1.00× | Warm, pleasant, friendly |
| Neutral | 😐 | 1.00× | 1.00× | 1.00× | Clear, measured, professional |
| Inquisitive | 🤔 | 0.95× | 1.10× | 0.95× | Rising inflection, curious |
| Concerned | 😟 | 0.88× | 0.92× | 0.95× | Slower, lower, empathetic |
| Frustrated | 😤 | 0.82× | 0.88× | 1.15× | Clipped, tense, deliberate |
| Surprised | 😮 | 1.15× | 1.20× | 1.05× | Sharp pitch jump, breathless |
| Calm | 😌 | 0.88× | 0.95× | 0.90× | Slow, soothing, reassuring |

---

## ⚡ Intensity Scaling (Bonus Feature)

The degree of vocal modulation scales with emotional intensity:

```
"This is good."         → Positive · Intensity: 30% → slight pitch/rate nudge
"This is AMAZING!!!"    → Joyful · Intensity: 95% → full modulation applied
```

Intensity is computed from VADER's compound score + keyword density, then interpolated:

```python
modulated_rate = 1.0 + (base_rate - 1.0) * intensity_scale
```

---

## 🗺️ Emotion-to-Voice Mapping Logic

The detection pipeline runs in three stages:

### Stage 1: Keyword Matching
Each emotion profile carries a curated keyword list. Matches boost that emotion's score.

### Stage 2: VADER Sentiment Analysis
VADER's compound score (−1.0 to +1.0) determines polarity. Combined with punctuation analysis (`?` → inquisitive, `!` → surprised/joyful):

```
compound ≥ 0.6  → Joyful (with !) or Positive
compound ≥ 0.1  → Positive
compound ≤ −0.6 → Frustrated
compound ≤ −0.2 → Concerned
has "?"         → Inquisitive
otherwise       → Neutral
```

### Stage 3: Intensity Scaling
Final parameters are scaled by intensity factor (0.5–1.0), ensuring subtle emotions get subtle modulation.

---

## 🏗️ Project Structure

```
empathy-engine/
├── app.py              ← Flask web server + core logic
├── cli.py              ← Command-line interface
├── requirements.txt    ← Dependencies
├── README.md
├── templates/
│   └── index.html      ← Web UI (dark, minimal design)
└── outputs/            ← Generated audio files (auto-created)
```

---

## 🚀 Setup & Installation

### Prerequisites
- Python 3.8+
- pip

### 1. Clone and install
```bash
git clone https://github.com/YOUR_USERNAME/empathy-engine.git
cd empathy-engine
pip install -r requirements.txt
```

### 2. (Optional) Download TextBlob corpora
```bash
python -m textblob.download_corpora
```

### 3. Run the web app
```bash
python app.py
```
Then open [http://localhost:5000](http://localhost:5000) in your browser.

---

## 💻 CLI Usage

### Single text
```bash
python cli.py "This is absolutely amazing! I can't believe it!"
```

### Interactive mode
```bash
python cli.py --interactive
```

### Demo mode (no arguments)
```bash
python cli.py
```

### Show SSML output
```bash
python cli.py --ssml "Could you help me understand this?"
```

### Analysis only (skip audio)
```bash
python cli.py --no-audio "The quarterly report is ready."
```

---

## 🔌 API Reference

### `POST /analyze`
Analyze text and return emotion data + SSML (no audio generated).

**Request:**
```json
{ "text": "This is wonderful news!" }
```

**Response:**
```json
{
  "emotion": {
    "emotion": "joyful",
    "label": "Joyful",
    "emoji": "😄",
    "color": "#FFD93D",
    "intensity": 0.82,
    "intensity_pct": 82,
    "vocal_params": {
      "rate": 1.18,
      "pitch": 1.12,
      "volume": 1.08,
      "pause_factor": 0.7
    }
  },
  "ssml": "<speak><prosody rate=\"fast\" pitch=\"+15%\">...</prosody></speak>"
}
```

### `POST /synthesize`
Full pipeline: emotion detection + audio generation.

**Response:** Same as `/analyze` plus `"audio_url": "/audio/empathy_abc123.wav"`

### `GET /audio/<filename>`
Serve a generated audio file.

---

## 🎁 Bonus Features Implemented

- ✅ **8 Granular Emotions** (far beyond 3-category baseline)
- ✅ **Intensity Scaling** — modulation scales with emotional strength
- ✅ **Web Interface** — dark, polished UI with embedded audio player
- ✅ **SSML Generation** — full markup with prosody, emphasis, pauses
- ✅ **Graceful Fallback** — works with pyttsx3, gTTS, or a synthetic demo tone
- ✅ **REST API** — fully documented JSON endpoints

---

## 🔧 TTS Engine Priority

The engine tries TTS backends in this order:

1. **pyttsx3** (offline, fast, installs with `pip install pyttsx3`)
2. **gTTS** (Google, requires internet, higher quality)
3. **Demo tone** (pure Python WAV synthesis — no dependencies needed)

---

## 📝 Design Notes

**Why VADER over transformers?**  
VADER is fast, dependency-light, and performs extremely well on short social/conversational text — exactly the use case here. For production, swap in `cardiffnlp/twitter-roberta-base-sentiment` from HuggingFace for higher accuracy.

**Why keyword boosting on top of VADER?**  
VADER excels at polarity but conflates emotions. "Wow, unexpected!" and "I'm furious!" both score high-intensity negative — keyword matching disambiguates them into `surprised` vs `frustrated`.

**Why intensity scaling?**  
A flat mapping produces jarring results. "Good" and "ABSOLUTELY AMAZING!!!" both map to "Joyful" — but their vocal delivery should differ dramatically. Scaling deviation from baseline by intensity factor creates proportional, natural-sounding modulation.

---

## 📄 License

MIT
