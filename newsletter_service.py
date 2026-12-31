"""Consent-first job alerts. No subscriber data is kept on serverless disk.

Brevo is the durable double-opt-in and subscription-management provider.
This module never sends a campaign: digest HTML is generated for review only.
"""
import html
import json
import math
import os
import re
import time
from dataclasses import dataclass
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

CATEGORIES = (
    "All categories", "AI Engineering", "Workflow Automation", "Customer Success Engineer",
    "Virtual Assistant", "Executive Assistant", "Social Media Manager", "Machine Learning",
    "AI Research", "AI Product & Operations", "AI Annotation", "AI Training & Evaluation",
    "AI Voice Training", "Data Entry",
)
MARKETS = ("All regions", "Africa", "Europe", "Asia", "Latin America", "North America", "Oceania")
MAX_REQUEST = 4096
EMAIL_RE = re.compile(r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9](?:[A-Za-z0-9.-]{0,251}[A-Za-z0-9])?\.[A-Za-z]{2,63}$")
ACTION = "newsletter_signup"


class InputError(ValueError):
    pass


class ProviderError(RuntimeError):
    pass


def valid_https_origin(value):
    try:
        parsed = urlsplit(value)
        return (
            parsed.scheme == "https" and parsed.hostname and not parsed.username and not parsed.password
            and parsed.path in ("", "/") and not parsed.query and not parsed.fragment
            and parsed.port is None
        )
    except (ValueError, TypeError):
        return False


@dataclass(frozen=True)
class Config:
    origin: str
    key: str
    list_id: int
    template_id: int
    turnstile_site: str
    turnstile_secret: str
    firebase_cross_origin: bool = False

    @classmethod
    def from_env(cls, env=None):
        env = os.environ if env is None else env
        if env.get("VEYLANE_NEWSLETTER_ENABLED") != "true":
            return None
        origin = env.get("VEYLANE_NEWSLETTER_ORIGIN", "").rstrip("/")
        if not valid_https_origin(origin):
            return None
        # Only the exact owned Firebase site or one explicitly verified preview
        # channel is eligible for the cross-origin bridge. Its switch is
        # separate from the provider enable flag.
        firebase=origin == "https://rolesahead.web.app" or bool(
            re.fullmatch(r"https://rolesahead--[a-z0-9-]{1,50}\.web\.app", origin))
        cross=env.get("ROLESAHEAD_NEWSLETTER_CROSS_ORIGIN_ENABLED") == "true"
        if cross != firebase:
            return None
        try:
            list_id = int(env.get("BREVO_NEWSLETTER_LIST_ID", "0"))
            template_id = int(env.get("BREVO_NEWSLETTER_DOI_TEMPLATE_ID", "0"))
        except (ValueError, TypeError):
            return None
        values = [env.get(name, "").strip() for name in (
            "BREVO_NEWSLETTER_API_KEY", "VEYLANE_TURNSTILE_SITEKEY",
            "VEYLANE_TURNSTILE_SECRET",
        )]
        if min(list_id, template_id) <= 0 or not all(values):
            return None
        key, site, secret = values
        return cls(origin, key, list_id, template_id, site, secret, cross)


