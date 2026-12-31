# RolesAhead daily job alerts

Status: staged feature, email delivery intentionally disabled until a dedicated
mailing provider and anti-abuse configuration are set up and tested. The
newsletter page works for anonymous visitors now: category and advertised
hiring-region preferences, a live preview of jobs posted in the past 24 hours,
and source links. It uses the existing public board feed, without touching the
board's refresh policy or job data.

## Before enabling subscriber collection

1. In an approved Brevo account, create a **dedicated** RolesAhead daily-alert list
   (not a customer or cold-outreach list). Create the text contact attributes
   `VJ_JOB_CATEGORY` and `VJ_REGION`; allowed categories and regions are in
   `newsletter_service.py`.
2. Create a double-opt-in transactional template using Brevo's confirmation link
   placeholder and appropriate sender/verified domain. Explain that the person
   has requested RolesAhead alerts, require their explicit confirmation, and
   include the appropriate privacy/sender information. Test a single
   owner-controlled address only after explicit approval. Contacts must not be
   imported, auto-confirmed, or moved into this list without their consent.
3. Configure a Brevo profile-update form for those two attributes and an
   unsubscribe option. Every marketing campaign must include unsubscribe and
   secure profile-update links. Use the provider's unique per-contact links; no
   public unauthenticated update/unsubscribe endpoint exists. Respect the
   subscriber's opt-out and do not resubscribe anyone without fresh consent.
4. Create a site-specific Cloudflare Turnstile widget for the production
   hostname. Set the WAF/rate controls suitable for a public sign-up endpoint
   before exposure; Turnstile tokens are server-validated but are not an
   unlimited-send guarantee. Verify hostname/action and test in a dedicated
   staging/account configuration using non-production credentials; never mix
   preview subscribers with real contacts.
5. Set these deployment environment variables securely, separate from any
   unrelated business email configuration:

   | Variable | Purpose |
   |---|---|
   | `VEYLANE_NEWSLETTER_ENABLED` | Exactly `true` enables opt-in requests; omit for staged/disabled mode |
   | `VEYLANE_NEWSLETTER_ORIGIN` | Exact owned HTTPS frontend origin, e.g. `https://rolesahead.web.app` only after verified ownership |
   | `ROLESAHEAD_NEWSLETTER_CROSS_ORIGIN_ENABLED` | Exactly `true` only for the owned Firebase origin/verified preview channel; omit for the existing Vercel same-origin site |
   | `BREVO_NEWSLETTER_API_KEY` | Dedicated server-only credential; never commit or return |
   | `BREVO_NEWSLETTER_LIST_ID` | Positive integer ID of the dedicated list |
   | `BREVO_NEWSLETTER_DOI_TEMPLATE_ID` | Positive integer ID of the active DOI template |
   | `VEYLANE_TURNSTILE_SITEKEY` | Public key of the site-specific anti-abuse widget |
   | `VEYLANE_TURNSTILE_SECRET` | Private server-only widget key |

   A Firebase bridge artifact is optional: `python prepare_firebase.py
   --backend <verified-public-backend> --newsletter-bridge --out <fresh-output>`.
   The default build stays disabled. The configured bridge only accepts the
   exact Firebase origin, JSON/Content-Type-only preflight, consent and
   verified challenge; no wildcard CORS, credentials, extra third-party origins
   or new backend. The status endpoint still fails closed if any provider
   variable is missing. A protected Vercel backend cannot serve the public
   browser; never disclose a protection token or weaken preview protection.
   The original same-origin security policy remains intact.

   A configured status is not proof the provider has been connected correctly.
   A successful POST returns **202 confirmation_requested**, not confirmed
   subscription. A partial/missing configuration fails closed (503) and
   preserves the job preview; invalid input and verification failures never
   call the DOI endpoint. The app does not store subscriber email in local
   storage, public data, the job feed, or server logs.

## Daily content preparation

Generate the review-only HTML from the actual existing feed, for a matching
confirmed-subscriber segment:

```bash
python generate_newsletter_digest.py \
  --site-origin https://veylane-jobs.vercel.app \
  --category "Workflow Automation" --market Africa \
  --out /tmp/veylane-daily-automation-africa.html
```

