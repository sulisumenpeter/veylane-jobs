"""Hourly imports shared between the board, homepage and public feed."""
import sys
import os
import re
import threading
import time
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlsplit, parse_qs

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from server import HOUR, MAX_AGE, STALE_LIMIT, build_feed, feed_bytes, prune, snapshot
from job_detail import result

_lock = threading.Lock()
_state = snapshot()


def frontend_origin(env=None):
    """Optional single, exact Firebase frontend. No wildcard or credentials.
    Existing Vercel clients stay same-origin; defaults to the owner-approved live RolesAhead origin.
    Preview deployments can use a separately verified, exact channel host.
    """
    # Owner-approved live frontend (2027-01-01): default to the exact
    # RolesAhead origin so the Firebase site can read the public feed even
    # when ROLESAHEAD_WEB_ORIGIN is unset on the deployment. An explicitly
    # configured value still must match exactly or CORS stays disabled.
    candidate=(os.environ if env is None else env).get('ROLESAHEAD_WEB_ORIGIN') or 'https://rolesahead.web.app'
    if candidate=='https://rolesahead.web.app':
        return candidate
    if re.fullmatch(r'https://rolesahead--[a-z0-9-]{1,50}\.web\.app',candidate):
        return candidate
    return None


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
            detail = result(feed,parse_qs(view),now,self.headers.get('Host','').lower()=='veylane-jobs.vercel.app')
            if detail:
                status,typ,body,noindex=detail
                self.send_response(status)
                self.send_header('Content-Type',typ)
                self.send_header('Cache-Control','no-store')
                if noindex:self.send_header('X-Robots-Tag','noindex, follow')
                self.send_header('Content-Length',str(len(body)))
                self.end_headers();self.wfile.write(body);return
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
        origin=frontend_origin()
        if origin:
            # Constant for a deployment, even if the request has a different
            # Origin; responses are public and identical, so CDN caches cannot
            # accidentally reuse wildcard/credentialed or reflected CORS.
            self.send_header('Access-Control-Allow-Origin', origin)
            self.send_header('Access-Control-Expose-Headers', 'Date, Age')
        self.send_header('Cache-Control', f'public, max-age={ttl if site else 0}, must-revalidate')
        cdn = f'public, s-maxage={ttl}'
        if site:
            cdn += f', stale-while-revalidate={STALE_LIMIT-HOUR}'
        self.send_header('Vercel-CDN-Cache-Control', cdn)
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)
