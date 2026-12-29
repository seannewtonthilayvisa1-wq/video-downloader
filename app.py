import shutil, tempfile, threading
from pathlib import Path
from urllib.parse import urlparse

from flask import Flask, Response, jsonify, render_template, request
from yt_dlp import YoutubeDL

app = Flask(__name__)
ALLOWED = ("tiktok.com", "facebook.com", "fb.watch")
slots = threading.Semaphore(3)  # ទាញយកព្រមគ្នាបានអតិបរមា ៣


def allowed(url):
    p = urlparse(url)
    host = (p.hostname or "").lower()
    return p.scheme == "https" and any(host == d or host.endswith("." + d) for d in ALLOWED)


def error(msg, code=400):
    return jsonify(error=msg), code


@app.get("/")
def index():
    return render_template("index.html")


@app.post("/download")
def download():
    url = str((request.get_json(silent=True) or {}).get("url", "")).strip()
    if not allowed(url):
        return error("សូមដាក់លីង TikTok ឬ Facebook ដែលចាប់ផ្តើមដោយ https://")
    if not slots.acquire(blocking=False):
        return error("Server កំពុងរវល់ សូមសាកម្តងទៀតបន្តិចក្រោយ", 429)

    quality = str(request.get_json(silent=True).get("quality", "best"))
    res = f"res:{quality}" if quality in ("2160", "1080", "720", "480") else "res"

    tmp = Path(tempfile.mkdtemp())
    try:
        options = {
            "outtmpl": str(tmp / "%(id)s.%(ext)s"),
            "format": "bv*+ba/b",
            "format_sort": [res, "vcodec:h264", "acodec:aac"],
            "merge_output_format": "mp4",
            "noplaylist": True,
            "max_filesize": 300 * 1024 * 1024,
            "socket_timeout": 30,
            "quiet": True,
        }
        with YoutubeDL(options) as ydl:
            ydl.download([url])
        file = next(f for f in tmp.iterdir() if f.suffix in (".mp4", ".webm", ".mkv"))
    except Exception:
        app.logger.exception("download failed")
        shutil.rmtree(tmp, ignore_errors=True)
        return error("ទាញយកមិនបាន។ សូមពិនិត្យថាវីដេអូជាសាធារណៈ ហើយទំហំតូចជាង 300MB", 422)
    finally:
        slots.release()

    def stream():
        try:
            with file.open("rb") as f:
                while chunk := f.read(1024 * 256):
                    yield chunk
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    return Response(stream(), mimetype="application/octet-stream", headers={
        "Content-Disposition": f'attachment; filename="video{file.suffix}"',
        "Content-Length": str(file.stat().st_size),
    })


if __name__ == "__main__":
    app.run(port=5000)
