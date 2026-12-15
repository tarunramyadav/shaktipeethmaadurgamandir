# Daily shringar alert

Every morning at about 10:05 India time, `.github/workflows/shringar-alert.yml` runs
`tools/shringar_alert.py`. If today's shringar photo is not up yet, it alerts the admin
through each channel that is set up: an **ntfy** push notification (in use now) and/or a
**WhatsApp** message (for later). Both open the admin page. If the photo is already up,
or no channel is set up, it sends nothing.

The check reads `tools/snapshot.json`, which the "Mandir website sync" updates at 9:47.
So a photo uploaded before 9:47 counts. A photo uploaded later shows on the admin page at
once and on the website after the next sync.

## ntfy push notification (in use)

Free, no account and no phone number needed.

1. GitHub repo → Settings → Secrets and variables → Actions → **New repository secret**:
   `NTFY_TOPIC` = the private topic name (keep it out of the code; anyone who knows it can
   read or send to it).
2. Admin's phone: install **ntfy** (Play Store / App Store) → tap **+** → enter the same
   topic name → Subscribe. Allow notifications.
3. Test: Actions → *Shringar alert* → *Run workflow*, untick *Only check*.

Optional: the `UPLOAD_URL` secret (upload link the notification opens; see below), or the `ADMIN_URL` variable (default the admin page),
`NTFY_SERVER` (default `https://ntfy.sh`).

## Upload link (no sign-in for the admin)

The admin uploads today's shringar photo from a small page, with no Claude or Google sign-in:
`https://<worker>.workers.dev/?k=<UPLOAD_KEY>`, then the PIN. The page shrinks the photo on the
phone (which also removes location data). The service (`tools/upload-worker/worker.js`, a free
Cloudflare Worker) commits it to `tools/uploads/` and records it in `tools/shringar_uploads.json`.
The *Rebuild site after shringar upload* workflow then publishes the website within a few minutes.
Uploads go live without review, so the page asks for deity photos only, no faces.

The build applies these uploads on top of the admin page's content (same or newer date wins),
so the daily sync does not overwrite them. Uploads do not appear on the claude.ai admin page.

One-time setup (Tarun):
1. **GitHub key:** github.com → Settings → Developer settings → Personal access tokens →
   *Fine-grained tokens* → Generate new token. Repository access: *Only select repositories* →
   this repo. Permissions → Repository → **Contents: Read and write** (nothing else).
   Expiration: up to a year; set a reminder to renew it.
2. **Cloudflare:** sign up free at dash.cloudflare.com → *Workers & Pages* → *Create* →
   *Create Worker* → name `mdm-upload` → Deploy → *Edit code* → replace everything with
   `tools/upload-worker/worker.js` → Deploy.
3. Worker → *Settings* → *Variables and secrets* → add three **Secrets**:
   `GITHUB_TOKEN` (step 1), `UPLOAD_KEY` (long random key), `UPLOAD_PIN` (4–6 digits).
4. The upload link is `https://mdm-upload.<your-subdomain>.workers.dev/?k=<UPLOAD_KEY>`.
   Add it to GitHub as the repository secret `UPLOAD_URL`, so the morning alert opens it.
5. Share the link and PIN only with the admins. To lock someone out, change `UPLOAD_KEY`
   and/or `UPLOAD_PIN` in Cloudflare (and update `UPLOAD_URL`).

## WhatsApp (later): one-time setup

1. **Meta app:** on developers.facebook.com, create an app of type *Business* and add the
   *WhatsApp* product. Meta creates a free test number. It can message up to 5 numbers that
   you verify under *API Setup → To*. Add the admin's WhatsApp number there.
   (Later, for more recipients, register a real business number that is not on WhatsApp.)
2. **Permanent token:** in Business Settings → System users, add a system user, assign the
   app with full control, and generate a token with `whatsapp_business_messaging` and
   `whatsapp_business_management`.
3. **Template:** in WhatsApp Manager → Message templates, create:
   - Name: `shringar_reminder`  · Category: *Utility*  · Language: *Hindi* (`hi`)
   - Body:
     ```
     जय माता दी 🙏
     आज {{1}} को {{2}} के श्रृंगार का फ़ोटो अभी वेबसाइट पर नहीं है। कृपया नीचे दिए बटन से आज का फ़ोटो अपलोड करें।
     ```
     Samples: `{{1}}` = `13 दिसंबर`, `{{2}}` = `माँ दुर्गा`
   - Button: *Visit website*, text `फ़ोटो अपलोड करें`, static URL = the admin page link.
   Wait until it shows *Active*.
4. **GitHub settings** (repo → Settings → Secrets and variables → Actions):
   - Secrets: `WA_TOKEN` (step 2), `WA_PHONE_ID` (API Setup → Phone number ID),
     `WA_ADMIN_TO` (admin number with country code, e.g. `91XXXXXXXXXX`; several allowed, comma-separated)
   - Variables (optional): `SHRINGAR_DEITIES` (default `maa-durga`; e.g. `maa-durga,hanuman-ji,shani-dev`),
     `WA_TEMPLATE` (default `shringar_reminder`), `WA_TEMPLATE_LANG` (default `hi`)
5. **Test:** Actions → *Shringar WhatsApp alert* → *Run workflow*, untick *Only check* to send one now.

The admin needs access to the admin page (shared with their Claude account) for the button to work.

## Backup alert on Cloudflare

GitHub sometimes skips or delays scheduled runs (on 15 Dec 2026 it skipped all four morning runs).
So the same check also runs on Cloudflare's scheduler, in the worker **mdm-alert** (`tools/alert-worker`),
at about 10:05 and 12:05 India time. It reads the same files, alerts only between 9 am and 1 pm, and checks
the ntfy topic first, so between the two the admin gets at most one alert a day.

It is deployed by the *Deploy Cloudflare workers* workflow, which also copies the `NTFY_TOPIC` and
`UPLOAD_URL` GitHub secrets into it. After changing either secret, run that workflow again
(Actions → Deploy Cloudflare workers → Run workflow).
