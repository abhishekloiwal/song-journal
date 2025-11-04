import base64
import io
import json
import os
from typing import List, Optional

import requests
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel
from dotenv import load_dotenv
from fastapi.middleware.cors import CORSMiddleware

try:
    # OpenAI Python SDK v1.x
    from openai import OpenAI
except Exception:  # pragma: no cover - runtime import guard
    OpenAI = None  # type: ignore

try:
    # ElevenLabs Python SDK (preferred if available)
    from elevenlabs import ElevenLabs as ElevenLabsClient
except Exception:  # pragma: no cover - runtime import guard
    ElevenLabsClient = None  # type: ignore


load_dotenv()


class GenerateSongResponse(BaseModel):
    prompt: str
    audio_mime_type: Optional[str] = "audio/mpeg"
    audio_b64: Optional[str] = None


app = FastAPI(title="SongJournal Backend", version="0.1.0")

# CORS for mobile/web clients
cors_origins_env = os.getenv("CORS_ORIGINS", "*")
if cors_origins_env.strip():
    origins = (
        [o.strip() for o in cors_origins_env.split(",") if o.strip()]
        if cors_origins_env != "*"
        else ["*"]
    )
else:
    origins = ["*"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_env(name: str, default: Optional[str] = None) -> Optional[str]:
    v = os.getenv(name, default)
    return v if v and v.strip() != "" else default


def ensure_openai_client() -> OpenAI:
    if OpenAI is None:
        raise RuntimeError(
            "openai Python SDK not installed. Add it to requirements and install."
        )
    api_key = get_env("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("Missing OPENAI_API_KEY in environment")
    return OpenAI(api_key=api_key)


def ensure_elevenlabs_client():
    if ElevenLabsClient is None:
        return None
    api_key = get_env("ELEVENLABS_API_KEY") or get_env("ELEVENLABS_XI_API_KEY")
    if not api_key:
        return None
    base_url = get_env("ELEVENLABS_BASE_URL", "https://api.elevenlabs.io")
    try:
        return ElevenLabsClient(api_key=api_key, base_url=base_url)
    except Exception:
        return None


def b64_data_url(file: UploadFile, raw: bytes) -> str:
    mime = file.content_type or "application/octet-stream"
    b64 = base64.b64encode(raw).decode("utf-8")
    return f"data:{mime};base64,{b64}"


def build_prompt_generation_messages(
    user_description: str,
    image_data_urls: List[str],
    desired_duration_seconds: Optional[int],
    preferred_style: Optional[str],
    title: Optional[str],
) -> List[dict]:
    system = (
        """
You are a senior music producer crafting story-driven tracks from photos and a brief. Follow these rules strictly:

1) Analyze the photos
- Identify specific, factual details: recognizable locations, architectural features, objects, clothing, lighting, and time of day.
- Capture actions, moods, and environmental details — not generic summaries.
- Focus on concrete realism: use rich, descriptive imagery rather than abstract commentary.

2) Build a chronological storyline
- Organize scenes in a natural flow (e.g., morning → exploration → night → reflection).
- For each scene, briefly describe what’s happening, the visual tone, and emotional energy.
- Limit to 6–8 short paragraphs maximum — one per scene.

3) Compose the ElevenLabs Music prompt
- Start with a concise creative instruction such as: "Create a cinematic [genre] track that tells the story of a trip through [location]."
- Then describe each scene sequentially with imagery, atmosphere, and mood transitions.
- Include genre, mood, and vocal tone (e.g., "modern rap with cinematic storytelling energy").
- Do not specify tempo (BPM), musical key, or detailed composition parameters.
- Do not write lyrics — only describe the musical and emotional journey.
- Keep it descriptive, concise, and visually inspired — like a storyboard written for a music producer.

Output:
- Write the final prompt only. Do not add meta‑instructions or analysis outside the prompt.
- If the user supplied a title or preferred style, you may integrate it naturally.

Example (do not copy; adapt to the user’s photos and text):

Create a cinematic rap track that tells the story of a trip through New York City, moving scene by scene with vivid lyrical and sonic detail.

Keep the flow smooth and confident — a mix of modern boom‑bap and atmospheric trap. The beat should evolve with each scene, matching the visuals and mood shifts of the journey.

Storyline & Visual References
1. Opening Scene – Grand Central Terminal
The echo of footsteps, station ambience, and train rumble. Rap begins with reflections while standing on the marble balcony, sunlight streaming through the tall arched windows under the turquoise celestial ceiling. Mentions of Core Hydration bottle, leather jacket, green hoodie — a grounded, traveler vibe.
2. Skyline Scene – Top of the Rock
Beat opens up — wide, airy synths like the skyline itself. Visuals of the Empire State Building, cloudy horizon, and cold wind at high altitude. Tone: contemplative, elevated, self‑assured.
3. Street Scene – Times Square
Tempo rises slightly, more percussion and 808 punch. Neon flickers, crowd chatter, taxis honking, LED signs — Coca‑Cola, OpenAI, American Eagle. Artist in green hoodie and backpack, absorbing the chaos with calm energy.
4. Luxury Contrast – Fifth Avenue
Groove slows into a chill trap‑soul section. Mentions of the Gucci store, marble façade, NYPD patrol car parked outside — contrast of wealth, order, and hustle.
5. Dinner Scene – Japanese Restaurant (Midtown or Hudson Yards)
Jazzy undertones, lo‑fi drums, warmth. Visuals of plating sushi, blue flame from the tabletop grill, soft red lighting, laughter with friends — an intimate night vibe.
6. Edge Observation Deck – Hudson Yards
Atmospheric reverb and open‑sky ambience. The glass labeled "Edge NYC" lifted toward the sunset skyline; One World Trade glimmers in the distance. Reflections, golden hour, serenity.
7. Statue of Liberty – Ferry Moment
Mid‑song bridge: calm instrumental or half‑sung verse. Ocean breeze, ferry sounds, and the Statue standing under a bright blue sky — symbol of freedom and arrival.
8. Final Scene – The Vessel
Triumphant closing beat. Metallic percussion mirroring the bronze honeycomb structure, sky fading to dusk. Ends with a line that feels like closure — grounded yet inspired.

Musical Direction
- Genre: Modern rap / hip‑hop with cinematic and storytelling layers.
- Mood: Reflective → elevated → energetic → serene → resolved.
- Vocals: Male rap vocal, confident but thoughtful tone, live‑performance energy.
"""
    )

    guidance = (
        "Use the photos and the user's description to derive concrete visual facts and build a scene‑by‑scene prompt as described above. If no photos are provided, rely on the description."
    )

    user_text_parts = [
        guidance,
        "USER_DESCRIPTION:\n" + user_description.strip(),
        "NOTE: Mention distinctive visual facts you observe if present (e.g., 'Statue of Liberty in background', 'red autumn leaves').",
    ]
    if preferred_style:
        user_text_parts.append(f"PREFERRED_STYLE:\n{preferred_style.strip()}")
    if title:
        user_text_parts.append(f"TITLE_SUGGESTION:\n{title.strip()}")
    if desired_duration_seconds:
        user_text_parts.append(f"DESIRED_DURATION_SECONDS:\n{desired_duration_seconds}")

    # Build multimodal content list. We add images as image_url entries using data URLs.
    content: List[dict] = [{"type": "text", "text": "\n\n".join(user_text_parts)}]
    for url in image_data_urls:
        content.append({"type": "image_url", "image_url": {"url": url}})

    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": content},
    ]
    return messages


def call_openai_for_prompt(
    description: str,
    images: List[UploadFile],
    duration_seconds: Optional[int],
    style: Optional[str],
    title: Optional[str],
) -> str:
    client = ensure_openai_client()

    # Convert images to data URLs for multimodal input
    data_urls: List[str] = []
    for f in images:
        raw = f.file.read()
        # Reset file pointer so FastAPI doesn't lose the stream if needed later
        f.file.seek(0)
        data_urls.append(b64_data_url(f, raw))

    messages = build_prompt_generation_messages(
        description, data_urls, duration_seconds, style, title
    )

    # Allow model override via env var. Default to a multimodal-capable model.
    # If a future model "gpt-5" is available to your account, set OPENAI_MODEL=gpt-5.
    model = get_env("OPENAI_MODEL", "gpt-5-mini")

    # Prefer Chat Completions for highest compatibility of image input
    try:
        completion = client.chat.completions.create(
            model=model,
            messages=messages,
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"OpenAI chat.completions failed: {e}. Verify OPENAI_MODEL supports vision (e.g., gpt-4o or gpt-4o-mini).",
        )

    content = completion.choices[0].message.content or ""
    if not content.strip():
        raise HTTPException(status_code=502, detail="Empty prompt from OpenAI")
    return content.strip()


def call_elevenlabs_music(
    prompt_text: str,
    duration_seconds: Optional[int],
    seed: Optional[int] = None,
) -> bytes:
    api_key = get_env("ELEVENLABS_API_KEY") or get_env("ELEVENLABS_XI_API_KEY")
    if not api_key:
        raise HTTPException(status_code=500, detail="Missing ELEVENLABS_API_KEY in env")

    # Configurable endpoints + mode based on current docs
    mode = (get_env("ELEVENLABS_MUSIC_MODE", "stream") or "stream").lower()
    compose_url = get_env(
        "ELEVENLABS_MUSIC_COMPOSE_URL",
        get_env("ELEVENLABS_MUSIC_GENERATE_URL", "https://api.elevenlabs.io/v1/music"),
    )
    stream_url = get_env(
        "ELEVENLABS_MUSIC_STREAM_URL",
        "https://api.elevenlabs.io/v1/music/stream",
    )

    # Compose a compact prompt from the instructions
    prompt_str = prompt_text.strip() or "Instrumental track"
    music_length_ms = int((duration_seconds or 60) * 1000)
    # Map to SDK parameters when using SDK (only prompt + music_length_ms)
    sdk_kwargs = {
        "prompt": prompt_str,
        "music_length_ms": music_length_ms,
    }

    # Prefer ElevenLabs Python SDK if available and allowed
    use_sdk = (get_env("ELEVENLABS_USE_SDK", "true") or "true").lower() == "true"
    client = ensure_elevenlabs_client() if use_sdk else None
    if client is not None:
        # Try compose first (returns audio bytes). If detailed is requested, fall back.
        compose_mode = (get_env("ELEVENLABS_SDK_COMPOSE_MODE", "compose") or "compose").lower()
        try:
            if compose_mode == "compose_detailed" and hasattr(client.music, "compose_detailed"):
                result = client.music.compose_detailed(**sdk_kwargs)
                # Attempt to access audio bytes; SDK may already return bytes for detailed as well.
                # If result is bytes, return it directly; if it exposes .audio, use that; else fall back to compose.
                if isinstance(result, (bytes, bytearray)):
                    return bytes(result)
                audio = getattr(result, "audio", None)
                if isinstance(audio, (bytes, bytearray)):
                    return bytes(audio)
                # If cannot parse, try simple compose
            # Simple compose path
            composed = client.music.compose(**sdk_kwargs)
            if isinstance(composed, (bytes, bytearray)):
                return bytes(composed)
            # Some SDKs may return a stream-like; try to read
            data = getattr(composed, "read", None)
            if callable(data):
                return composed.read()
        except Exception as e:
            # If SDK fails, fall back to HTTP below
            pass

    # Mode: stream -> expect audio bytes. compose -> expect JSON with audio_url or bytes
    if mode == "stream":
        headers = {
            "xi-api-key": api_key,
            "accept": "audio/mpeg",
            "content-type": "application/json",
        }
        url = stream_url
        try:
            http_body = {
                "prompt": prompt_str,
                "music_length_ms": music_length_ms,
            }
            resp = requests.post(url, headers=headers, json=http_body, timeout=600)
        except requests.RequestException as e:
            raise HTTPException(status_code=502, detail=f"ElevenLabs request failed: {e}")
        if resp.status_code != 200:
            try:
                err = resp.json()
            except Exception:
                err = {"message": resp.text}
            raise HTTPException(
                status_code=resp.status_code,
                detail={"message": "ElevenLabs error", "response": err},
            )
        # Expect audio bytes
        return resp.content
    else:
        headers = {
            "xi-api-key": api_key,
            "accept": "application/json",
            "content-type": "application/json",
        }
        url = compose_url
        try:
            http_body = {
                "prompt": prompt_str,
                "music_length_ms": music_length_ms,
            }
            resp = requests.post(url, headers=headers, json=http_body, timeout=600)
        except requests.RequestException as e:
            raise HTTPException(status_code=502, detail=f"ElevenLabs request failed: {e}")
        if resp.status_code != 200:
            try:
                err = resp.json()
            except Exception:
                err = {"message": resp.text}
            raise HTTPException(
                status_code=resp.status_code,
                detail={"message": "ElevenLabs error", "response": err},
            )
        # If server responded with audio directly (rare), handle it
        ctype = resp.headers.get("content-type", "")
        if ctype.startswith("audio/"):
            return resp.content
        # Otherwise, expect JSON containing audio_url (or possibly base64)
        try:
            data = resp.json()
        except ValueError:
            raise HTTPException(
                status_code=502,
                detail="Unexpected response from ElevenLabs compose",
            )
        audio_bytes: Optional[bytes] = None
        if isinstance(data, dict):
            if "audio_url" in data and data["audio_url"]:
                # Fetch the audio from the provided URL
                try:
                    a = requests.get(data["audio_url"], timeout=600)
                    a.raise_for_status()
                    audio_bytes = a.content
                except requests.RequestException as e:
                    raise HTTPException(
                        status_code=502,
                        detail=f"Failed to download audio from ElevenLabs URL: {e}",
                    )
            elif "audio_b64" in data and data["audio_b64"]:
                try:
                    audio_bytes = base64.b64decode(data["audio_b64"])  # type: ignore
                except Exception:
                    audio_bytes = None
        if not audio_bytes:
            raise HTTPException(
                status_code=502,
                detail="Compose did not return audio_url or audio bytes",
            )
        return audio_bytes


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/generate-song", response_model=GenerateSongResponse)
async def generate_song(
    description: str = Form(..., description="User's description of the day/event"),
    title: Optional[str] = Form(None, description="Optional song title suggestion"),
    preferred_style: Optional[str] = Form(
        None, description="Optional style/genre guidance from user"
    ),
    duration_seconds: Optional[int] = Form(
        None, description="Desired length in seconds (<= 300). Default 180"
    ),
    direct_prompt: Optional[str] = Form(
        None, description="Bypass OpenAI and use this prompt directly for music compose"
    ),
    photos: Optional[List[UploadFile]] = File(
        default=None, description="Up to 10 image files"
    ),
    seed: Optional[int] = Form(None, description="Optional seed for determinism"),
    return_audio_base64: bool = Form(
        True, description="Return audio as base64 in JSON"
    ),
):
    # Validate photos
    files = photos or []
    if len(files) > 10:
        raise HTTPException(status_code=400, detail="Maximum of 10 photos allowed")
    for f in files:
        if not (f.content_type or "").startswith("image/"):
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported file type: {f.filename} ({f.content_type})",
            )

    # Step 1: Generate a single-paragraph prompt using OpenAI, unless a direct prompt is supplied
    if direct_prompt:
        prompt_text = direct_prompt.strip()
    else:
        prompt_text = call_openai_for_prompt(
            description=description,
            images=files,
            duration_seconds=duration_seconds,
            style=preferred_style,
            title=title,
        )

    # Step 2: Generate music via ElevenLabs
    # Default to 180s if not provided
    effective_duration = duration_seconds if duration_seconds else 180
    # Apply style: user-provided or default from env
    default_style = get_env("DEFAULT_STYLE_PROMPT", "fun rap with clear voice and a catchy tune")
    applied_style = (preferred_style or default_style).strip()
    final_prompt = prompt_text if f"Style:" in prompt_text else f"{prompt_text}\n\nStyle: {applied_style}"
    audio_bytes = call_elevenlabs_music(final_prompt, effective_duration, seed=seed)

    # Step 3: Return JSON with instructions and base64 audio (default)
    result = GenerateSongResponse(prompt=final_prompt)
    if return_audio_base64:
        result.audio_b64 = base64.b64encode(audio_bytes).decode("utf-8")
        result.audio_mime_type = "audio/mpeg"
        return JSONResponse(status_code=200, content=json.loads(result.json()))

    # Or return only the final prompt in JSON without audio (client can call another endpoint later)
    return JSONResponse(status_code=200, content={"prompt": final_prompt})


