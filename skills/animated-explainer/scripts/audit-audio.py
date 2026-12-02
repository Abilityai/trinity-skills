#!/usr/bin/env python3
"""
audit-audio — a pair of ears on a voiced export, before a person hears it.

    python3 audit-audio.py film_voiced.mp4 [--env /path/.env] [--model NAME] [-o audit.md]

The agent that builds these films cannot hear. Levels, onsets and gaps can be measured, and
the skill measures them — but a word cut off mid-syllable, a click on the end of a line, a
bed that fights the voice or the wrong mood are heard, not measured. Several of the traps in
reference.md were found by a listener after the measurements had all passed.

This sends the export's sound (a small MP3 proxy) to a Gemini model, which takes audio
natively, with a fixed rubric, and writes the answer next to the film. Treat it as a
reviewer's notes, not a verdict: fix what is plainly broken, check each claim against a
measurement before changing the mix, and pass the taste calls on to the person.

Optional: needs GEMINI_API_KEY (environment, --env, or a .env in the cwd). Without it this
step is skipped — say so when delivering; do not claim the sound was checked by ear.
No pip packages. Requires ffmpeg on PATH.
"""
import argparse
import base64
import json
import os
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

RUBRIC = """You are reviewing the SOUND of an animated explainer video: a synthetic or recorded narrator, line by line, sometimes over a music bed. Listen to all of it.
The maker cannot hear their own mix and wants a candid technical review. Give timestamps (m:ss) for everything.

Report each instance of:
1. Narration lines that are clipped: a first or last word cut off, a word ending mid-syllable, a breath chopped.
2. Clicks, chirps, pops or other artifacts, especially at the very end of a spoken line.
3. Lines that run into each other with no breathing room, or gaps that feel like dead air.
4. Lines that sound rushed or sped up compared with their neighbours, or a change of voice character between lines.
5. Mispronounced words, names or numbers, and any line where the read stresses the wrong word.
6. Music: fighting the voice, rising and falling between phrases (pumping), abrupt entrances or exits, wrong mood for an explainer.
7. Overall balance: is the voice always clearly intelligible? Any passage too quiet or too loud?

Then: the three changes that would improve this mix the most.
Be specific and brief. Do not praise. If something is fine, do not mention it."""


def load_env(path):
    p = Path(path)
    if not p.exists():
        return
    for line in p.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, _, v = line.partition("=")
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("media", help="the voiced MP4 (or any audio file)")
    ap.add_argument("--env", default=None, help="path to a .env with GEMINI_API_KEY")
    ap.add_argument("--model", default=None, help="Gemini model id (default: $GEMINI_AUDIT_MODEL or gemini-4-neon)")
    ap.add_argument("-o", "--out", default=None, help="where to write the notes (default: <media>.audit.md)")
    args = ap.parse_args()

    if args.env:
        load_env(args.env)
    load_env(Path.cwd() / ".env")
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        sys.exit("GEMINI_API_KEY not set — the listening audit is skipped. Deliver on measurements only and say the mix was not checked by ear.")
    model = args.model or os.environ.get("GEMINI_AUDIT_MODEL", "gemini-4-neon")
    media = Path(args.media)
    if not media.exists():
        sys.exit(f"not found: {media}")

    with tempfile.TemporaryDirectory() as td:
        proxy = Path(td) / "proxy.mp3"
        for rate in ("96k", "48k", "32k"):   # stay under the inline size limit on a long film
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(media), "-vn", "-ac", "2", "-b:a", rate, str(proxy)], check=True)
            if proxy.stat().st_size < 19e6:
                break
        else:
            sys.exit(f"audio proxy is {proxy.stat().st_size / 1e6:.0f} MB even at 32k — audit the film in two halves")
        data = base64.b64encode(proxy.read_bytes()).decode()

    body = {"contents": [{"parts": [{"inline_data": {"mime_type": "audio/mp3", "data": data}}, {"text": RUBRIC}]}]}
    req = urllib.request.Request(
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json", "x-goog-api-key": key})
    try:
        with urllib.request.urlopen(req, timeout=900) as r:
            reply = json.loads(r.read())
    except urllib.error.HTTPError as e:
        sys.exit(f"Gemini {e.code}: {e.read().decode()[:400]}")
    try:
        text = "".join(p.get("text", "") for p in reply["candidates"][0]["content"]["parts"])
    except (KeyError, IndexError):
        sys.exit(f"Gemini returned no review: {json.dumps(reply)[:400]}")

    out = Path(args.out) if args.out else media.with_name(media.stem + ".audit.md")
    out.write_text(f"# Listening audit of {media.name} ({model})\n\n{text}\n")
    print(text)
    print(f"\n-> {out}")


if __name__ == "__main__":
    main()
