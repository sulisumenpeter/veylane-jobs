import io
import json
import unittest
from unittest.mock import patch

from newsletter_service import (
    Config, BrevoProvider, InputError, ProviderError, TurnstileVerifier,
    subscribe, handle_get, handle_post, digest_jobs, digest_html, parse_signup,
)

CFG = Config("https://jobs.example.com", "provider-fake", 142, 18, "test-site", "test-secret")
ENV = {
    "VEYLANE_NEWSLETTER_ENABLED": "true", "VEYLANE_NEWSLETTER_ORIGIN": CFG.origin,
    "BREVO_NEWSLETTER_API_KEY": CFG.key, "BREVO_NEWSLETTER_LIST_ID": "142",
    "BREVO_NEWSLETTER_DOI_TEMPLATE_ID": "18",
    "VEYLANE_TURNSTILE_SITEKEY": CFG.turnstile_site, "VEYLANE_TURNSTILE_SECRET": CFG.turnstile_secret,
}
DATA = {
    "email": "test@example.invalid", "category": "Workflow Automation", "market": "Africa",
    "consent": True, "website": "", "challenge": "mock-token",
}
NOW = 2_000_000


class FakeProvider:
    def __init__(self, error=False):
        self.captured = None
        self.error = error

    def start(self, signup):
        self.captured = signup
        if self.error:
            raise ProviderError("Fake provider failure")


class FakeVerifier:
    def __init__(self, verified=True):
        self.verified = verified
        self.calls = []

    def verify(self, token):
        self.calls.append(token)
        return self.verified


class Handler:
    def __init__(self, headers=None, payload=b""):
        self.headers = headers or {}
        self.rfile = io.BytesIO(payload)
        self.wfile = io.BytesIO()
        self.sent_headers = {}

    def send_response(self, status):
        self.status = status

    def send_header(self, name, value):
        self.sent_headers[name] = value

    def end_headers(self):
        pass

    def result(self):
        return self.status, json.loads(self.wfile.getvalue())


def example_job(**overrides):
    value = {
        "title": "Automation Engineer", "url": "https://jobs.example.com/a",
        "company": "SampleCo", "source": "Trusted ATS", "posted": NOW - 3600,
        "expires": NOW + 3600, "location": "Remote, Kenya",
        "category": "Workflow Automation", "markets": ["Africa"],
    }
    value.update(overrides)
    return value


def feed(*rows):
    return {"updated": NOW - 500, "sources": {
        "Trusted ATS": {"ok": True, "last": NOW - 100},
        "Unreliable": {"ok": False, "last": NOW - 100},
        "Old": {"ok": True, "last": NOW - 86400},
    }, "jobs": list(rows)}


