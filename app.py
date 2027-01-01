"""Crate music app."""
import json, os, random, re, sys, threading, time
from datetime import date
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlparse
from werkzeug.serving import make_server
from flask import Flask, abort, jsonify, redirect, request, send_from_directory
from yt_dlp import YoutubeDL
from yt_dlp.networking import Request

# A windowed .exe has no console, so give logging somewhere to write
if sys.stdout is None:
    sys.stdout = open(os.devnull, "w")
if sys.stderr is None:
    sys.stderr = open(os.devnull, "w")

# Apps opened from Finder or a menu get a short PATH, so add where Deno usually is
os.environ["PATH"] = os.pathsep.join([os.environ.get("PATH", ""), "/opt/homebrew/bin",
                                      "/usr/local/bin", str(Path.home() / ".deno" / "bin")])

DATA = Path.home() / "Music" / "Crate"
MUSIC = DATA / "music"
MUSIC.mkdir(parents=True, exist_ok=True)
DB = DATA / "library.json"
lock = threading.Lock()
progress = {}  # video id -> percent downloaded
app = Flask(__name__, static_folder="static")


def load():
    if DB.exists():
        db = json.loads(DB.read_text(encoding="utf-8"))
        # Songs saved by older versions get their date from the file
        for song in db["songs"].values():
            if "added" not in song:
                f = MUSIC / song["file"]
                song["added"] = f.stat().st_ctime if f.exists() else 0
        return db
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
    return jsonify(list=list_id, title=(found.get("title") or "Imported playlist").strip(),
                   songs=[{"id": e["id"], "title": e.get("title") or e["id"]}
                          for e in found.get("entries", []) if e])


@app.get("/api/recommend")
def recommend():
    ids = [i for i in request.args.get("ids", "").split(",") if re.fullmatch(r"[\w-]{11}", i)]
    have, found, score = set(ids), {}, {}
    for seed in random.sample(ids, min(3, len(ids))):
        try:
            with YoutubeDL({"quiet": True, "extract_flat": True, "playlistend": 25}) as ydl:
                mix = ydl.extract_info(f"https://www.youtube.com/watch?v={seed}&list=RD{seed}", download=False)
            for e in mix.get("entries", []):
                # Skip songs already in the playlist and hour-long compilations
                if e and e["id"] not in have and (e.get("duration") or 0) < 900:
                    score[e["id"]] = score.get(e["id"], 0) + 1
                    found[e["id"]] = {"id": e["id"], "title": e.get("title") or "Untitled",
                                      "artist": e.get("channel") or e.get("uploader") or "",
                                      "duration": e.get("duration") or 0}
        except Exception:
            continue
    if not found:
        return jsonify(error="No recommendations found. Try again later."), 502
    best = sorted(found, key=lambda i: (-score[i], random.random()))[:15]
    return jsonify([found[i] for i in best])


@app.get("/api/library")
def library():
    return jsonify(load())


def names(title, artist):
    """Turns a YouTube title and channel into a likely song name and singer."""
    title = re.sub(r"[(\[【][^)\]】]*(official|video|audio|lyric|visuali|remaster|\bmv\b|\bhd\b)[^)\]】]*[)\]】]",
                   "", title, flags=re.I).strip()
    artist = re.sub(r"\s*(- Topic|VEVO|Official)$", "", artist, flags=re.I).strip()
    if " - " in title:
        artist, title = title.split(" - ", 1)
    return title.strip(), artist.split(",")[0].strip()


def plain_name(text):
    return re.sub(r"\W", "", (text or "").casefold())


@app.get("/api/lyrics")
def lyrics():
    vid = valid_id(request.args.get("id"))
    cached = DATA / "lyrics" / f"{vid}.json"
    if cached.exists():
        data = json.loads(cached.read_text(encoding="utf-8"))
        if data["plain"] or data["synced"]:  # an earlier miss is worth another try
            return jsonify(data)
    song = load()["songs"].get(vid) or abort(404)
    try:
        return jsonify(find_lyrics(vid, song))
    except Exception as e:
        return jsonify(error=str(e)), 502


def find_lyrics(vid, song):
    """Looks a song's lyrics up and saves the answer, even if there are none."""
    cached = DATA / "lyrics" / f"{vid}.json"
    title, artist = names(song["title"], song.get("artist", ""))
    length = song.get("duration") or 0
    found = []
    with YoutubeDL({"quiet": True}) as ydl:  # same certificates and proxy as downloads
        for query in ({"track_name": title, "artist_name": artist}, {"q": f"{artist} {title}"}):
            req = Request("https://lrclib.net/api/search?" + urlencode(query),
                          headers={"User-Agent": "Crate (https://github.com/SmielTig/Crate)"})
            found = [x for x in json.loads(ydl.urlopen(req).read())
                     if plain_name(x.get("trackName")) == plain_name(title)
                     and (x.get("syncedLyrics") or x.get("plainLyrics"))]
            if found:
                break
    cached.parent.mkdir(exist_ok=True)
    if not found:
        data = {"synced": "", "plain": ""}
        cached.write_text(json.dumps(data), encoding="utf-8")
        return data
    off = lambda x: abs((x.get("duration") or 0) - length)
    # Prefer the right singer, then timed lyrics, then the closest length
    best = min(found, key=lambda x: (plain_name(artist) not in plain_name(x.get("artistName")),
                                     not (x.get("syncedLyrics") and off(x) <= 5), off(x)))
    synced = best.get("syncedLyrics") or ""
    plain = best.get("plainLyrics") or re.sub(r"\[[\d:.]+\] ?", "", synced)
    # Timing from a different cut of the song would light up the wrong lines
    data = {"synced": synced if off(best) <= 5 else "", "plain": plain}
    cached.write_text(json.dumps(data), encoding="utf-8")
    return data