def parse_signup(data):
    if not isinstance(data, dict):
        raise InputError("Expected an object.")
    if set(data) - {"email", "category", "market", "consent", "website", "challenge"}:
        raise InputError("Unexpected field.")
    email = data.get("email")
    if not isinstance(email, str):
        raise InputError("Enter a valid email address.")
    email = email.strip()
    if not (len(email) <= 254 and EMAIL_RE.fullmatch(email)):
        raise InputError("Enter a valid email address.")
    local, domain = email.rsplit("@", 1)
    if (len(local) > 64 or local.startswith(".") or local.endswith(".") or ".." in email
            or any(not label or len(label) > 63 or label.startswith("-") or label.endswith("-")
                   for label in domain.split("."))):
        raise InputError("Enter a valid email address.")
    category = data.get("category", "All categories")
    market = data.get("market", "All regions")
    if category not in CATEGORIES or market not in MARKETS:
        raise InputError("Choose a listed category and region.")
    if data.get("consent") is not True:
        raise InputError("Please choose whether to receive daily alerts.")
    if data.get("website", "") != "":
        raise InputError("Unable to process this request.")
    challenge = data.get("challenge")
    if not isinstance(challenge, str) or not 1 <= len(challenge) <= 2048:
        raise InputError("Complete the anti-spam check first.")
    return {"email": email, "category": category, "market": market, "challenge": challenge}


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _post_json(url, payload, headers, timeout=8):
    """Bounded provider request, redacts errors (including email/API key)."""
    request = Request(url, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST")
    try:
        with build_opener(NoRedirect()).open(request, timeout=timeout) as response:
            content = response.read(65537)
            if len(content) > 65536:
                raise ProviderError("Provider response too large.")
            return response.status, json.loads(content) if content.strip() else {}
    except (HTTPError, URLError, OSError, ValueError, TypeError):
        raise ProviderError("Provider unavailable.") from None


class BrevoProvider:
    def __init__(self, config, transport=_post_json):
        self.config = config
        self.transport = transport

    def start(self, signup):
        payload = {
            "email": signup["email"],
            "includeListIds": [self.config.list_id],
            "templateId": self.config.template_id,
            "redirectionUrl": self.config.origin + "/newsletter.html?confirmed=1",
            "attributes": {
                "VJ_JOB_CATEGORY": signup["category"], "VJ_REGION": signup["market"],
            },
            "contactPixelTrackingConsent": False,
        }
        status, _ = self.transport(
            "https://api.brevo.com/v3/contacts/doubleOptinConfirmation",
            payload, {"api-key": self.config.key, "Content-Type": "application/json"},
        )
        if status not in (200, 201, 202, 204):
            raise ProviderError("Provider unavailable.")
        # Does not assert the address was confirmed or already subscribed.


class TurnstileVerifier:
    def __init__(self, config, transport=_post_json):
        self.config = config
        self.transport = transport

    def verify(self, token):
        status, body = self.transport(
            "https://challenges.cloudflare.com/turnstile/v0/siteverify",
            {"secret": self.config.turnstile_secret, "response": token},
            {"Content-Type": "application/json"},
        )
        return (status == 200 and isinstance(body, dict) and body.get("success") is True
                and body.get("hostname") == urlsplit(self.config.origin).hostname
                and body.get("action") == ACTION)


def get_status(config):
    if not config:
        return {"available": False, "message": "Email alerts are not connected yet. Browse today's jobs below."}
    return {"available": True, "sitekey": config.turnstile_site, "action": ACTION,
            "message": "Confirm your email before you receive alerts."}


def subscribe(data, config, *, provider=None, verifier=None):
    """Pure request handler: no success until DOI provider accepts request."""
    if config is None:
        return 503, get_status(config)
    try:
        signup = parse_signup(data)
    except InputError as exc:
        return 400, {"message": str(exc)}
    provider = provider if provider is not None else BrevoProvider(config)
    verifier = verifier if verifier is not None else TurnstileVerifier(config)
    try:
        if not verifier.verify(signup.pop("challenge")):
            return 400, {"message": "Anti-spam verification failed. Please try again."}
        provider.start(signup)
    except ProviderError:
        return 503, {"message": "Couldn't start confirmation. Try again later. No subscription is confirmed."}
    return 202, {"status": "confirmation_requested",
                 "message": "Check your inbox for a confirmation link. You won't receive alerts until you confirm."}


def cors_origin(handler, config):
    if config and config.firebase_cross_origin and handler.headers.get("Origin") == config.origin:
        return config.origin
    return None


def respond(handler, status, payload, config=None):
    output = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Cache-Control", "no-store")
    handler.send_header("X-Content-Type-Options", "nosniff")
    handler.send_header("Vary", "Origin")
    origin = cors_origin(handler, config)
    if origin:
        handler.send_header("Access-Control-Allow-Origin", origin)
    handler.send_header("Content-Length", str(len(output)))
    handler.end_headers()
    handler.wfile.write(output)


def handle_get(handler):
    config = Config.from_env()
    # The old homepage must not offer signup on a backend whose widget and
    # redirects are bound to the separate Firebase origin.
    if config and config.firebase_cross_origin and not cors_origin(handler, config):
        return respond(handler, 200, get_status(None))
    return respond(handler, 200, get_status(config), config)


def handle_options(handler):
    config = Config.from_env()
    origin = cors_origin(handler, config)
    request_headers = {name.strip().lower() for name in
                       handler.headers.get("Access-Control-Request-Headers", "").split(",") if name.strip()}
    if not origin or handler.headers.get("Access-Control-Request-Method") != "POST" or request_headers != {"content-type"}:
        return respond(handler, 403, {"message": "Open the newsletter page to subscribe."})
    handler.send_response(204)
    handler.send_header("Cache-Control", "no-store")
    handler.send_header("Vary", "Origin, Access-Control-Request-Method, Access-Control-Request-Headers")
    handler.send_header("Access-Control-Allow-Origin", origin)
    handler.send_header("Access-Control-Allow-Methods", "POST")
    handler.send_header("Access-Control-Allow-Headers", "Content-Type")
    handler.send_header("Content-Length", "0")
    handler.end_headers()


def handle_post(handler):
    config = Config.from_env()
    if not config:
        return respond(handler, 503, get_status(None))
    # No arbitrary origin, reflected CORS, credentials, or cross-site mail
    # submission. A configured Firebase host alone may be cross-site; it still
    # uses the exact origin, JSON, explicit consent and server-side Turnstile.
    if handler.headers.get("Origin") != config.origin or (
            handler.headers.get("Sec-Fetch-Site") == "cross-site" and not cors_origin(handler, config)):
        return respond(handler, 403, {"message": "Open the newsletter page to subscribe."})
    if handler.headers.get("Content-Type", "").split(";")[0].strip().lower() != "application/json":
        return respond(handler, 415, {"message": "JSON is required."}, config)
    try:
        length = int(handler.headers.get("Content-Length", "0"))
    except (ValueError, TypeError):
        length = 0
    if not 0 < length <= MAX_REQUEST:
        return respond(handler, 400 if length <= 0 else 413, {"message": "Invalid request size."}, config)
    try:
        payload = json.loads(handler.rfile.read(length))
    except (ValueError, UnicodeError):
        return respond(handler, 400, {"message": "Invalid request."}, config)
    status, result = subscribe(payload, config)
    return respond(handler, status, result, config)


def safe_job_url(value):
    try:
        parts = urlsplit(value)
        return (parts.scheme in ("http", "https") and bool(parts.hostname)
                and not parts.username and not parts.password and not any(c in value for c in "{}\r\n\t"))
    except (ValueError, TypeError):
        return False


def digest_jobs(feed, now=None, category="All categories", market="All regions", limit=12):
    """Use only actual, recently posted jobs whose source refreshed in 24h.

    No widening the date range, no fabricated jobs or eligibility claims.
    """
    now = time.time() if now is None else now
    if category not in CATEGORIES or market not in MARKETS or not 1 <= limit <= 30:
        raise InputError("Invalid digest preference or limit.")
    updated = feed.get("updated", 0)
    if not isinstance(updated, (int, float)) or not math.isfinite(updated) or not 0 <= now - updated < 86400:
        return []
    sources = feed.get("sources", {})
    selected, seen = [], set()
    for job in feed.get("jobs", []):
        if not isinstance(job, dict):
            continue
        posted, expires = job.get("posted", 0), job.get("expires", 0)
        source = sources.get(job.get("source"), {})
        last = source.get("last", 0)
        if (not all(isinstance(n, (int, float)) and math.isfinite(n) for n in (posted, expires, last))
                or not now - 86400 < posted <= now or (expires and expires <= now)
                or source.get("ok") is not True or not 0 <= now - last < 86400):
            continue
        if category != CATEGORIES[0] and job.get("category") != category:
            continue
        if market != MARKETS[0] and market not in (job.get("markets") or []):
            continue
        url = job.get("url")
        if not isinstance(url, str) or not safe_job_url(url):
            continue
        if not all(isinstance(job.get(k), str) and job[k].strip() for k in ("title", "company", "location")):
            continue
        selected.append(job)
    rows = []
    for job in sorted(selected, key=lambda x: (-x["posted"], x["url"])):
        if job["url"] in seen:
            continue
        rows.append(job)
        seen.add(job["url"])
        if len(rows) == limit:
            break
    return rows


def _esc(value):
    # Escape template metacharacters as well as HTML. Feed values are untrusted.
    return html.escape(str(value)).replace("{", "&#123;").replace("}", "&#125;")


def digest_html(feed, base_url, *, now=None, category="All categories", market="All regions"):
    """Return campaign HTML for the one matching provider segment; never send."""
    if not valid_https_origin(base_url):
        raise InputError("An HTTPS site origin is required.")
    selected = digest_jobs(feed, now, category, market)
    rows = []
    for j in selected:
        rows.append(f'<li style="margin:0 0 18px"><strong>{_esc(j["title"])}</strong><br>'
                    f'{_esc(j["company"])} · {_esc(j["location"])}<br>'
                    f'<a href="{_esc(j["url"])}" rel="noopener noreferrer">View source and apply</a></li>')
    board_params = {}
    if category != CATEGORIES[0]:
        board_params["category"] = category
    if market != MARKETS[0]:
        board_params["market"] = market
    board_url = base_url.rstrip("/") + "/jobs.html" + ("?" + urlencode(board_params) if board_params else "")
    jobs = "<ul>" + "".join(rows) + "</ul>" if rows else "<p>No fresh listings matched this selection today.</p>"
    return (
        '<!doctype html><html lang="en"><body style="font:16px Arial,sans-serif;color:#0b2525">'
        '<h1>RolesAhead daily jobs</h1><p>' + _esc(category) + ' · ' + _esc(market) + '</p>'
        '<p>New listings from the past 24 hours. Location tags describe advertised hiring regions, not guaranteed eligibility. '
        'Confirm current availability and work authorization directly with the employer. Never pay to apply.</p>'
        + jobs + f'<p><a href="{_esc(board_url)}">Explore all matching jobs</a></p>'
        '<p>You opted in to RolesAhead daily job alerts. '
        '<a href="{{ update_profile }}">Manage preferences</a> · <a href="{{ unsubscribe }}">Unsubscribe</a></p>'
        '</body></html>'
    )
