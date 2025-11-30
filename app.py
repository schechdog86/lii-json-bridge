import os, re, requests, json
from pathlib import Path
from flask import Flask, request, jsonify, abort, send_file
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
session = requests.Session()

# ---------- config ----------
TOKEN = os.getenv("TOKEN", "change-me-now")
PORT  = int(os.getenv("PORT", 5000))
FILES_DIR = Path("uploads")
FILES_DIR.mkdir(exist_ok=True)

# ---------- auth helper ----------
def _check_token():
    if request.headers.get("X-Token") != TOKEN:
        abort(401, description="Invalid or missing X-Token header")

# ---------- wake ----------
@app.route("/__wake", methods=["GET"])
def wake():
    return "ok", 200

# ---------- LII bridge ----------
@app.route("/lii/us/<title>/<section>.json")
def lii_us(title, section):
    url = f"https://www.law.cornell.edu/uscode/text/{title}/{section}"
    r   = session.get(url, timeout=12)
    if r.status_code != 200:
        return jsonify(error="Cornell page not found"), 404
    # Try multiple selectors for statute text
    selectors = [
        r'<text>(.*?)</text>',
        r'<div[^>]*class="text"[^>]*>(.*?)</div>',
        r'<div[^>]*id="text_content"[^>]*>(.*?)</div>',
        r'<div[^>]*class="statute"[^>]*>(.*?)</div>',
        r'<div[^>]*class="usercontent"[^>]*>(.*?)</div>',
    ]

    text_match = None
    for selector in selectors:
        text_match = re.search(selector, r.text, re.S | re.I)
        if text_match:
            break

    if not text_match:
        # Fallback: look for the statute text directly in paragraphs
        statute_start = r.text.find('Every contract, combination')
        if statute_start != -1:
            # Find the end of the statute section
            statute_end = r.text.find('<div class="sourceCredit">', statute_start)
            if statute_end == -1:
                statute_end = r.text.find('<div class="tab-pane"', statute_start)
            if statute_end == -1:
                statute_end = len(r.text)
            raw_html = r.text[statute_start:statute_end]
        else:
            return jsonify(error="Could not locate statute text"), 502
    else:
        raw_html = text_match.group(1)
    text = re.sub(r'<[^>]+>', ' ', raw_html)
    text = re.sub(r'\s+', ' ', text).strip()
    return jsonify(citation=f"{title} U.S.C. § {section}", text=text)

# ---------- file-IO ----------
@app.route("/files/<path:filename>", methods=["PUT"])
def upload_file(filename):
    _check_token()
    if not filename or ".." in filename:
        abort(400, description="Bad filename")
    file_path = FILES_DIR / filename.lstrip("/")
    file_path.parent.mkdir(parents=True, exist_ok=True)
    with file_path.open("wb") as fp:
        fp.write(request.get_data())          # raw bytes – works for txt, json, pdf, etc.
    return jsonify(message="saved", path=str(file_path)), 201

@app.route("/files/<path:filename>", methods=["GET"])
def download_file(filename):
    if not filename or ".." in filename:
        abort(400)
    file_path = FILES_DIR / filename.lstrip("/")
    if not file_path.exists():
        abort(404, description="File not found")
    return send_file(file_path, as_attachment=False)

@app.route("/files/<path:filename>", methods=["DELETE"])
def delete_file(filename):
    _check_token()
    if not filename or ".." in filename:
        abort(400)
    file_path = FILES_DIR / filename.lstrip("/")
    if not file_path.exists():
        abort(404, description="File not found")
    file_path.unlink()
    return jsonify(message="deleted", path=str(file_path)), 200

# ---------- list all (optional) ----------
@app.route("/files", methods=["GET"])
def list_files():
    root_len = len(FILES_DIR.parts)
    paths = []
    for p in FILES_DIR.rglob("*"):
        if p.is_file():
            paths.append("/".join(p.parts[root_len:]))
    return jsonify(files=paths)

# ---------- local dev ----------
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=PORT, debug=False)
