# RAFLY AI VIDEO TRANSLATOR

A Replit-ready Flask web app for extracting speech from a video, translating it, and exporting an `.srt` subtitle file.

## Features
- Responsive dark / purple-neon interface for phones and computers.
- Upload MP4, MOV, M4V, or WEBM videos (up to 500 MB).
- Extract audio with FFmpeg.
- Speech transcription with OpenAI Whisper (`whisper-1`).
- Translate subtitle segments with `gpt-4.1-mini`.
- Download translated `.srt` subtitles.

## Run on Replit
1. Create a **Python** Replit project.
2. Upload and extract this ZIP into the project.
3. Open **Tools → Secrets** (or the Secrets tab).
4. Add a secret named `OPENAI_API_KEY` and paste your API key as its value.
5. Run the project. Replit uses `.replit` to start the web server.

## Important
- ChatGPT subscriptions and OpenAI API billing are separate. API usage may cost money.
- Never put your API key in frontend files or share it in chat.
- This starter exports translated subtitles; it does **not** yet dub the video with a Khmer AI voice or render a new MP4.
- Large videos can take time and require sufficient Replit memory/storage. FFmpeg must be available.
- The app removes the uploaded video and extracted audio after processing. Generated SRT files remain in `outputs/`.
