#!/usr/bin/env python3
"""One take of the narrator: Gemini 3.8 Flash TTS, voice Charon, Egyptian Arabic. Keeps the file exactly as it came back.

  python tools/gemini_voice.py SCRIPT.txt OUT.wav [--style STYLE.txt] [--voice Charon] [--preview]

The key comes from GOOGLE_API_KEY in this process only. tools/jobs.py puts it there from the pool on the Windows computer.
Exit codes: 0 done, 10 the key was refused (try the next one), 11 the allowance is used up (stop, don't hop accounts), 12 anything else.
"""
import argparse, base64, json, os, re, sys, urllib.error, urllib.request, wave
from pathlib import Path

URL, MODEL, RATE = "https://generativelanguage.googleapis.com/v1beta/interactions", "gemini-3.8-flash-tts", 24000
STYLE = "Native Cairo Egyptian colloquial Arabic, Egyptian male storyteller talking naturally to a friend. Egyptian pronunciation, conversational rhythm, restrained suspense. Speak only the supplied words."
BAD_KEY = ("api_key_invalid", "api key not valid", "unauthenticated", "invalid api key", "api key expired")
SPENT = ("resource_exhausted", "quota", "rate limit")


def stop(code, text): print(re.sub(r"(?:AQ\.|AIza)[A-Za-z0-9_-]+", "<hidden>", text)[:600]); sys.exit(code)

def ask(script, style, voice, key):
    body = {"model": MODEL, "input": [{"type": "user_input", "content": [{"type": "text", "text": script, "annotations": [{"type": "speech_metadata", "style": style}]}]}],
            "response_format": {"type": "audio", "mime_type": "audio/l16", "sample_rate": RATE}, "generation_config": {"speech_config": [{"voice": voice}]}}
    req = urllib.request.Request(URL, json.dumps(body).encode(), {"Content-Type": "application/json", "x-goog-api-key": key})
    try:
        with urllib.request.urlopen(req, timeout=240) as reply: return 200, reply.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as err: return err.code, err.read().decode("utf-8", "replace")
    except (urllib.error.URLError, TimeoutError, OSError) as err: stop(12, f"No answer from Google: {type(err).__name__}")

def sound(value):
    """Every piece of audio in the reply, in order."""
    if isinstance(value, dict):
        if value.get("type") == "audio" and isinstance(value.get("data"), str): yield base64.b64decode(value["data"])
        else:
            for part in value.values(): yield from sound(part)
    elif isinstance(value, list):
        for part in value: yield from sound(part)

def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("script", type=Path); p.add_argument("out", type=Path); p.add_argument("--style", type=Path); p.add_argument("--voice", default="Charon"); p.add_argument("--preview", action="store_true", help="the first two paragraphs only"); a = p.parse_args()
    if a.out.exists(): print("That take exists. Listen to it, or choose a new name."); return 0
    key = os.environ.get("GOOGLE_API_KEY") or stop(12, "GOOGLE_API_KEY isn't set in this process")
    script = a.script.read_text(encoding="utf-8-sig").strip(); script = "\n\n".join(script.split("\n\n")[:2]) if a.preview else script
    style = a.style.read_text(encoding="utf-8-sig").strip() if a.style else STYLE; code, text = ask(script, style, a.voice, key)
    if code == 400 and a.style and not any(x in text.lower() for x in BAD_KEY): print("The long direction was refused, so this take uses the short one."); code, text = ask(script, STYLE, a.voice, key)
    low = text.lower()
    if code != 200 and any(x in low for x in BAD_KEY): stop(10, "The key was refused.")
    if code == 429 or code != 200 and any(x in low for x in SPENT): stop(11, "The allowance is used up for now. Wait for it to come back.")
    if code != 200: stop(12, f"Google answered {code}: {text}")
    data = b"".join(sound(json.loads(text)))
    if not data: stop(12, "The reply had no sound in it.")
    a.out.parent.mkdir(parents=True, exist_ok=True); part = a.out.with_suffix(".part")
    if data.startswith(b"RIFF"): part.write_bytes(data)
    else:
        with wave.open(str(part), "wb") as f: f.setnchannels(1); f.setsampwidth(2); f.setframerate(RATE); f.writeframes(data)
    part.rename(a.out); print(f"Recorded {a.out.name}"); return 0

if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
