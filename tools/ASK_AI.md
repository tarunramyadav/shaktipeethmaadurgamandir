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

## Setup (one time)

1. Cloudflare → Workers & Pages → **mdm-ask** exists, with a **Workers AI** binding named `AI`.
2. Google AI Studio (aistudio.google.com) → **Get API key** → create a key. Copy it.
3. Cloudflare → mdm-ask → Settings → Variables and secrets → Add → type **Secret**,
   name `GEMINI_API_KEY`, paste the key → Deploy.

Optional: a text variable `GEMINI_MODEL` to try a specific Gemini model first.
To see the free limits, open aistudio.google.com/rate-limit.

## To change the worker

Edit `tools/ask-worker/worker.js` and paste it into Cloudflare → mdm-ask → Edit code → Deploy.
