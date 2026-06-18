#!/usr/bin/env python3
"""Local development server for the Oral History Map project.

Endpoints:
  GET  /                    -> map (index.html)
  GET  /media_tagger        -> media tagger UI
  GET  /landmark_tagger     -> landmark tagger UI
  GET  /api/landmarks       -> full landmark list from data.json
  GET  /api/files           -> image/audio files with existing metadata
  POST /api/save            -> update a media entry in data.json
  POST /api/save_landmark   -> create or update a landmark in data.json
  POST /api/delete_landmark -> delete a landmark (blocked if it has media)
"""

import json
import uuid
from http.server import HTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse

BASE_DIR = Path(__file__).parent
DATA_FILE = BASE_DIR / "data.json"
IMAGES_DIR = BASE_DIR / "images"
AUDIO_DIR = BASE_DIR / "audio"

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".gif", ".webp"}
AUDIO_EXTS = {".mp3", ".m4a", ".wav", ".ogg", ".aac"}


def load_data():
    if DATA_FILE.exists():
        return json.loads(DATA_FILE.read_text())
    return []


def save_data(data):
    DATA_FILE.write_text(json.dumps(data, indent=2))


def scan_files():
    """Scan images/ and audio/ and return a sorted list of file dicts."""
    files = []
    for directory, media_type, exts in [
        (IMAGES_DIR, "photo", IMAGE_EXTS),
        (AUDIO_DIR, "audio", AUDIO_EXTS),
    ]:
        if directory.exists():
            for f in sorted(directory.iterdir()):
                if f.suffix.lower() in exts:
                    files.append({"file": f"{directory.name}/{f.name}", "name": f.name, "type": media_type})
    return files


def files_with_metadata():
    """Annotate scanned files with any existing metadata from data.json."""
    data = load_data()

    # Build lookup: relative file path -> {landmark_id, ...media fields}
    media_lookup = {}
    for landmark in data:
        for media in landmark.get("media", []):
            if media.get("file"):
                media_lookup[media["file"]] = {"landmark_id": landmark["id"], **media}

    files = scan_files()
    for f in files:
        existing = media_lookup.get(f["file"])
        if existing:
            f.update(existing)
            f["tagged"] = True
        else:
            f["tagged"] = False
    return files


def handle_save_landmark(body):
    data = load_data()
    landmark_id = body.get("id", "").strip()
    if not landmark_id:
        raise ValueError("Landmark id is required.")

    existing = next((i for i, lm in enumerate(data) if lm["id"] == landmark_id), None)
    entry = {
        "id": landmark_id,
        "name": body.get("name", "").strip(),
        "lat": float(body["lat"]),
        "lng": float(body["lng"]),
        "address": body.get("address", "").strip(),
        "description": body.get("description", "").strip(),
        "decade_established": body.get("decade_established", ""),
        "status": body.get("status", "standing"),
        "notes": body.get("notes", ""),
        "media": data[existing]["media"] if existing is not None else [],
    }
    if existing is not None:
        data[existing] = entry
    else:
        data.append(entry)
    save_data(data)


def handle_delete_landmark(body):
    data = load_data()
    landmark_id = body.get("id", "").strip()
    idx = next((i for i, lm in enumerate(data) if lm["id"] == landmark_id), None)
    if idx is None:
        raise ValueError(f"Landmark not found: {landmark_id}")
    if data[idx].get("media"):
        raise ValueError("Cannot delete a landmark that has media items. Remove its media first.")
    data.pop(idx)
    save_data(data)


def find_in_data(data, file_path):
    """Return (landmark_index, media_index) for a file, or (None, None)."""
    for li, landmark in enumerate(data):
        for mi, media in enumerate(landmark.get("media", [])):
            if media.get("file") == file_path:
                return li, mi
    return None, None


def handle_save(body):
    data = load_data()
    file_path = body["file"]
    new_landmark_id = body.get("landmark_id", "").strip()

    # Remove from wherever it currently lives
    li, mi = find_in_data(data, file_path)
    existing_media_id = None
    if li is not None:
        existing_media_id = data[li]["media"][mi].get("media_id")
        data[li]["media"].pop(mi)

    if new_landmark_id:
        target = next((i for i, lm in enumerate(data) if lm["id"] == new_landmark_id), None)
        if target is None:
            raise ValueError(f"Unknown landmark id: {new_landmark_id}")

        entry = {
            "media_id": existing_media_id or ("m" + uuid.uuid4().hex[:6]),
            "type": body.get("type", "photo"),
            "date_depicted": body.get("date_depicted", ""),
            "decade": body.get("decade", ""),
            "caption": body.get("caption", ""),
            "speaker": body.get("speaker", ""),
            "interview_date": body.get("interview_date", ""),
            "file": file_path,
            "full_interview_url": body.get("full_interview_url", ""),
            "credit": body.get("credit", ""),
            "notes": body.get("notes", ""),
        }
        data[target]["media"].append(entry)

    save_data(data)


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(BASE_DIR), **kwargs)

    def log_message(self, format, *args):
        pass

    def do_GET(self):
        path = urlparse(self.path).path
        if path in ("/media_tagger", "/media_tagger/"):
            self._serve_file(BASE_DIR / "tagger.html", "text/html; charset=utf-8")
        elif path in ("/landmark_tagger", "/landmark_tagger/"):
            self._serve_file(BASE_DIR / "landmark_tagger.html", "text/html; charset=utf-8")
        elif path == "/api/landmarks":
            self._json(load_data())
        elif path == "/api/files":
            self._json(files_with_metadata())
        else:
            super().do_GET()

    def do_POST(self):
        path = urlparse(self.path).path
        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length))
        handlers = {
            "/api/save": handle_save,
            "/api/save_landmark": handle_save_landmark,
            "/api/delete_landmark": handle_delete_landmark,
        }
        if path in handlers:
            try:
                handlers[path](body)
                self._json({"ok": True})
            except Exception as e:
                self._json({"ok": False, "error": str(e)}, 400)
        else:
            self.send_error(404)

    def _json(self, obj, status=200):
        body = json.dumps(obj).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", len(body))
        self.end_headers()
        self.wfile.write(body)

    def _serve_file(self, path, content_type):
        body = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", len(body))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    port = 8765
    server = HTTPServer(("", port), Handler)
    print(f"Map:    http://localhost:{port}/")
    print(f"Tagger: http://localhost:{port}/media_tagger")
    server.serve_forever()
