import hashlib
import json
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path

from mailjet_review import MAILJET_FORM_URL
from prepare_firebase import build, PRODUCTION_API


class Page(HTMLParser):
    def __init__(self, raw):
        super().__init__(convert_charrefs=True)
        self.tags = []
        self.feed(raw)

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))

    def find(self, tag=None, **attrs):
        return [a for t, a in self.tags if (tag is None or t == tag)
                and all(a.get(k) == v for k, v in attrs.items())]


class MailjetReviewTests(unittest.TestCase):
    def test_private_links_only_in_explicit_review(self):
        with tempfile.TemporaryDirectory() as d:
            off, bridge, review = (Path(d) / n for n in ("off", "bridge", "firebase-dist-mailjet-review"))
            originals = {n: hashlib.sha256((Path("public") / n).read_bytes()).digest()
                         for n in ("index.html", "newsletter.html", "newsletter.js")}
            build(out=off)
            build(out=bridge, newsletter_bridge=True)
            build(out=review, mailjet_review=True)
            for path in (off, bridge):
                for name in ("index.html", "newsletter.html", "newsletter.js"):
                    self.assertNotIn(MAILJET_FORM_URL, (path / name).read_text())
                    self.assertEqual(hashlib.sha256((Path("public") / name).read_bytes()).digest(), originals[name])
            for name in ("index.html", "newsletter.html"):
                raw = (review / name).read_text()
                page = Page(raw)
                links = page.find("a", href=MAILJET_FORM_URL)
                self.assertEqual(len(links), 1)
                self.assertIn("Private review", raw)
                self.assertEqual(links[0]["target"], "_blank")
                self.assertEqual(links[0]["rel"], "noopener noreferrer")
                self.assertEqual(links[0]["referrerpolicy"], "no-referrer")
                self.assertFalse(page.find("iframe"))
                self.assertFalse(page.find("input", name="email"))
                self.assertFalse(page.find("form", action="/api/newsletter"))
                self.assertNotIn("newsletter-signup.js", raw)
                self.assertNotIn("homepage-newsletter.js", raw)
                self.assertNotIn("pas-nc-embedded", raw)
                self.assertIn("data-mailjet-review-link", links[0])
            for path in (off, review):
                self.assertFalse(json.loads((path / "newsletter-status.json").read_text())["available"])
            self.assertEqual((review / "robots.txt").read_text(), "User-agent: *\nDisallow: /\n")

    def test_review_keeps_preview_filters_and_board_unchanged(self):
        with tempfile.TemporaryDirectory() as d:
            off, review = Path(d)/"off", Path(d)/"firebase-dist-mailjet-review"
            build(out=off)
            build(out=review, mailjet_review=True)
            page = Page((review/"newsletter.html").read_text())
            for id_ in ("nl-category", "nl-market", "newsletter-preview", "nl-preview-status", "nl-jobs"):
                self.assertEqual(len(page.find(id=id_)), 1)
            js = (review/"newsletter.js").read_text()
            self.assertNotIn("VeylaneNewsletter.mount", js)
            self.assertNotIn("form.elements", js)
            self.assertIn("category.addEventListener('change', preview)", js)
            self.assertIn("market.addEventListener('change', preview)", js)
            self.assertIn("watchFeed", js)
            for file in ("app.js", "feed.js", "jobs.html", "jobs.json", "match.js", "match.html"):
                self.assertEqual((review/file).read_bytes(), (off/file).read_bytes())
            self.assertIn(PRODUCTION_API+"/api/jobs?view=", (review/"feed.js").read_text())
            self.assertNotIn("Mailjet", (review/"newsletter-signup.js").read_text())

    def test_reject_combined_or_default_review_output(self):
        with tempfile.TemporaryDirectory() as d:
            both = Path(d)/"both"
            with self.assertRaisesRegex(ValueError, "either"):
                build(out=both, newsletter_bridge=True, mailjet_review=True)
            self.assertFalse(both.exists())
        with self.assertRaisesRegex(ValueError, "private review"):
            build(mailjet_review=True)
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError, "private review"):
                build(out=Path(d)/"arbitrary", mailjet_review=True)
        with self.assertRaisesRegex(ValueError, "private review"):
            build(out=Path("public")/"firebase-dist-mailjet-review", mailjet_review=True)
        with self.assertRaisesRegex(ValueError, "private review"):
            build(out=Path("firebase-dist")/"firebase-dist-mailjet-review", mailjet_review=True)
        # Default Firebase configuration remains explicitly bound to the old artifact.
        self.assertEqual(json.loads(Path("firebase.json").read_text())["hosting"]["public"], "firebase-dist")

    def test_review_rejects_untrusted_backend(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/"firebase-dist-mailjet-review"
            with self.assertRaises(ValueError):
                build(out=path, mailjet_review=True, backend="https://evil.example")
            self.assertFalse(path.exists())


if __name__ == "__main__":
    unittest.main()
