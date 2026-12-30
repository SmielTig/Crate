"""Crate music app for Windows."""
import json, os, re, sys, threading
from pathlib import Path
from urllib.parse import parse_qs, urlparse
from werkzeug.serving import make_server
from flask import Flask, abort, jsonify, request, send_from_directory
from yt_dlp import YoutubeDL

# A windowed .exe has no console, so give logging somewhere to write
if sys.stdout is None:
    sys.stdout = open(os.devnull, "w")
if sys.stderr is None:
    sys.stderr = open(os.devnull, "w")

DATA = Path.home() / "Music" / "Crate"
MUSIC = DATA / "music"
MUSIC.mkdir(parents=True, exist_ok=True)
DB = DATA / "library.json"
lock = threading.Lock()
app = Flask(__name__, static_folder="static")


def load():
    if DB.exists():
        return json.loads(DB.read_text(encoding="utf-8"))
    return {"songs": {}, "playlists": {}}


def save(db):
    tmp = DB.with_suffix(".tmp")
    tmp.write_text(json.dumps(db, indent=2), encoding="utf-8")
    tmp.replace(DB)


def valid_id(vid):
    if not re.fullmatch(r"[\w-]{11}", vid or ""):
        abort(400, "Invalid video id")
    return vid


@app.before_request
def local_only():
    # Blocks other websites from reaching this server through DNS tricks
    if request.host.split(":")[0] not in ("127.0.0.1", "localhost"):
        abort(403)


@app.get("/")
def home():
    return app.send_static_file("index.html")


@app.get("/api/search")
def search():
    q = request.args.get("q", "").strip()
    if not q:
        return jsonify([])
    try:
        with YoutubeDL({"quiet": True, "extract_flat": True}) as ydl:
            found = ydl.extract_info(f"ytsearch12:{q}", download=False)
    except Exception as e:
        return jsonify(error=str(e)), 502
    return jsonify([
        {"id": e["id"], "title": e.get("title") or "Untitled",
         "artist": e.get("channel") or e.get("uploader") or "",
         "duration": e.get("duration") or 0}
        for e in found.get("entries", []) if e
    ])


@app.get("/api/playlist")
def playlist():
    url = request.args.get("url", "").strip()
    if "://" not in url:
        url = "https://" + url
    parts = urlparse(url)
    list_id = parse_qs(parts.query).get("list", [""])[0]
    hosts = ("youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com", "youtu.be")
    if parts.hostname not in hosts or not re.fullmatch(r"[\w-]+", list_id):
        return jsonify(error="That is not a YouTube playlist link"), 400
    try:
        with YoutubeDL({"quiet": True, "extract_flat": True}) as ydl:
            found = ydl.extract_info(f"https://www.youtube.com/playlist?list={list_id}", download=False)
    except Exception as e:
        return jsonify(error=str(e)), 502
    return jsonify(title=(found.get("title") or "Imported playlist").strip(),
                   songs=[{"id": e["id"], "title": e.get("title") or e["id"]}
                          for e in found.get("entries", []) if e])


@app.get("/api/library")
def library():
    return jsonify(load())


@app.post("/api/download")
def download():
    vid = valid_id((request.get_json() or {}).get("id"))
    opts = {
        # m4a plays in browsers and needs no conversion
        "format": "bestaudio[ext=m4a]/bestaudio",
        "outtmpl": str(MUSIC / "%(id)s.%(ext)s"),
        "noplaylist": True,
        **({"js_runtimes": {"quickjs": {"path": os.environ["QJS"]}}} if "QJS" in os.environ else {}),
        "quiet": True,
    }
    try:
        with YoutubeDL(opts) as ydl:
            info = ydl.extract_info(f"https://www.youtube.com/watch?v={vid}")
            path = Path(info["requested_downloads"][0]["filepath"])
    except Exception as e:
        return jsonify(error=str(e)), 502
    with lock:
        db = load()
        db["songs"][vid] = {
            "id": vid, "file": path.name, "title": info.get("title", vid),
            "artist": info.get("artist") or info.get("channel", ""),
            "duration": info.get("duration", 0),
        }
        save(db)
    return jsonify(ok=True)


@app.get("/music/<name>")
def music(name):
    return send_from_directory(MUSIC, name, conditional=True)


@app.post("/api/edit")
def edit():
    d = request.get_json() or {}
    action, name, vid = d.get("action"), (d.get("name") or "").strip(), d.get("id")
    with lock:
        db = load()
        lists = db["playlists"]
        if action == "create" and name:
            lists.setdefault(name, [])
        elif action == "delete_list":
            lists.pop(name, None)
        elif action == "add" and name in lists and vid in db["songs"]:
            if vid not in lists[name]:
                lists[name].append(vid)
        elif action == "remove" and name in lists and vid in lists[name]:
            lists[name].remove(vid)
        elif action == "delete_song" and vid in db["songs"]:
            song = db["songs"].pop(vid)
            (MUSIC / song["file"]).unlink(missing_ok=True)
            for ids in lists.values():
                if vid in ids:
                    ids.remove(vid)
        else:
            abort(400, "Unknown action")
        save(db)
    return jsonify(db)


if __name__ == "__main__":
    import webview
    server = make_server("127.0.0.1", 0, app, threaded=True)  # any free port
    threading.Thread(target=server.serve_forever, daemon=True).start()
    webview.create_window("Crate", f"http://127.0.0.1:{server.server_port}",
                          width=900, height=750, min_size=(480, 500))
    webview.start()
