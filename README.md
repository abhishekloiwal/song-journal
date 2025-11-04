# SongJournal Backend (Prototype)

A minimal FastAPI backend that:
- Accepts up to 10 images and a short description of an event/day.
- Uses OpenAI to produce ONE concise paragraph prompt (based on the images + text).
- Calls ElevenLabs Music with just that prompt and the desired length to generate an audio track.

Note: This is a prototype. The ElevenLabs Music API endpoint is configurable via environment variables so you can point it to the correct path for your account. If OpenAI releases a newer model you prefer (e.g., GPT-5), set `OPENAI_MODEL` accordingly.

## Quick Start

1) Create and activate a virtual environment

```
python3 -m venv .venv
source .venv/bin/activate
```

2) Install dependencies

```
pip install -r requirements.txt
```

3) Configure environment

```
cp .env.example .env
# edit .env and add keys
```

Required values in `.env`:
- `OPENAI_API_KEY`
- `ELEVENLABS_API_KEY`

Optional values:
- `OPENAI_MODEL` (default: `gpt-4o-mini`)
- `ELEVENLABS_MUSIC_COMPOSE_URL` (default: `https://api.elevenlabs.io/v1/music`)
- `ELEVENLABS_MUSIC_STREAM_URL` (default: `https://api.elevenlabs.io/v1/music/stream`)
- `ELEVENLABS_MUSIC_MODE` (default: `stream`; posts prompt + music_length_ms only)
- `ELEVENLABS_MUSIC_MODEL_ID`
- `CORS_ORIGINS` (default: `*`; comma-separated list of allowed origins)
- `ELEVENLABS_USE_SDK` (default: `true`; use the official Python SDK if installed)
- `ELEVENLABS_BASE_URL` (default: `https://api.elevenlabs.io`)
- `ELEVENLABS_SDK_COMPOSE_MODE` (default: `compose`; can be `compose_detailed`)
- `ELEVENLABS_OUTPUT_FORMAT` (not used in the simplified flow)
- `DEFAULT_STYLE_PROMPT` (default: `fun rap with clear voice and a catchy tune`)

4) Run the server

```
uvicorn server.main:app --reload
```

The API will be available at `http://localhost:8000`.

## Endpoints

- `GET /health` – simple health check.
- `POST /generate-song` – accepts form data and images; generates ONE-paragraph prompt (OpenAI) then composes music (ElevenLabs). Returns JSON with the `prompt` used and base64 audio.
- `POST /generate-song-audio` – same inputs, returns raw `audio/mpeg` stream for direct playback/download.

### Request
Multipart form fields:
- `description` (str, required)
- `title` (str, optional)
- `preferred_style` (str, optional)
- `duration_seconds` (int, optional, <= 300)
- `direct_prompt` (str, optional; bypasses OpenAI and uses this directly for music compose)
- `photos` (up to 10 files, optional)
- `seed` (int, optional)
- `return_audio_base64` (bool, default true)

Example with curl:

```
curl -X POST http://localhost:8000/generate-song \
  -F "description=It was a sunny day in the park with friends. We laughed and watched the sunset." \
  -F "title=Sunset Laughs" \
  -F "preferred_style=indie pop, warm, nostalgic" \
  -F "duration_seconds=60" \
  -F "direct_prompt=Create a fun autumn song for a slow instrumental dance, 30 seconds long" \
  -F "photos=@/path/to/photo1.jpg" \
  -F "photos=@/path/to/photo2.jpg"
```

Response (JSON):
```
{
  "prompt": "Orange light spills across the park lawn as friends laugh and kick leaves...",
  "audio_mime_type": "audio/mpeg",
  "audio_b64": "<base64-encoded mp3>"
}
```

To save the audio locally from the response:

```
# assuming you saved the response as response.json
python - << 'PY'
import base64, json
j = json.load(open('response.json'))
with open('song.mp3', 'wb') as f:
    f.write(base64.b64decode(j['audio_b64']))
print('Wrote song.mp3')
PY
```

## Notes

- Model choice: The code defaults to `gpt-4o-mini` for multimodal input. If your account has access to a newer model, set `OPENAI_MODEL` accordingly.
- Images: Images are passed to the model as data URLs to give it visual context. Ensure the selected OpenAI model supports vision.
- ElevenLabs: Sends only `prompt` and `music_length_ms` (derived from `duration_seconds`). Defaults to streaming for raw audio bytes.
- ElevenLabs SDK: The backend prefers the official Python SDK (`elevenlabs`) if available; falls back to HTTP. In the simplified flow we only pass the prompt and length.
- Response size: Returning base64 audio is convenient for a prototype but larger tracks will bloat responses. You may switch to `return_audio_base64=false` and later add a streaming or presigned URL flow.
 - CORS: Enabled via `CORS_ORIGINS` for React Native/web dev. For Android emulator, use `10.0.2.2` to reach your host.

### React Native upload snippet (FormData)

Minimal example to post images + fields from RN:

```
const form = new FormData();
form.append('description', 'My day...');
form.append('title', 'Park Vibes');
form.append('duration_seconds', '60');
photos.forEach((p, i) => {
  form.append('photos', {
    uri: p.uri, // e.g., from ImagePicker
    type: p.type || 'image/jpeg',
    name: p.fileName || `photo_${i}.jpg`,
  });
});

const res = await fetch('http://<YOUR_HOST>:8000/generate-song', {
  method: 'POST',
  body: form,
});
const json = await res.json();
```

## Frontend (Web)

A minimal React (Vite) app is provided under `web/` to upload up to 10 photos with a short description, call the backend, and play the returned MP3.

Run it locally:

```
cd web
npm install
# Optionally set the backend base URL
# echo "VITE_API_URL=http://localhost:8000" > .env
npm run dev
```

Notes:
- The web app posts to `/generate-song-audio` and plays the `audio/mpeg` response.
- Configure the backend URL using `VITE_API_URL` (defaults to `http://localhost:8000`).

## Troubleshooting

- `Missing OPENAI_API_KEY` or `ELEVENLABS_API_KEY`: Ensure `.env` is set and loaded.
- `Model did not return valid JSON instructions`: The prompt enforces JSON, but occasionally LLMs return extra text. The API attempts a best-effort recovery; if it persists, try a different model.
- ElevenLabs non-200: Check the returned error JSON; confirm endpoint, key, and any required fields (like `model_id`).
