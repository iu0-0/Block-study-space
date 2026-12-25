# Block Study Space (frontend)

React + JavaScript (Vite). Light and dark themes, original pixel art.

## Run
    npm install
    npm run dev            # http://localhost:5173
    npm run build          # production build in dist/
    npm run build:preview  # single HTML file in dist-preview/

## What is real and what is sample
Works now: theme switch, movable panels, to-do list, Pomodoro, notes (saved in the browser), flashcard and quiz flow, music loop.

Sample until the backend exists: PDF upload, chat answers, voice transcription, quiz and flashcard content.
Read aloud uses the browser's own voice. No Sarvam credits are used.

## Folders
    src/App.jsx        page layout and which panels are open
    src/features/      one folder per feature (chat, notes, todo, pomodoro, music, study)
    src/components/    Panel, PixelIcon, Scene (background art)
    src/state/         timer hook
    src/lib/           api.js (all server calls), recorder, browser storage
    src/theme/         styles.css (colour tokens at the top)

## Connecting the backend
Copy `.env.example` to `.env` and set `VITE_API_URL`. `src/lib/api.js` lists the expected endpoints and response shapes.
The Sarvam API key belongs on the backend only.

## Suggested reading order
main.jsx, App.jsx, lib/api.js, features/chat/Chat.jsx, components/Panel.jsx, state/usePomodoro.js
