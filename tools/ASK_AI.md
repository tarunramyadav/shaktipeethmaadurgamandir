# मंदिर सहायक: AI answers

The ask box on the website answers common questions by itself, from the site's own data:
aarti times, panchang, festivals, directions, contact, donation, Bhagya Darpan and Ghar ka Vaidya.
Nothing leaves the visitor's phone for those.

Only questions it can't answer are sent to the Cloudflare Worker **mdm-ask**
(`tools/ask-worker/worker.js`, address `https://mdm-ask.tarunramyadav.workers.dev/ask`).

The worker:
- refuses health and emergency questions (it points to Ghar ka Vaidya, a doctor, or 108/112);
- removes phone numbers and email addresses from the question;
- adds the temple's own information from `tools/snapshot.json` (re-read every 30 minutes);
- asks **Google Gemini** (free tier). If Gemini is over its free daily limit or down, it asks a free
  **Cloudflare Workers AI** model instead. Both stop for the day when their free limit is used; there is no bill.
- only answers requests from the GitHub Pages site, at most 10 questions per visitor every 10 minutes.

Each AI answer on the site says it came from AI and can be wrong. The ask box tells visitors not to type
personal details, because on Gemini's free tier Google may use questions to improve its products and
people at Google may read them.

## भाग्य दर्पण messages

The भाग्य दर्पण card works out the day from the panchang on the visitor's phone, using only the rashi
(a name is turned into a rashi on the phone and never sent). It sends those points to the worker's
`/bhagya` address, and the AI rewords them as a short message, adding nothing new. The card says
"पंचांग के आधार पर, AI द्वारा लिखा गया". If the AI is unavailable, the same points show without that label.
The same rashi on the same day gets the same message, so the worker keeps it and asks the AI at most
24 times a day (12 rashis, Hindi and English) per server.

घर का वैद्य never uses AI: it shows the matching remedy from the verified list, with its sources.

## Setup (one time)

The worker is deployed by GitHub (`.github/workflows/ask-worker.yml`) whenever `tools/ask-worker/` changes on main,
or by hand from Actions → "Deploy Cloudflare workers" → Run workflow. It needs two repository secrets
(GitHub → Settings → Secrets and variables → Actions → New repository secret):

1. `CLOUDFLARE_API_TOKEN`: Cloudflare → My Profile → API Tokens → Create Token → template
   **Edit Cloudflare Workers** → account: this account → Continue → Create Token. Copy it once.
2. `GEMINI_API_KEY`: Google AI Studio (aistudio.google.com) → Get API key → Create API key. Copy it.

The workflow copies the Gemini key into the worker as a secret. To change the key later, update the
GitHub secret and run the workflow again.

Optional: a Cloudflare text variable `GEMINI_MODEL` to try a specific Gemini model first.
To see Gemini's free limits, open aistudio.google.com/rate-limit.

## To change the worker

Edit `tools/ask-worker/worker.js` in a pull request. Merging it deploys the new version.