Use `--feed-file public/jobs.json` for offline verification. The generator
requires a fresh feed and healthy source, filters the last 24 hours, excludes
expired and duplicate URLs, escapes feed text, and limits each digest to 12
jobs. It only creates an HTML file for inspection; **no campaign API call,
email send, or schedule is implemented or enabled by the generator**. If no
fresh jobs match, skip the day's send.

For eventual daily delivery, set up Brevo segments based on the confirmed list
AND matching exact category/region attributes. A person choosing "All
categories"/"All regions" belongs to the matching all-interest segment; use
mutually exclusive category-region combinations to avoid receiving several
roundups in one day. Batch only groups with confirmed subscribers and new
jobs; suppress unsubscribes and blocked addresses in the provider. Upload the
reviewed HTML to a draft campaign (the two provider template placeholders are
already included), select the matching segment and custom profile-update form,
test delivery explicitly, and only then activate a separately approved daily
scheduler with durable day+segment idempotency and conservative free-tier
limits. Do not automatically send repeated drafts, repeat uncertain submissions,
or promise daily delivery until that scheduler and a real receipt are verified.

Confirm applicable sender identification, privacy, consent and opt-out
requirements for each relevant market before enabling. Never fabricate a
sender address or use unrelated contacts. This design keeps the job board
available while activation and provider compliance are pending.

## Staging review queue (no send)

The review-only batch preparer accepts a current aggregate provider report of
disjoint **exact** category/region segment counts, with the observed time and
verified remaining daily free-tier quota. No personal email/recipient lists:

```json
{
  "observed_at": 0,
  "remaining_daily_quota": 300,
  "segments": [
    {"category": "Workflow Automation", "market": "Africa", "confirmed_count": 5}
  ]
}
```

This is an illustrative schema, not a real provider report. Replace the
timestamp, counts and quota only with current verified provider evidence.
The exact category and region preference pair must be exclusive, including
the "All" choices. For an authorized current report:

```bash
python prepare_daily_digests.py --feed-file /private/current-job-feed.json \
  --aggregate-report /private/current-segment-counts.json \
  --site-origin https://rolesahead.web.app --out /private/review-queue
```

The queue creates one immutable Lagos-date batch, digest SHA-256 and a
review-only manifest. It skips zero recipients or no fresh jobs, rejects
duplicate segments, stale reports and over-budget batches, limits the planned
recipient count to 200 or verified remaining quota less 50 (whichever is
smaller), leaves room for confirmations/shared usage, and reuses the same
day's batch after verifying hashes. It does not create campaigns, call Brevo,
or write an actual-send receipt. Local output is an offline review mechanism,
**not** durable production idempotency or a scheduled sender.

## Exact provider activation order

- Use the verified existing Brevo free account (no card, paid plan or new
  subscription). Confirm available quota and verified sender identity/domain.
  The official free tier provides 300 sends/day shared with other campaigns
  and transactional email; the queue's conservative limit is intentionally
  lower. Do not count the plan quota as a live available balance.
- Create the distinct RolesAhead list and exact two preference attributes.
  Verify the actual list and DOI template IDs, template uses
  `{{ params.DOIurl }}`, sender identity and proper consent/unsubscribe links;
  never reuse a customer list. Configure the provider profile-update form.
- Create and verify the exact-site free Turnstile widget, both authorized
  host and action `newsletter_signup`, with provider/rate protection;
  credentials go directly to scoped Vercel Secrets, never public files.
- Set exact origin and cross-origin config (when Firebase), all isolated
  server settings, and leave enable flag unset until the provider and real
  pipeline are verified. A single owner-controlled confirmation message and
  click requires explicit owner permission; verify DOI request receipt,
  confirmed list membership after click, opt-out and profile update.
- Confirm scheduling/mutually exclusive segment selection, actual shared
  quota, durable date+segment dispatch claims and send status receipts. Only
  then enable marketing delivery under separate explicit owner approval.
  This repo stages the review queue, not a sending cron or email scheduler.
