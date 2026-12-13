import os, uuid, subprocess, shutil
from pathlib import Path
from flask import Flask, render_template, request, jsonify, send_file
from werkzeug.utils import secure_filename
from openai import OpenAI

BASE = Path(__file__).resolve().parent
UPLOADS = BASE / "uploads"
OUTPUTS = BASE / "outputs"
UPLOADS.mkdir(exist_ok=True)
OUTPUTS.mkdir(exist_ok=True)

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 500 * 1024 * 1024
ALLOWED = {".mp4", ".mov", ".m4v", ".webm"}

def ffmpeg_path():
    return shutil.which("ffmpeg")

def run_ffmpeg(args):
    exe = ffmpeg_path()
    if not exe:
        raise RuntimeError("FFmpeg មិនទាន់មានក្នុង environment។ សូមដំឡើង FFmpeg តាម replit.nix។")
    p = subprocess.run([exe] + args, capture_output=True, text=True)
    if p.returncode:
        raise RuntimeError((p.stderr or "FFmpeg error")[-1800:])

@app.get("/")
def home():
    return render_template("index.html")

@app.post("/api/translate")
def translate_video():
    f = request.files.get("video")
    target = (request.form.get("target") or "Khmer").strip()
    if not f or not f.filename:
        return jsonify(error="សូមជ្រើសរើសវីដេអូជាមុន។"), 400
    suffix = Path(secure_filename(f.filename)).suffix.lower()
    if suffix not in ALLOWED:
        return jsonify(error="គាំទ្រតែ MP4, MOV, M4V និង WEBM ប៉ុណ្ណោះ។"), 400
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return jsonify(error="មិនទាន់មាន OPENAI_API_KEY ទេ។ សូមបន្ថែមវានៅ Replit Secrets។"), 400

    job = uuid.uuid4().hex[:12]
    video_path = UPLOADS / f"{job}{suffix}"
    audio_path = OUTPUTS / f"{job}.mp3"
    srt_path = OUTPUTS / f"{job}_{target.lower()}_subtitles.srt"
    f.save(video_path)

    try:
        run_ffmpeg(["-y", "-i", str(video_path), "-vn", "-ac", "1", "-ar", "16000",
                    "-b:a", "64k", str(audio_path)])
        client = OpenAI(api_key=api_key)
        with open(audio_path, "rb") as audio:
            transcript = client.audio.transcriptions.create(
                model="whisper-1", file=audio, response_format="verbose_json"
            )

        segments = getattr(transcript, "segments", None) or []
        if not segments:
            # Fallback: create one subtitle from full transcript text.
            original = getattr(transcript, "text", "").strip()
            if not original:
                raise RuntimeError("មិនអាចស្គាល់សំឡេងក្នុងវីដេអូបានទេ។")
            segments = [{"start": 0, "end": 8, "text": original}]

        def stamp(seconds):
            ms = int(max(0, float(seconds)) * 1000)
            h, rem = divmod(ms, 3600000)
            m, rem = divmod(rem, 60000)
            s, milli = divmod(rem, 1000)
            return f"{h:02}:{m:02}:{s:02},{milli:03}"

        srt_lines = []
        for i, seg in enumerate(segments, 1):
            original = seg["text"].strip()
            if not original:
                continue
            response = client.responses.create(
                model="gpt-4.1-mini",
                input=[
                    {"role": "system", "content": (
                        f"Translate the following spoken dialogue into {target}. "
                        "Preserve meaning, names, tone, and conversational naturalness. "
                        "Return only the translation, with no notes."
                    )},
                    {"role": "user", "content": original}
                ]
            )
            translated = response.output_text.strip()
            srt_lines.extend([
                str(i),
                f"{stamp(seg['start'])} --> {stamp(seg['end'])}",
                translated,
                ""
            ])

        srt_path.write_text("\n".join(srt_lines), encoding="utf-8")
        return jsonify(
            success=True,
            message="បកប្រែរួចរាល់! អ្នកអាចទាញយក Subtitle បាន។",
            subtitle_url=f"/download/{srt_path.name}",
            segments=len(srt_lines) // 4,
            original_name=secure_filename(f.filename)
        )
    except Exception as e:
        return jsonify(error=f"ដំណើរការមិនបានសម្រេច៖ {str(e)}"), 500
    finally:
        # Keep only generated SRT. Remove large source/audio files after processing.
        try: video_path.unlink(missing_ok=True)
        except Exception: pass
        try: audio_path.unlink(missing_ok=True)
        except Exception: pass

@app.get("/download/<name>")
def download(name):
    safe = Path(name).name
    path = OUTPUTS / safe
    if not path.exists() or path.suffix.lower() != ".srt":
        return "File not found", 404
    return send_file(path, as_attachment=True, download_name=safe, mimetype="application/x-subrip")

@app.get("/health")
def health():
    return jsonify(ok=True, ffmpeg=bool(ffmpeg_path()), api_key_configured=bool(os.getenv("OPENAI_API_KEY")))

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")), debug=False)
