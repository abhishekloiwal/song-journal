SongJournal Mobile (Expo)

Overview
- React Native app (Expo) that:
  - Lets you select up to 10 photos.
  - Enter description, optional title/style, and duration.
  - Calls the backend `/generate-song` endpoint.
  - Shows the generated prompt and lets you play the resulting MP3 on device.

Setup
1) Install dependencies
   - Ensure you have Node.js 18+
   - From `mobile/` run: `npm install`

2) Start the dev server
   - `npx expo start` (press `i` for iOS Simulator, or scan the QR with Expo Go)

3) Configure the backend URL in the app UI
   - Use `http://localhost:8000` on iOS Simulator.
   - For a physical iPhone, use your machine’s LAN IP (e.g., `http://192.168.1.10:8000`).
   - Android emulator can use `http://10.0.2.2:8000`.

Notes
- The app uses the `/generate-song` endpoint which returns JSON including the prompt and base64 MP3. The MP3 is written to a local file and played with `expo-av`.
- If responses are large for longer songs, consider switching to the streaming endpoint and adding a small prompt-only endpoint on the backend for a two‑phase UX.
- If you need to align to the latest Expo SDK exactly, initialize with `npx create-expo-app@latest` and copy `App.js` into the new project; Expo will pick the correct matching versions for your environment.