class NewsletterTests(unittest.TestCase):
    def test_config_fails_closed(self):
        self.assertIsNone(Config.from_env({}))
        self.assertEqual(Config.from_env(ENV), CFG)
        for key in ENV:
            with self.subTest(missing=key):
                self.assertIsNone(Config.from_env({**ENV, key: ""}))
        for origin in ("http://jobs.example.com", "https://jobs.example.com/path",
                       "https://user:pass@jobs.example.com", "https://jobs.example.com:4"):
            self.assertIsNone(Config.from_env({**ENV, "VEYLANE_NEWSLETTER_ORIGIN": origin}))

    def test_invalid_data_never_accesses_provider(self):
        provider, verifier = FakeProvider(), FakeVerifier()
        for values in (
            {"email": "joe\n@example.invalid"}, {"email": "a..b@example.invalid"},
            {"email": "a@-host.invalid"}, {"email": "x" * 65 + "@example.invalid"},
            {"consent": False}, {"consent": 1}, {"category": "fake"}, {"market": []},
            {"website": "bot"}, {"challenge": ""}, {"unexpected": "field"}
        ):
            with self.subTest(values=values):
                self.assertEqual(subscribe({**DATA, **values}, CFG, provider=provider, verifier=verifier)[0], 400)
        self.assertEqual(verifier.calls, [])
        self.assertIsNone(provider.captured)

    def test_double_opt_in_status_not_confirmation(self):
        provider, verifier = FakeProvider(), FakeVerifier()
        code, body = subscribe(DATA, CFG, provider=provider, verifier=verifier)
        self.assertEqual(code, 202)
        self.assertEqual(body["status"], "confirmation_requested")
        self.assertEqual(verifier.calls, [DATA["challenge"]])
        self.assertEqual(provider.captured, {k:DATA[k] for k in ("email", "category", "market")})
        self.assertNotIn(DATA["email"], json.dumps(body))

    def test_fail_closed_provider_and_challenge(self):
        provider = FakeProvider()
        self.assertEqual(subscribe(DATA, None, provider=provider, verifier=FakeVerifier())[0], 503)
        self.assertEqual(subscribe(DATA, CFG, provider=provider, verifier=FakeVerifier(False))[0], 400)
        self.assertIsNone(provider.captured)
        self.assertEqual(subscribe(DATA, CFG, provider=FakeProvider(True), verifier=FakeVerifier())[0], 503)

    def test_brevo_contract_no_unauthorized_recipients_or_list(self):
        calls = []
        def transport(url, payload, headers):
            calls.append((url, payload, headers))
            return 201, {}
        BrevoProvider(CFG, transport).start(parse_signup(DATA))
        url, payload, headers = calls[0]
        self.assertEqual(url, "https://api.brevo.com/v3/contacts/doubleOptinConfirmation")
        self.assertEqual(payload["email"], DATA["email"])
        self.assertEqual(payload["includeListIds"], [CFG.list_id])
        self.assertEqual(payload["templateId"], CFG.template_id)
        self.assertEqual(payload["attributes"], {"VJ_JOB_CATEGORY": DATA["category"], "VJ_REGION": DATA["market"]})
        self.assertEqual(payload["redirectionUrl"], CFG.origin + "/newsletter.html?confirmed=1")
        self.assertFalse(payload["contactPixelTrackingConsent"])
        self.assertEqual(headers["api-key"], CFG.key)
        self.assertNotIn("challenge", payload)

    def test_challenge_bound_to_site_and_action(self):
        good = {"success": True, "hostname": "jobs.example.com", "action": "newsletter_signup"}
        for payload in (good, {**good, "hostname": "other.example.com"},
                        {**good, "action": "other"}, {**good, "success": False}):
            verify = TurnstileVerifier(CFG, lambda *a: (200, payload))
            self.assertEqual(verify.verify("fake"), payload == good)

    def test_http_fail_closed_and_public_status(self):
        with patch("newsletter_service.Config.from_env", return_value=None):
            h = Handler()
            handle_get(h)
            self.assertEqual(h.result()[1]["available"], False)
            self.assertEqual(h.sent_headers["Cache-Control"], "no-store")
            h = Handler()
            handle_post(h)
            self.assertEqual(h.status, 503)
        with patch("newsletter_service.Config.from_env", return_value=CFG):
            h = Handler()
            handle_get(h)
            code, body = h.result()
            self.assertEqual(code, 200)
            self.assertEqual(body["sitekey"], CFG.turnstile_site)
            self.assertNotIn(CFG.turnstile_secret, json.dumps(body))
            self.assertNotIn(CFG.key, json.dumps(body))

    def test_http_request_limits_and_origin(self):
        with patch("newsletter_service.Config.from_env", return_value=CFG):
            h = Handler({"Origin": "https://other.example.com"})
            handle_post(h)
            self.assertEqual(h.status, 403)
            h = Handler({"Origin": CFG.origin, "Content-Type": "text/plain"})
            handle_post(h)
            self.assertEqual(h.status, 415)
            for length in ("5000", "-1", "oops"):
                h = Handler({"Origin": CFG.origin, "Content-Type": "application/json", "Content-Length": length})
                handle_post(h)
                self.assertIn(h.status, (400, 413))
            h = Handler({"Origin": CFG.origin, "Content-Type": "application/json", "Content-Length": "2"}, b"[}")
            handle_post(h)
            self.assertEqual(h.status, 400)

    def test_http_signup_with_mock_adapters(self):
        payload = json.dumps(DATA).encode()
        headers = {"Origin": CFG.origin, "Content-Type": "application/json; charset=utf-8",
                   "Content-Length": str(len(payload)), "Sec-Fetch-Site": "same-origin"}
        provider = FakeProvider()
        with patch("newsletter_service.Config.from_env", return_value=CFG), patch(
            "newsletter_service.BrevoProvider", return_value=provider
        ), patch("newsletter_service.TurnstileVerifier", return_value=FakeVerifier()):
            h = Handler(headers, payload)
            handle_post(h)
            self.assertEqual(h.result()[0], 202)
            self.assertEqual(provider.captured["email"], DATA["email"])
            self.assertEqual(h.sent_headers["Cache-Control"], "no-store")
        self.assertNotIn(DATA["email"], h.wfile.getvalue().decode())

    def test_digest_no_old_expired_unknown_or_duplicate_entries(self):
        good = example_job()
        data = feed(good, dict(good), example_job(posted=NOW-86400), example_job(expires=NOW),
                    example_job(posted=NOW+1), example_job(source="Unreliable"),
                    example_job(source="Old"), example_job(source="Missing"),
                    example_job(url="javascript:alert(1)"), example_job(url="https://evil@example.com/"))
        self.assertEqual(digest_jobs(data, NOW), [good])
        self.assertEqual(digest_jobs(data, NOW, market="Europe"), [])
        self.assertEqual(digest_jobs(data, NOW, category="AI Research"), [])
        self.assertEqual(digest_jobs({**data, "updated": NOW-86400}, NOW), [])

    def test_digest_uses_actual_safe_links_and_opt_out(self):
        j = example_job(title='<script>danger</script>{{ test }}')
        output = digest_html(feed(j), CFG.origin, now=NOW, category="Workflow Automation", market="Africa")
        self.assertNotIn("<script>", output)
        self.assertIn("&lt;script&gt;", output)
        self.assertIn("&#123;&#123;", output)
        self.assertNotIn("{{ test }}", output)
        self.assertIn(j["url"], output)
        self.assertIn("{{ update_profile }}", output)
        self.assertIn("{{ unsubscribe }}", output)
        self.assertIn("category=Workflow+Automation&amp;market=Africa", output)
        self.assertIn("No fresh listings", digest_html(feed(), CFG.origin, now=NOW))


if __name__ == "__main__":
    unittest.main()
