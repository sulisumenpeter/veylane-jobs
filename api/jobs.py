"""Hourly imports shared between the board, homepage and public feed."""
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from server import HOUR, MAX_AGE, STALE_LIMIT, build_feed, feed_bytes, prune, snapshot

_lock = threading.Lock()
_state = snapshot()


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        global _state
        view = urlsplit(self.path).query
        with _lock:
            if time.time() - _state['updated'] >= HOUR:
                _state = build_feed(_state)
            now = time.time()
            prune(_state, now)
            feed = _state
            if not any(s['ok'] for s in feed['sources'].values()):
                self.send_error(503, 'Feeds temporarily unavailable')
                return
            body = feed_bytes(feed, view)
            until = feed['updated'] + HOUR
            if view not in ('view=cards', 'view=board'):
                # The public API must expire at the first known removal. Site views
                # also enforce all removals locally before rendering, even offline.
                for job in feed['jobs']:
                    until = min(until, job['posted'] + MAX_AGE, job['expires'] or until,
                                feed['sources'][job['source']]['last'] + STALE_LIMIT)
        ttl = max(1, int(until - time.time()))
        site = view in ('view=cards', 'view=board')
        self.send_response(200)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Cache-Control', f'public, max-age={ttl if site else 0}, must-revalidate')
        cdn = f'public, s-maxage={ttl}'
        if site:
            cdn += f', stale-while-revalidate={STALE_LIMIT-HOUR}'
        self.send_header('Vercel-CDN-Cache-Control', cdn)
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)
