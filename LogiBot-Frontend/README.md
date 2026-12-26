# LogiBot Frontend

Next.js voice UI for LogiBot — always-on mic, WebSocket voice chat, spoken replies.

## Run

```bash
npm install
cp .env.example .env.local   # set NEXT_PUBLIC_LOGIBOT_API if the backend is not on :8000
npm run dev                  # http://localhost:3000
```

Start the Python server in `../LogiBot-Server` first (`python -m uvicorn main:app --reload`).

If `LOGIBOT_API_KEY` is set on the server, also set `NEXT_PUBLIC_LOGIBOT_API_KEY` in `.env.local`.

## How it works

- Mic stays open. A loudness gate (VAD) inside the page catches when you start and stop speaking.
- The utterance is resampled to 16 kHz mono WAV and sent over `/api/ws/voice`.
- The reply arrives as text plus a WAV URL, which is played back and shown in the transcript.
- Capture pauses while LogiBot speaks so it doesn't hear itself.
- Tap the orb to wake / sleep. Mute and typed messages are in the footer.
