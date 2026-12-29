FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
CMD ["gunicorn", "-b", "0.0.0.0:5000", "--threads", "4", "--timeout", "300", "app:app"]

# វេបទាញយកវីដេអូ TikTok / Facebook

## ដំណើរការលើកុំព្យូទ័រ
1. ដំឡើង Python 3.10+ និង ffmpeg
2. `pip install -r requirements.txt`
3. `python app.py`
4. បើក http://localhost:5000

## ដាក់ឲ្យប្រើ online
ប្រើ hosting ដែលគាំទ្រ Docker (VPS, Render, Railway)។ Hosting ប្រភេទ static ប្រើមិនបានទេ។

## បើទាញយកលែងបាន
TikTok និង Facebook ប្តូរប្រព័ន្ធញឹកញាប់៖ `pip install -U yt-dlp`

flask
yt-dlp
gunicorn

<!doctype html>
<html lang="km">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ទាញយកវីដេអូ TikTok និង Facebook</title>
<link href="https://fonts.googleapis.com/css2?family=Kantumruy+Pro:wght@400;700&display=swap" rel="stylesheet">
<style>
:root{color-scheme:light dark;--bg:#eef4f3;--ink:#10282b;--card:#fff;--act:#0b6e75;--err:#b3261e}
@media (prefers-color-scheme:dark){:root{--bg:#0f1f22;--ink:#e6f1f0;--card:#17302f;--act:#12838b;--err:#ffb4ab}}
*{box-sizing:border-box}
body{margin:0;min-height:100vh;display:grid;place-items:center;padding:20px;background:var(--bg);color:var(--ink);font:16px/1.8 "Kantumruy Pro",sans-serif}
main{width:100%;max-width:560px}
h1{font-size:clamp(1.6rem,6vw,2.4rem);line-height:1.5;margin:0 0 8px}
input,select,button{width:100%;font:inherit;padding:14px 16px;border-radius:10px;margin-top:12px}
input,select{border:2px solid var(--act);background:var(--card);color:var(--ink)}
button{border:0;background:var(--act);color:#fff;font-weight:700;cursor:pointer}
button:disabled{opacity:.6;cursor:wait}
#msg{min-height:2em}#msg.err{color:var(--err)}
small{display:block;margin-top:24px}
</style>
</head>
<body>
<main>
  <h1>ទាញយកវីដេអូ TikTok និង Facebook</h1>
  <p>ចម្លងលីងវីដេអូ រួចបិទភ្ជាប់ខាងក្រោម។</p>
  <form id="form">
    <input id="url" type="url" required placeholder="https://..." aria-label="លីងវីដេអូ">
    <select id="quality" aria-label="គុណភាពវីដេអូ">
      <option value="best">ច្បាស់បំផុត</option>
      <option value="2160">4K (2160p)</option>
      <option value="1080">Full HD (1080p)</option>
      <option value="720">HD (720p)</option>
      <option value="480">480p (ឯកសារតូច)</option>
    </select>
    <button id="btn">ទាញយកវីដេអូ</button>
  </form>
  <p id="msg" role="status"></p>
  <small>ទាញយកតែវីដេអូរបស់អ្នក ឬវីដេអូដែលម្ចាស់អនុញ្ញាតប៉ុណ្ណោះ។</small>
</main>
<script>
const form = document.getElementById('form'), btn = document.getElementById('btn'), msg = document.getElementById('msg');
form.addEventListener('submit', async e => {
  e.preventDefault();
  btn.disabled = true; msg.className = ''; msg.textContent = 'កំពុងទាញយក សូមរង់ចាំ…';
  try {
    const res = await fetch('/download', {method:'POST', headers:{'Content-Type':'application/json'},
      body: JSON.stringify({url: document.getElementById('url').value.trim(), quality: document.getElementById('quality').value})});
    if (!res.ok) throw new Error((await res.json()).error);
    const ext = (res.headers.get('Content-Disposition').match(/\.(\w+)"/) || [,'mp4'])[1];
    const a = document.createElement('a');
    a.href = URL.createObjectURL(await res.blob());
    a.download = 'video.' + ext;
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 60000);
    msg.textContent = 'ទាញយករួចរាល់';
  } catch (err) {
    msg.className = 'err';
    msg.textContent = /[\u1780-\u17FF]/.test(err.message) ? err.message : 'មានបញ្ហាភ្ជាប់ទៅ server សូមសាកម្តងទៀត';
  } finally { btn.disabled = false; }
});
</script>
</body>
</html>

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
