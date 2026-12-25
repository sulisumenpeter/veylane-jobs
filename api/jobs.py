"""Vercel serves one cached feed across visitors, refreshing it on demand."""
import json
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from server import HOUR, MAX_AGE, STALE_LIMIT, build_feed, prune, snapshot

_lock = threading.Lock()
_state = snapshot()

class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        global _state
        with _lock:
            if time.time() - _state['updated'] >= HOUR:
                _state = build_feed(_state)
            now = time.time()
            prune(_state, now)
            feed = _state
        if not any(s['ok'] for s in feed['sources'].values()):
            self.send_error(503, 'Feeds temporarily unavailable')
            return
        body = json.dumps(feed, ensure_ascii=False, separators=(',', ':')).encode()
        # Revalidate at the first removal even when the next import is still minutes away.
        until = feed['updated'] + HOUR
        for job in feed['jobs']:
            until = min(until, job['posted'] + MAX_AGE, job['expires'] or until,
                        feed['sources'][job['source']]['last'] + STALE_LIMIT)
        ttl = max(1, int(until - time.time()))
        self.send_response(200)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Cache-Control', 'public, max-age=0, must-revalidate')
        self.send_header('Vercel-CDN-Cache-Control', f'public, s-maxage={ttl}')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)