- If provider setup is incomplete, keep the signup UI disabled and the
  current board usable. No evidence of delivery must ever be inferred from
  configuration flags, generated drafts or mock adapters.

## Test commands (offline; no provider contact)

```bash
python -m unittest test_newsletter -v
node --check public/newsletter.js
```

The adapters are mocked for HTTP payload verification, consent and challenge
validation, provider failures, no-store status, response limits, host binding,
digest freshness and HTML escaping. External status remains unverified until
an explicitly approved dedicated integration is configured.

## Provider documentation

- Brevo free limits: https://help.brevo.com/hc/en-us/articles/208580669-FAQs-What-are-the-limits-of-the-Free-plan
- Brevo DOI: https://developers.brevo.com/reference/create-doi-contact
- Brevo profile update: https://help.brevo.com/hc/en-us/articles/360003644360-Update-your-contacts-details-and-preferences-profile-update-form
- Brevo template placeholders: https://help.brevo.com/hc/en-us/articles/4402386448530--Manual-Personalize-your-messages-with-dynamic-content-Brevo-Template-Language
- Cloudflare Turnstile server validation: https://developers.cloudflare.com/turnstile/get-started/server-side-validation/

## Mailjet hosted-form review (31 December 2026)

Mailjet is a **separate, private review** of the alternative provider, not a
replacement for the Brevo API or an enabled site feature. The actual Mailjet
form was configured with 14 category choices and 7 region choices (including
the two "All" options), explicit consent, a Cloudflare challenge and provider
double opt-in. The provider's confirmation-to-list flow still needs a real
owner-controlled test and an authenticated sender. A native test reached Gmail
Spam and failed DMARC when sent from the free Gmail address. No public
subscribers, scheduled campaigns or deliveries are enabled by this build.

Generate a separate, ignored review artifact from the repository root:

```bash
python prepare_firebase.py --mailjet-review --out firebase-dist-mailjet-review
```

This opt-in flag is off by default, cannot be combined with the Brevo bridge,
and refuses the site's source directory or default Firebase artifact. The
existing Firebase deployment configuration still selects `firebase-dist`,
not the private review directory. Do not deploy or publicly distribute the
review. Noindex alone is not authentication.

The homepage's existing bottom alert section and the newsletter page contain a
user-initiated link to the exact configured Mailjet hosted form. The link opens
in a new tab with no referrer, no pre-filled email, no embedded third-party
JavaScript, no API credentials, no contact imports and no special CSP or CORS
exceptions. Form submission, CAPTCHA, consent and confirmation remain with
Mailjet. The newsletter's original preview category/region controls still
filter actual, recent feed data; they are not automatically transmitted to
Mailjet. The regular site and the default-disabled Brevo flow are unchanged.

**Release gates:** verify the sender's authentication and actual inbox delivery;
verify one owner-authorized signup, genuine confirmation email, confirmed
membership only after confirmation, preference storage, unsubscribe and
suppression handling; verify the exact free-plan campaign functionality,
limits, durable idempotency and actual sending receipts. Mailjet's free plan
does not provide audience segmentation; captured preference properties are
not proof that personalized delivery is available. Do not work around paid
segmentation with transactional sends or contact imports. Leave personalized
daily alerts disabled unless a supported, verified no-cost route is approved.
No public activation or production change without explicit approval.

Tests (no provider calls):

```bash
python -m unittest discover -v
node --test test_*.js
```

The generated private newsletter script is executed against the checked-in
actual feed snapshot as of its refresh time, including selected category and
region, no-results, stale-feed and unavailable states. This is historical
fixture verification, not live job eligibility or delivery. An optional local
browser verification uses a network-isolated Playwright context, intercepting
the exact provider link without contacting or submitting to Mailjet:

```bash
python prepare_firebase.py --out firebase-dist-mailjet-off
CHROMIUM=/path/to/installed/chromium node verify_mailjet_review_browser.js \
  firebase-dist-mailjet-review firebase-dist-mailjet-off
```

The installed browser wrapper in the current environment points to a missing
Chromium executable, so the local browser check is not yet verified. Do not
call it passed based on the static and DOM checks.
