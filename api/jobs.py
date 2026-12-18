"""Vercel serves one cached feed across visitors, refreshing it on demand."""
import json
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from server import HOUR, build_feed, snapshot

_lock = threading.Lock()
_state = snapshot()

class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        global _state
        with _lock:
            if time.time() - _state['updated'] >= HOUR:
                _state = build_feed(_state)
            feed = _state
        if not any(s['ok'] for s in feed['sources'].values()):
            self.send_error(503, 'Feeds temporarily unavailable')
            return
        body = json.dumps(feed, ensure_ascii=False, separators=(',', ':')).encode()
        ttl = min(HOUR, max(1, int(feed['updated'] + HOUR - time.time())))
        self.send_response(200)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Cache-Control', 'public, max-age=0, must-revalidate')
        self.send_header('Vercel-CDN-Cache-Control', f'public, s-maxage={ttl}, stale-while-revalidate=600')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)
