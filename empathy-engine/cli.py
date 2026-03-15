#!/usr/bin/env python3
"""
Empathy Engine — CLI Interface
Usage: python cli.py "Your text here"
       python cli.py --interactive
"""

import sys
import os
import argparse

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import EmotionDetector, build_ssml, generate_audio, EMOTION_PROFILES
from app import PYTTSX3_AVAILABLE, GTTS_AVAILABLE, VADER_AVAILABLE

RESET = "\033[0m"
BOLD = "\033[1m"
COLORS = {
    "joyful":     "\033[93m",   # yellow
    "positive":   "\033[92m",   # green
    "neutral":    "\033[37m",   # grey
    "inquisitive":"\033[96m",   # cyan
    "concerned":  "\033[33m",   # orange
    "frustrated": "\033[91m",   # red
    "surprised":  "\033[95m",   # magenta
    "calm":       "\033[32m",   # dark green
}

def print_banner():
    print(f"""
{BOLD}╔══════════════════════════════════════════╗
║   🎙️   EMPATHY ENGINE  v1.0              ║
║   Emotionally Intelligent TTS            ║
╚══════════════════════════════════════════╝{RESET}
""")

def display_result(text: str, result: dict, audio_path: str = None):
    emotion = result["emotion"]
    color = COLORS.get(emotion, "")
    
    print(f"\n{BOLD}━━━ ANALYSIS RESULT ━━━━━━━━━━━━━━━━━━━━━━{RESET}")
    print(f"  Input  : \"{text[:60]}{'...' if len(text)>60 else ''}\"")
    print(f"  Emotion: {color}{BOLD}{result['emoji']} {result['label']}{RESET}  [{result['description']}]")
    print(f"  Intensity: {'█' * int(result['intensity_pct'] / 10)}{'░' * (10 - int(result['intensity_pct'] / 10))} {result['intensity_pct']}%")
    
    vp = result["vocal_params"]
    print(f"\n{BOLD}  Vocal Parameters:{RESET}")
    print(f"    Rate    : {vp['rate']:.2f}x  {'▶▶' if vp['rate'] > 1.05 else '▶◀' if vp['rate'] < 0.95 else '▶'}")
    print(f"    Pitch   : {vp['pitch']:.2f}x  {'↑' if vp['pitch'] > 1.05 else '↓' if vp['pitch'] < 0.95 else '→'}")
    print(f"    Volume  : {vp['volume']:.2f}x  {'🔊' if vp['volume'] > 1.05 else '🔉' if vp['volume'] < 0.95 else '🔈'}")
    print(f"    Pauses  : {vp['pause_factor']:.1f}x")
    
    if audio_path:
        print(f"\n{BOLD}  Audio saved: {color}{audio_path}{RESET}")
    
    print(f"{BOLD}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━{RESET}\n")


def process_text(text: str, detector: EmotionDetector, save_audio: bool = True) -> dict:
    result = detector.detect(text)
    
    audio_path = None
    if save_audio:
        filename = generate_audio(text, result)
        from app import OUTPUT_DIR
        audio_path = os.path.join(OUTPUT_DIR, filename)
    
    display_result(text, result, audio_path)
    return result


def main():
    print_banner()
    
    parser = argparse.ArgumentParser(
        description="Empathy Engine — Emotionally modulated TTS"
    )
    parser.add_argument("text", nargs="?", help="Text to synthesize")
    parser.add_argument("--interactive", "-i", action="store_true",
                        help="Run in interactive mode")
    parser.add_argument("--no-audio", action="store_true",
                        help="Skip audio generation (analysis only)")
    parser.add_argument("--ssml", action="store_true",
                        help="Print generated SSML markup")
    args = parser.parse_args()
    
    detector = EmotionDetector()
    
    print(f"  VADER NLP: {'✅' if VADER_AVAILABLE else '❌ (install vaderSentiment)'}")
    print(f"  pyttsx3:   {'✅' if PYTTSX3_AVAILABLE else '❌ (install pyttsx3)'}")
    print(f"  gTTS:      {'✅' if GTTS_AVAILABLE else '❌ (install gtts)'}")
    
    if args.interactive:
        print("\n  Interactive mode. Type your text and press Enter. (Ctrl+C to quit)\n")
        while True:
            try:
                text = input("  > ").strip()
                if not text:
                    continue
                result = process_text(text, detector, not args.no_audio)
                if args.ssml:
                    print(build_ssml(text, result))
            except (KeyboardInterrupt, EOFError):
                print("\n\n  Goodbye! 👋\n")
                break
    elif args.text:
        result = process_text(args.text, detector, not args.no_audio)
        if args.ssml:
            print(build_ssml(args.text, result))
    else:
        # Demo mode
        print("\n  Running demo with sample texts...\n")
        samples = [
            "This is absolutely amazing! I can't believe how wonderful this turned out!",
            "Why does this keep happening? I'm so frustrated with this broken system.",
            "The quarterly report is available for review.",
            "Could you help me understand why this might not be working?",
            "Oh wow, I never expected that! What a surprise!",
            "Please take a deep breath and relax. Everything is going to be okay.",
        ]
        for text in samples:
            process_text(text, detector, not args.no_audio)
            input("  [Press Enter for next sample]")


if __name__ == "__main__":
    main()