def save_cover(vid):
    path = DATA / "covers" / f"{vid}.jpg"
    if path.exists():
        return path
    with YoutubeDL({"quiet": True}) as ydl:
        for size in ("maxresdefault", "mqdefault"):  # not every video has the large one
            try:
                image = ydl.urlopen(f"https://i.ytimg.com/vi/{vid}/{size}.jpg").read()
                path.parent.mkdir(exist_ok=True)
                tmp = path.with_suffix(f".{threading.get_ident()}.tmp")
                tmp.write_bytes(image)
                tmp.replace(path)
                return path
            except Exception:
                continue
    return None


@app.get("/cover/<vid>")
def cover(vid):
    valid_id(vid)
    path = DATA / "covers" / f"{vid}.jpg"
    # Only keep covers of downloaded songs, not of every search result
    if path.exists() or (vid in load()["songs"] and save_cover(vid)):
        return send_from_directory(path.parent, path.name)
    return redirect(f"https://i.ytimg.com/vi/{vid}/mqdefault.jpg")


def keep_offline(vid):
    """Saves whatever a downloaded song still lacks for offline use."""
    try:
        song = load()["songs"].get(vid)
        if song:
            save_cover(vid)
            if not (DATA / "lyrics" / f"{vid}.json").exists():
                find_lyrics(vid, song)
    except Exception:
        pass  # offline or the service is down, so try again next time


filling = threading.Lock()


def fill_missing():
    if filling.acquire(blocking=False):
        try:
            for vid in list(load()["songs"]):
                keep_offline(vid)
        finally:
            filling.release()


@app.post("/api/offline")
def offline():
    threading.Thread(target=fill_missing, daemon=True).start()
    return jsonify(ok=True)


def forget(vid):
    for path in (DATA / "covers" / f"{vid}.jpg", DATA / "lyrics" / f"{vid}.json"):
        path.unlink(missing_ok=True)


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
    def hook(d):
        total = d.get("total_bytes") or d.get("total_bytes_estimate")
        if total:
            progress[vid] = min(100, int(d.get("downloaded_bytes", 0) * 100 / total))

    opts["progress_hooks"] = [hook]
    progress[vid] = 0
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
            "duration": info.get("duration", 0), "added": time.time(),
        }
        save(db)
    threading.Thread(target=keep_offline, args=(vid,), daemon=True).start()
    return jsonify(ok=True)


@app.get("/api/progress")
def get_progress():
    return jsonify(percent=progress.get(request.args.get("id"), 0))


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
            db.get("sources", {}).pop(name, None)
        elif action == "add" and name in lists and vid in db["songs"]:
            if vid not in lists[name]:
                lists[name].append(vid)
        elif action == "remove" and name in lists and vid in lists[name]:
            lists[name].remove(vid)
        elif action == "sync" and name in lists and d.get("ids"):
            sources = db.setdefault("sources", {})
            src = sources.get(name, {"ids": [], "owned": []})
            owned = set(src["owned"]) | set(d.get("owned", []))
            for old in set(src["ids"]) - set(d["ids"]):
                if old in lists[name]:
                    lists[name].remove(old)
                # Only delete files that syncing downloaded and nothing else uses
                if old in owned and old in db["songs"] and not any(old in x for x in lists.values()):
                    (MUSIC / db["songs"][old]["file"]).unlink(missing_ok=True)
                    del db["songs"][old]
                    forget(old)
            sources[name] = {"list": d.get("list"), "ids": d["ids"],
                             "owned": list(owned & set(d["ids"]))}
        elif action == "rename_song" and vid in db["songs"] and (d.get("title") or "").strip():
            db["songs"][vid]["title"] = d["title"].strip()[:200]
            (DATA / "lyrics" / f"{vid}.json").unlink(missing_ok=True)
        elif action == "fade":
            db["fade"] = bool(d.get("on"))
        elif action == "volume":
            db["volume"] = min(max(int(d.get("level", 100)), 0), 100)
        elif action == "theme" and name:
            db["theme"] = name
        elif action == "listen" and vid in db["songs"]:
            song = db["songs"][vid]
            stat = db.setdefault("stats", {}).setdefault(vid, {"seconds": 0})
            stat.update(title=song["title"], artist=song["artist"])
            heard = min(max(float(d.get("seconds") or 0), 0), 60)
            stat["seconds"] += heard
            days, today = stat.setdefault("days", {}), date.today().isoformat()
            days[today] = days.get(today, 0) + heard
        elif action == "delete_song" and vid in db["songs"]:
            song = db["songs"].pop(vid)
            (MUSIC / song["file"]).unlink(missing_ok=True)
            forget(vid)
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
