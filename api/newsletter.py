"""Vercel handler for consent-first email alerts."""
import sys
from http.server import BaseHTTPRequestHandler
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from newsletter_service import handle_get, handle_post, respond


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        handle_get(self)

    def do_POST(self):
        handle_post(self)

    def do_OPTIONS(self):
        respond(self, 405, {"message": "Open the newsletter page to subscribe."})

    def log_message(self, fmt, *args):
        # Never log subscriber email, challenge token or provider response.
        pass
