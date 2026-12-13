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

Optional variables: `ADMIN_URL` (page the notification opens; default the admin page),
`NTFY_SERVER` (default `https://ntfy.sh`).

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
