import argparse
import base64
import os
import sys
from pathlib import Path
from datetime import datetime

import requests
from dotenv import load_dotenv


def main():
    load_dotenv()
    parser = argparse.ArgumentParser(description="Call backend to generate prompt + song")
    parser.add_argument("--host", default=os.getenv("TEST_HOST", "http://127.0.0.1:8000"))
    parser.add_argument("--desc", required=True, help="User description text")
    parser.add_argument("--duration", type=int, default=180, help="Duration seconds (default 180)")
    parser.add_argument("--title", default=None)
    parser.add_argument("--style", default=None)
    parser.add_argument("--name", default=None, help="Base name for outputs (no extension)")
    parser.add_argument("--prompt-out", default=None, help="Explicit prompt output path (.txt)")
    parser.add_argument("--out", default=None, help="Explicit song output path (.mp3) — overrides folder layout")
    parser.add_argument("photos", nargs="*", help="Photo paths (up to 10)")
    args = parser.parse_args()

    if len(args.photos) > 10:
        print("Provide up to 10 photos", file=sys.stderr)
        sys.exit(2)

    files = []
    for p in args.photos:
        path = Path(p)
        if not path.exists():
            print(f"Missing file: {p}", file=sys.stderr)
            sys.exit(2)
        files.append(("photos", (path.name, open(path, "rb"), "image/jpeg")))

    data = {
        "description": args.desc,
        "duration_seconds": str(args.duration),
    }
    if args.title:
        data["title"] = args.title
    if args.style:
        data["preferred_style"] = args.style

    # Resolve output paths
    base_name = args.name or datetime.now().strftime("%Y%m%d_%H%M%S")
    prompts_dir = Path("outputs/prompts")
    songs_dir = Path("outputs/songs")
    prompts_dir.mkdir(parents=True, exist_ok=True)
    songs_dir.mkdir(parents=True, exist_ok=True)

    prompt_path = Path(args.prompt_out) if args.prompt_out else prompts_dir / f"{base_name}.txt"
    song_path = Path(args.out) if args.out else songs_dir / f"{base_name}.mp3"

    print("Posting to /generate-song ...", file=sys.stderr)
    r = requests.post(
        f"{args.host}/generate-song",
        data=data,
        files=files or None,
        timeout=600,
    )
    if r.status_code != 200:
        print(r.status_code, r.text, file=sys.stderr)
        sys.exit(1)

    resp = r.json()
    prompt = resp.get("prompt", "")
    print("\n--- Prompt to ElevenLabs ---\n")
    print(prompt)
    print("\n--- End Prompt ---\n")
    # Save prompt
    with open(prompt_path, "w", encoding="utf-8") as pf:
        pf.write(prompt)
    print(f"Saved prompt: {prompt_path}")

    b64 = resp.get("audio_b64")
    if b64:
        with open(song_path, "wb") as f:
            f.write(base64.b64decode(b64))
        print(f"Wrote {song_path}")
        return

    # Otherwise, call the streaming endpoint to save audio
    print("Requesting raw audio from /generate-song-audio ...", file=sys.stderr)
    r2 = requests.post(
        f"{args.host}/generate-song-audio",
        data=data,
        files=files or None,
        timeout=600,
    )
    if r2.status_code != 200:
        print(r2.status_code, r2.text, file=sys.stderr)
        sys.exit(1)
    with open(song_path, "wb") as f:
        f.write(r2.content)
    print(f"Wrote {song_path}")


if __name__ == "__main__":
    main()
