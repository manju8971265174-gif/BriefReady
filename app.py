"""BriefReady web server. Run with:  python app.py"""
import logging
import re
import socket
import threading
import time
from collections import defaultdict, deque

from flask import Flask, jsonify, request, send_from_directory
from werkzeug.middleware.proxy_fix import ProxyFix

from backend import database
from backend.ai_service import AIError, analyze_with_gemini
from backend.config import BASE_DIR, Config
from backend.demo_analyzer import analyze_offline
from backend.validator import ValidationError, validate

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("briefready")


def create_app(config=Config):
    app = Flask(__name__, static_folder=str(BASE_DIR / "frontend"), static_url_path="/static")
    app.config["MAX_CONTENT_LENGTH"] = 200 * 1024
    if config.TRUST_PROXY:  # behind Render's proxy: use the visitor's real IP
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1)

    hits = defaultdict(deque)
    lock = threading.Lock()

    def rate_limited(ip):
        now = time.monotonic()
        with lock:
            queue = hits[ip]
            while queue and now - queue[0] > 60:
                queue.popleft()
            if len(queue) >= config.RATE_LIMIT_PER_MINUTE:
                return True
            queue.append(now)
            return False

    def fail(message, status, **extra):
        return jsonify(error=message, **extra), status

    def owner():
        token = request.headers.get("X-Owner-Token", "")
        return token if re.fullmatch(r"[A-Za-z0-9-]{20,64}", token) else None

    def storage_problem():
        if not config.ENABLE_SAVING:
            return fail("Saving is turned off on this server.", 403)
        if not owner():
            return fail("Missing browser token.", 400)
        return None

    @app.after_request
    def security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; frame-ancestors 'none'; base-uri 'none'"
        )
        if request.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.get("/")
    def index():
        return send_from_directory(app.static_folder, "index.html")

    @app.get("/sw.js")
    def service_worker():  # served from the root so it can control the whole app
        return send_from_directory(app.static_folder, "sw.js", mimetype="application/javascript")

    @app.get("/api/health")
    def health():
        return jsonify(
            status="ok",
            ai_configured=bool(config.GEMINI_API_KEY),
            saving=config.ENABLE_SAVING,
            max_chars=config.MAX_INPUT_CHARS,
        )

    @app.post("/api/analyze")
    def analyze():
        body = request.get_json(silent=True)
        text = body.get("text") if isinstance(body, dict) else None
        if not isinstance(text, str):
            return fail("Send JSON like {\"text\": \"client request\"}.", 400)
        text = text.strip()
        if len(text) < config.MIN_INPUT_CHARS or not any(c.isalpha() for c in text):
            return fail("Please paste the client's request (at least a short sentence).", 400)
        if len(text) > config.MAX_INPUT_CHARS:
            return fail(f"The request is too long (limit {config.MAX_INPUT_CHARS} characters).", 400)
        if rate_limited(request.remote_addr):
            return fail("Too many requests. Please wait a minute.", 429)

        use_demo = body.get("demo") is True or not config.GEMINI_API_KEY
        try:
            if use_demo:
                raw, engine = analyze_offline(text), "offline-rules"
            else:
                raw, engine = analyze_with_gemini(text, config.GEMINI_API_KEY, config.GEMINI_MODELS)
            brief = validate(raw, text)
        except AIError as exc:
            return fail(str(exc), 502, can_use_demo=True)
        except ValidationError as exc:
            log.warning("Invalid result: %s", exc)
            message = (
                "Offline mode found nothing to classify. It only understands simple English."
                if use_demo
                else "The AI answer was incomplete. Please try again."
            )
            return fail(message, 422 if use_demo else 502, can_use_demo=not use_demo)
        return jsonify(brief=brief, engine=engine)

    @app.post("/api/briefs")
    def create_brief():
        if problem := storage_problem():
            return problem
        body = request.get_json(silent=True)
        brief = body.get("brief") if isinstance(body, dict) else None
        if not isinstance(brief, dict):
            return fail("Nothing to save.", 400)
        return jsonify(id=database.save_brief(config.DATABASE_PATH, owner(), brief)), 201

    @app.get("/api/briefs")
    def all_briefs():
        if problem := storage_problem():
            return problem
        return jsonify(briefs=database.list_briefs(config.DATABASE_PATH, owner()))

    @app.route("/api/briefs/<int:brief_id>", methods=["GET", "DELETE"])
    def one_brief(brief_id):
        if problem := storage_problem():
            return problem
        if request.method == "DELETE":
            found = database.delete_brief(config.DATABASE_PATH, owner(), brief_id)
            return jsonify(deleted=True) if found else fail("Brief not found.", 404)
        brief = database.get_brief(config.DATABASE_PATH, owner(), brief_id)
        return jsonify(brief=brief) if brief else fail("Brief not found.", 404)

    @app.errorhandler(413)
    def too_large(_):
        return fail("That is too much data.", 413)

    return app


app = create_app()


def lan_address():
    """The address other devices on the same Wi-Fi can use."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        try:
            sock.connect(("10.255.255.255", 1))  # sends nothing
            return sock.getsockname()[0]
        except OSError:
            return None


if __name__ == "__main__":
    print("\n  BriefReady is running")
    print(f"  On this computer:   http://localhost:{Config.PORT}")
    if Config.HOST == "0.0.0.0" and lan_address():
        print(f"  On phone / tablet:  http://{lan_address()}:{Config.PORT}  (same Wi-Fi)")
    print(f"  AI mode:            {'Gemini' if Config.GEMINI_API_KEY else 'OFFLINE DEMO (no API key in .env)'}\n")
    app.run(host=Config.HOST, port=Config.PORT, debug=False, threaded=True)
