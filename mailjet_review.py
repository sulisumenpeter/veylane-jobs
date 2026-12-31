"""Build a private Mailjet signup review, without activating the email service.

The provider URL is hard-coded to the one owner-configured protected form.
The review uses a normal user-initiated link (not an iframe, a background
request, or a server-side contact import). The Mailjet form owns CAPTCHA,
explicit consent, preferences, and double opt-in.
"""
from pathlib import Path
import html
import re

MAILJET_FORM_URL = "https://1g5rx.mjt.lu/wgt/1g5rx/svm2/form?c=7ce5de13"


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError("Mailjet review source has changed; refusing to build an ambiguous artifact.")
    return text.replace(old, new, 1)


def replace_block(text, pattern, replacement):
    text, count = re.subn(pattern, lambda _: replacement, text, flags=re.S)
    if count != 1:
        raise ValueError("Expected one Mailjet review block; source needs review.")
    return text


def form_link(css_class):
    # No email or preference is supplied via query parameters, so the visitor
    # enters all data at the provider's verified form, after an intentional click.
    return (
        f'<a class="{css_class}" data-mailjet-review-link href="{html.escape(MAILJET_FORM_URL, quote=True)}" '
        'target="_blank" rel="noopener noreferrer" referrerpolicy="no-referrer">'
        'Open secure signup form <span aria-hidden="true">↗</span></a>'
    )


def apply_mailjet_review(out: Path):
    home = out / "index.html"
    source = home.read_text(encoding="utf-8")
    source = replace_once(
        source,
        "Preview fresh roles by category and hiring region. Optional email alerts will be available once delivery is connected.",
        "Preview fresh roles by category and hiring region. Email delivery remains under test.",
    )
    source = replace_once(
        source,
        "Preview fresh AI, automation, customer success and digital roles. Personalized daily email alerts will be available when our delivery service is connected.",
        "Preview fresh AI, automation, customer success and digital roles. The secure signup form is available for this private review only.",
    )
    source = replace_block(
        source,
        r'<form id="home-newsletter-form"[^>]*>.*?</form>',
        '<div class="homeAlertsForm mailjet-review" aria-label="Private email signup review">'
        '<p class="homeAlertsLabel">Private review · email delivery and confirmation are not yet verified.</p>'
        + form_link("homeAlertsButton")
        + '<p class="homeAlertsStatus">The form opens in a new tab on Mailjet. Choose your category and region there, agree to receive alerts and confirm your email. Do not sign up unless you are testing the form.</p></div>',
    )
    source = replace_once(
        source,
        '<script defer src="newsletter-signup.js?v=rolesahead-newsletter-bridge"></script><script defer src="homepage-newsletter.js"></script>',
        "",
    )
    home.write_text(source, encoding="utf-8")

    newsletter = out / "newsletter.html"
    source = newsletter.read_text(encoding="utf-8")
    source = replace_once(
        source,
        '<form id="newsletter-form" method="post" action="/api/newsletter">',
        '<div id="newsletter-preview-controls" class="nl-preview-controls">',
    )
    source = replace_block(
        source,
        r'<div id="nl-signup">.*?<p class="nl-note">We use your email.*?</p>\s*</form>',
        '<div class="mailjet-review" aria-label="Private email signup review">'
        '<p id="nl-status">Private review only. Email delivery and double opt-in are not yet verified.</p>'
        '<p class="nl-note">The selections above only filter today’s preview. To test signup, choose your preferences again on the secure Mailjet form. It opens in a new tab.</p>'
        + form_link("primary mailjet-review-button")
        + '<p class="nl-note">Mailjet collects your email, category, region and explicit consent. Do not subscribe unless you are reviewing the form.</p>'
        '</div></div>',
    )
    source = replace_once(
        source,
        "Submitting the form only requests a confirmation link. Open it from your own inbox before you're subscribed.",
        "Mailjet is configured to require a confirmation link from your own inbox. Delivery is still being tested.",
    )
    source = replace_once(
        source,
        "Already receiving our alerts? Use the personal Manage preferences link in a newsletter email to update your region and career interest securely.",
        "Choose your category and hiring region on the signup form. Preference changes after signup are not yet verified in this review.",
    )
    source = replace_once(
        source,
        "Use the Unsubscribe link in any alert email to stop receiving it. Never pay to apply for a RolesAhead listing.",
        "Unsubscribe controls will be tested before alerts are enabled. Never pay to apply for a RolesAhead listing.",
    )
    source = replace_once(source, '<script src="/newsletter-signup.js?v=rolesahead-newsletter-bridge" defer></script>\n', "")
    newsletter.write_text(source, encoding="utf-8")

    # The detailed page's preview was previously coupled to the Brevo form.
    # Only change the generated review script; the normal site remains intact.
    script = out / "newsletter.js"
    source = script.read_text(encoding="utf-8")
    source = replace_once(source,
        "const form = byId('newsletter-form'), category = byId('nl-category'), market = byId('nl-market');",
        "const category = byId('nl-category'), market = byId('nl-market');")
    source = replace_once(source,
        "const status = byId('nl-status'), previewStatus = byId('nl-preview-status'), cards = byId('nl-jobs');",
        "const previewStatus = byId('nl-preview-status'), cards = byId('nl-jobs');")
    source = replace_once(source,
        "  const email = byId('nl-email'), consent = form.elements.consent, submit = byId('nl-submit');\n", "")
    source = replace_once(source,
        "  VeylaneNewsletter.mount({form,email,category,market,consent,submit,status,challenge:byId('nl-challenge')});\n", "")
    script.write_text(source, encoding="utf-8")

    css = out / "newsletter.css"
    css.write_text(css.read_text(encoding="utf-8") + """
/* Private Mailjet review only */
.nl-preview-controls label{display:block;font-size:13px;font-weight:650;color:var(--ink);margin:0 0 15px}
.mailjet-review-button{display:flex;justify-content:center;text-align:center;padding:13px;margin:12px 0;width:100%}
.mailjet-review a:focus-visible{outline:2px solid var(--brand);outline-offset:3px}
""", encoding="utf-8")