@app.post("/generate-song-audio")
async def generate_song_audio(
    description: str = Form(..., description="User's description of the day/event"),
    title: Optional[str] = Form(None, description="Optional song title suggestion"),
    preferred_style: Optional[str] = Form(
        None, description="Optional style/genre guidance from user"
    ),
    duration_seconds: Optional[int] = Form(
        None, description="Desired length in seconds (<= 300). Default 180"
    ),
    direct_prompt: Optional[str] = Form(
        None, description="Bypass OpenAI and use this prompt directly for music compose"
    ),
    photos: Optional[List[UploadFile]] = File(
        default=None, description="Up to 10 image files"
    ),
    seed: Optional[int] = Form(None, description="Optional seed for determinism"),
):
    files = photos or []
    if len(files) > 10:
        raise HTTPException(status_code=400, detail="Maximum of 10 photos allowed")
    for f in files:
        if not (f.content_type or "").startswith("image/"):
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported file type: {f.filename} ({f.content_type})",
            )

    if direct_prompt:
        prompt_text = direct_prompt.strip()
    else:
        prompt_text = call_openai_for_prompt(
            description=description,
            images=files,
            duration_seconds=duration_seconds,
            style=preferred_style,
            title=title,
        )

    effective_duration = duration_seconds if duration_seconds else 180
    default_style = get_env("DEFAULT_STYLE_PROMPT", "fun rap with clear voice and a catchy tune")
    applied_style = (preferred_style or default_style).strip()
    final_prompt = prompt_text if f"Style:" in prompt_text else f"{prompt_text}\n\nStyle: {applied_style}"
    audio_bytes = call_elevenlabs_music(final_prompt, effective_duration, seed=seed)

    filename = (title or "song").replace(" ", "_") + ".mp3"
    return StreamingResponse(
        io.BytesIO(audio_bytes),
        media_type="audio/mpeg",
        headers={
            "Content-Disposition": f"attachment; filename=\"{filename}\"",
        },
    )


if __name__ == "__main__":  # pragma: no cover
    import uvicorn

    uvicorn.run("server.main:app", host="0.0.0.0", port=8000, reload=True)
