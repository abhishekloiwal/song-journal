import os
import sys
from dotenv import load_dotenv
import requests


def main():
    load_dotenv()
    try:
        from elevenlabs import ElevenLabs
    except Exception:
        ElevenLabs = None

    api_key = os.getenv("ELEVENLABS_API_KEY") or os.getenv("ELEVENLABS_XI_API_KEY")
    if not api_key:
        print("Missing ELEVENLABS_API_KEY in environment", file=sys.stderr)
        sys.exit(2)

    base_url = os.getenv("ELEVENLABS_BASE_URL", "https://api.elevenlabs.io")
    output_format = os.getenv("ELEVENLABS_OUTPUT_FORMAT", "mp3_44100_128")

    prompt = (
        os.getenv("TEST_PROMPT")
        or "Create a fun autumn song for a slow instrumental dance, 30 seconds long."
    )
    music_length_ms = int(os.getenv("TEST_LENGTH_MS", "30000"))

    audio = None
    if ElevenLabs is not None:
        try:
            client = ElevenLabs(api_key=api_key, base_url=base_url)
            if hasattr(client, "music"):
                print("Composing via ElevenLabs SDK...", file=sys.stderr)
                audio = client.music.compose(
                    prompt=prompt,
                    music_length_ms=music_length_ms,
                    output_format=output_format,
                    force_instrumental=("instrumental" in prompt.lower()),
                )
        except Exception as e:
            print(f"SDK compose failed, will fallback to HTTP: {e}", file=sys.stderr)

    if audio is None:
        print("Composing via HTTP /v1/music/stream...", file=sys.stderr)
        url = f"{base_url.rstrip('/')}/v1/music/stream"
        headers = {
            "xi-api-key": api_key,
            "Content-Type": "application/json",
            "Accept": "audio/mpeg",
        }
        payload = {
            "prompt": prompt,
            "music_length_ms": music_length_ms,
            "output_format": output_format,
            "force_instrumental": ("instrumental" in prompt.lower()),
        }
        r = requests.post(url, headers=headers, json=payload, timeout=600)
        r.raise_for_status()
        audio = r.content
    out = os.getenv("TEST_OUT", "tmp_song.mp3")
    with open(out, "wb") as f:
        f.write(audio)
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
