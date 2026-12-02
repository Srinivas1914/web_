"""Live Web Scraping Dashboard: Flask app.

Run:  python app.py   then open http://127.0.0.1:5000
"""
import threading
from pathlib import Path

import requests
from flask import Flask, jsonify, render_template, request, send_from_directory

import scraper

BASE_DIR = Path(__file__).parent
OUTPUT_DIR = BASE_DIR / "output"
OUTPUT_DIR.mkdir(exist_ok=True)

MIN_PAGES, MAX_PAGES = 3, 50  # the site has 50 listing pages

app = Flask(__name__)
STATE = {"df": None, "stats": None, "report": None}
LOCK = threading.Lock()  # only one scrape at a time


def save_outputs(df):
    df.to_csv(OUTPUT_DIR / "books.csv", index=False)
    df.to_json(OUTPUT_DIR / "books.json", orient="records", indent=2, force_ascii=False)


def payload():
    df = STATE["df"]
    return {
        "stats": STATE["stats"],
        "report": STATE["report"],
        "books": df.to_dict("records"),
    }


@app.get("/")
def home():
    return render_template("index.html", min_pages=MIN_PAGES, max_pages=MAX_PAGES)


@app.post("/api/scrape")
def api_scrape():
    body = request.get_json(silent=True) or {}
    try:
        pages = int(body.get("pages", MIN_PAGES))
    except (TypeError, ValueError):
        return jsonify(error="Pages must be a number."), 400
    if not MIN_PAGES <= pages <= MAX_PAGES:
        return jsonify(error=f"Choose between {MIN_PAGES} and {MAX_PAGES} pages."), 400

    if not LOCK.acquire(blocking=False):
        return jsonify(error="A scrape is already running. Please wait."), 409
    try:
        raw = scraper.scrape_books(pages)
        df, report = scraper.clean_books(raw)
        STATE.update(df=df, report=report, stats=scraper.build_stats(df))
        save_outputs(df)
        result = payload()
        result["pages"] = pages
        return jsonify(result)
    except requests.RequestException as exc:
        return jsonify(error=f"Could not reach the website: {exc}"), 502
    finally:
        LOCK.release()


@app.get("/api/data")
def api_data():
    if STATE["df"] is None:
        return jsonify(books=[], stats=None, report=None)
    return jsonify(payload())


@app.get("/download/<fmt>")
def download(fmt):
    if fmt not in ("csv", "json"):
        return jsonify(error="Unknown format."), 404
    name = f"books.{fmt}"
    if not (OUTPUT_DIR / name).exists():
        return jsonify(error="Nothing to download yet. Run a scrape first."), 404
    return send_from_directory(OUTPUT_DIR, name, as_attachment=True)


if __name__ == "__main__":
    app.run(debug=True)
