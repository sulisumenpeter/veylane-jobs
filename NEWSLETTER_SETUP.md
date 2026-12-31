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
   | `VEYLANE_NEWSLETTER_ORIGIN` | Exact HTTPS origin, e.g. `https://veylane-jobs.vercel.app` |
   | `BREVO_NEWSLETTER_API_KEY` | Dedicated server-only credential; never commit or return |
   | `BREVO_NEWSLETTER_LIST_ID` | Positive integer ID of the dedicated list |
   | `BREVO_NEWSLETTER_DOI_TEMPLATE_ID` | Positive integer ID of the active DOI template |
   | `VEYLANE_TURNSTILE_SITEKEY` | Public key of the site-specific anti-abuse widget |
   | `VEYLANE_TURNSTILE_SECRET` | Private server-only widget key |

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

- Brevo DOI: https://developers.brevo.com/reference/create-doi-contact
- Brevo profile update: https://help.brevo.com/hc/en-us/articles/360003644360-Update-your-contacts-details-and-preferences-profile-update-form
- Brevo template placeholders: https://help.brevo.com/hc/en-us/articles/4402386448530--Manual-Personalize-your-messages-with-dynamic-content-Brevo-Template-Language
- Cloudflare Turnstile server validation: https://developers.cloudflare.com/turnstile/get-started/server-side-validation/
