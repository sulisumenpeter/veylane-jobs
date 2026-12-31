import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from dataclasses import replace
from test_newsletter import CFG,ENV,DATA,FakeProvider,FakeVerifier,Handler
from newsletter_service import Config,handle_get,handle_options,handle_post
from prepare_firebase import build,PRODUCTION_API

ORIGIN="https://rolesahead.web.app"
FIREBASE_CONFIG=replace(CFG,origin=ORIGIN,firebase_cross_origin=True)
FIREBASE_ENV={**ENV,"VEYLANE_NEWSLETTER_ORIGIN":ORIGIN,
    "ROLESAHEAD_NEWSLETTER_CROSS_ORIGIN_ENABLED":"true"}

class FirebaseEmailBridgeTests(unittest.TestCase):
    def test_separate_exact_origin_switch(self):
        self.assertEqual(Config.from_env(FIREBASE_ENV),FIREBASE_CONFIG)
        self.assertIsNone(Config.from_env({**FIREBASE_ENV,"ROLESAHEAD_NEWSLETTER_CROSS_ORIGIN_ENABLED":""}))
        self.assertIsNone(Config.from_env({**FIREBASE_ENV,"VEYLANE_NEWSLETTER_ORIGIN":"https://evil.example"}))
        self.assertIsNone(Config.from_env({**FIREBASE_ENV,"VEYLANE_NEWSLETTER_ORIGIN":"https://rolesahead.web.app.evil.example"}))
        self.assertIsNotNone(Config.from_env({**FIREBASE_ENV,"VEYLANE_NEWSLETTER_ORIGIN":"https://rolesahead--review-123.web.app"}))

    def test_status_exact_origin_and_no_secrets_or_credentials(self):
        with patch("newsletter_service.Config.from_env", return_value=FIREBASE_CONFIG):
            good=Handler({"Origin":ORIGIN});handle_get(good)
            self.assertTrue(good.result()[1]["available"])
            self.assertEqual(good.sent_headers["Access-Control-Allow-Origin"],ORIGIN)
            self.assertNotIn("Access-Control-Allow-Credentials",good.sent_headers)
            self.assertNotIn(FIREBASE_CONFIG.key,good.wfile.getvalue().decode())
            self.assertNotIn(FIREBASE_CONFIG.turnstile_secret,good.wfile.getvalue().decode())
            for origin in ("https://evil.example","https://rolesahead.web.app.evil.example","null",""):
                bad=Handler({"Origin":origin});handle_get(bad)
                self.assertFalse(bad.result()[1]["available"])
                self.assertNotIn("Access-Control-Allow-Origin",bad.sent_headers)

    def test_preflight_exact_post_and_content_type_only(self):
        with patch("newsletter_service.Config.from_env",return_value=FIREBASE_CONFIG):
            headers={"Origin":ORIGIN,"Access-Control-Request-Method":"POST","Access-Control-Request-Headers":"content-type"}
            h=Handler(headers);handle_options(h)
            self.assertEqual(h.status,204);self.assertEqual(h.sent_headers["Access-Control-Allow-Origin"],ORIGIN)
            self.assertEqual(h.sent_headers["Access-Control-Allow-Methods"],"POST")
            self.assertEqual(h.sent_headers["Access-Control-Allow-Headers"],"Content-Type")
            self.assertEqual(h.wfile.getvalue(),b"")
            for mutation in ({"Origin":"https://evil.example"},{"Access-Control-Request-Method":"DELETE"},{"Access-Control-Request-Headers":"authorization,content-type"}):
                bad=Handler({**headers,**mutation});handle_options(bad)
                self.assertEqual(bad.status,403)
                self.assertNotIn("Access-Control-Allow-Origin",bad.sent_headers)
        with patch("newsletter_service.Config.from_env",return_value=None):
            h=Handler(headers);handle_options(h);self.assertEqual(h.status,403)

    def test_post_only_exact_verified_firebase_and_challenge(self):
        payload=json.dumps(DATA).encode()
        headers={"Origin":ORIGIN,"Sec-Fetch-Site":"cross-site","Content-Type":"application/json","Content-Length":str(len(payload))}
        provider=FakeProvider();verifier=FakeVerifier()
        with patch("newsletter_service.Config.from_env",return_value=FIREBASE_CONFIG),patch("newsletter_service.BrevoProvider",return_value=provider),patch("newsletter_service.TurnstileVerifier",return_value=verifier):
            bad=Handler({**headers,"Origin":"https://evil.example"},payload);handle_post(bad)
            self.assertEqual(bad.status,403);self.assertIsNone(provider.captured);self.assertEqual(verifier.calls,[])
            good=Handler(headers,payload);handle_post(good)
            self.assertEqual(good.result()[0],202)
            self.assertEqual(good.result()[1]["status"],"confirmation_requested")
            self.assertEqual(good.sent_headers["Access-Control-Allow-Origin"],ORIGIN)
            self.assertEqual(provider.captured["email"],DATA["email"])
        with patch("newsletter_service.Config.from_env",return_value=CFG):
            h=Handler({**headers,"Origin":CFG.origin},payload);handle_post(h)
            self.assertEqual(h.status,403) # existing same-origin protections preserved
        with patch("newsletter_service.Config.from_env",return_value=None):
            h=Handler(headers,payload);handle_post(h)
            self.assertEqual(h.status,503)

    def test_artifact_bridge_default_disabled_opt_in_only(self):
        with tempfile.TemporaryDirectory() as d:
            off,bridge=Path(d)/"off",Path(d)/"bridge"
            build(out=off);build(out=bridge,newsletter_bridge=True)
            off_script=(off/"newsletter-signup.js").read_text()
            bridge_script=(bridge/"newsletter-signup.js").read_text()
            self.assertIn("fetcher('/newsletter-status.json'",off_script)
            self.assertEqual(bridge_script.count("fetcher('"+PRODUCTION_API+"/api/newsletter'"),2)
            self.assertEqual(bridge_script.count("credentials:'omit'"),2)
            self.assertNotIn("fetcher('/api/newsletter'",bridge_script)
            self.assertNotIn(FIREBASE_CONFIG.key,bridge_script)
            self.assertNotIn(FIREBASE_CONFIG.turnstile_secret,bridge_script)
