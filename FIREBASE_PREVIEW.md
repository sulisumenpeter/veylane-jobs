# RolesAhead free hosting migration: staging checklist

**No purchase, billing account, Blaze upgrade, Cloud Functions, App Hosting or
Cloud Run.** Firebase Spark hosts only the public static frontend; the existing
Vercel Python feed and job pages remain the source of truth. The live Veylane
domain, backend, job sourcing, API data and existing project stay intact.

1. Confirm ownership of the exact site ID and Spark plan in Firebase. Create
   an explicitly authorized **preview channel**, not a live deployment. No
   externally visible production alias/redirect or billing change.
2. Use the exact verified preview channel URL to configure
   `ROLESAHEAD_WEB_ORIGIN` on the Vercel **staging** backend only. The Python
   GET feed emits one exact Access-Control-Allow-Origin, never a wildcard,
   credentialed CORS, or reflected origin; Date/Age are the only exposed
   custom headers. No POST, new provider, database or secret is involved.
   Verify the staging backend is publicly readable without a protection
   bypass secret. If not, stop; a protected preview is not a valid browser API.
3. Build the preview artifact:
   `python prepare_firebase.py --backend https://<verified-vercel-preview>`
   (or omit the argument to build against the existing production API, only
   after its exact CORS consent has been explicitly authorized and shipped).
   The script changes only a generated static folder, not the original site.
4. Set the verified project/site explicitly in the Firebase CLI; use
   `firebase hosting:channel:deploy review --project <verified-project-id>`.
   No live deploy yet. API requests go to the existing Vercel origin
   with credentials omitted. The staging Firebase site is noindex. Detail
   and sitemap links retain their existing stable Vercel destinations,
   including Firebase redirect rules for old paths. Signup remains disabled
   with the same truthful "not connected" message; no email gets sent.
5. Verify in an actual browser: homepage job count and card feed, search and
   region filters, matching, newsletter preview, talent page, direct employer
   apply links, closed detail 404 and protected source evidence. Test no
   CORS/JS errors and no paid services or side effects. Test an unrelated Origin
   cannot read the feed via browser CORS. Compare old domain behavior.
6. Only after owner approval: configure exact live frontend origin
   `https://rolesahead.web.app` on the existing backend and deploy the reviewed
   rebrand. Confirm live CORS and only then deploy Firebase live Hosting.
   Deliberately revise preview noindex/canonical and OG metadata to the
   verified live URL before launch; keep dynamic job pages canonical on their
   actual server until any separately approved migration of dynamic pages.
   Do not redirect existing URLs until new access and SEO behavior are verified.

Browser-local saved jobs, saved searches and theme settings are bound to
origins; the old browser data stays intact at its original URL. Do not claim
it migrates automatically to another host. If needed, add a separately
reviewed user-controlled export/import. New Firebase uses the same underlying
feed and existing API, without new storage or paid functions.

Newsletter delivery was disabled before this migration. The default preview
artifact explicitly fails closed. When an owner-approved provider setup,
verified exact origin and tested sending pipeline exist, an optional
`--newsletter-bridge` build routes status and consented signup to the fixed
Vercel backend with credentials omitted. The backend only allows the exact
owned Firebase origin and Content-Type-only POST preflight; no wildcard,
cross-origin credentials, auth cookies or secret in static files. Every
submission still requires consent, exact host/action Turnstile verification
and configured double opt-in. The original same-origin path remains intact.
Leave newsletter signup disabled until provider setup and verification are
complete; the review-only daily digest queue cannot send mail.
