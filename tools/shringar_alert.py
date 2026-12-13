"""Send the admin a WhatsApp alert when today's shringar photo is missing.

Run by .github/workflows/shringar-alert.yml every morning. It reads
tools/snapshot.json (kept up to date by the "Mandir website sync"), checks
whether each deity in SHRINGAR_DEITIES has a shringar photo dated today
(India time), and if any is missing sends an approved WhatsApp template
through Meta's WhatsApp Cloud API. The template carries a button that opens
the admin page.

Settings (GitHub repository secrets / variables):
  WA_TOKEN          secret   permanent system-user access token
  WA_PHONE_ID       secret   phone number ID of the sending WhatsApp number
  WA_ADMIN_TO       secret   admin WhatsApp number(s), e.g. 919876543210; comma-separated
  WA_TEMPLATE       variable template name (default: shringar_reminder)
  WA_TEMPLATE_LANG  variable template language code (default: hi)
  SHRINGAR_DEITIES  variable deity ids to check (default: maa-durga)

With any secret missing it prints what it would do and exits without sending.
Pass --dry-run to never send.
"""
import datetime
import json
import os
import sys
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
MONTHS_HI = ["जनवरी", "फ़रवरी", "मार्च", "अप्रैल", "मई", "जून", "जुलाई",
             "अगस्त", "सितंबर", "अक्टूबर", "नवंबर", "दिसंबर"]


def env(name, default=""):
    return (os.environ.get(name) or "").strip() or default


def main():
    dry = "--dry-run" in sys.argv
    today = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=5, minutes=30)).date()
    snap = json.load(open(os.path.join(HERE, "snapshot.json"), encoding="utf-8"))
    settings = snap.get("docs", {}).get("site/settings", {})
    deities = {d["id"]: d.get("data", {}) for d in snap.get("cols", {}).get("deities", [])}

    wanted = [x.strip() for x in env("SHRINGAR_DEITIES", "maa-durga").split(",") if x.strip()]
    missing = []
    for did in wanted:
        if did not in deities:
            print(f"warning: no deity with id {did!r}")
            continue
        has_photo = bool(settings.get("sh_" + did))
        date = str(settings.get("sh_" + did + "_date") or "")[:10]
        if not (has_photo and date == today.isoformat()):
            d = deities[did]
            missing.append(d.get("nameHi") or d.get("name") or did)

    if not missing:
        print(f"{today}: today's shringar is up for {', '.join(wanted)}; no alert needed.")
        return 0

    day_hi = f"{today.day} {MONTHS_HI[today.month - 1]}"
    names_hi = ", ".join(missing)
    print(f"{today}: shringar missing for {names_hi}")

    token, phone_id, to = env("WA_TOKEN"), env("WA_PHONE_ID"), env("WA_ADMIN_TO")
    if dry or not (token and phone_id and to):
        print("not sending (dry run, or WhatsApp secrets not set yet)")
        return 0

    tpl, lang = env("WA_TEMPLATE", "shringar_reminder"), env("WA_TEMPLATE_LANG", "hi")
    failed = 0
    for num in [n.strip().lstrip("+").replace(" ", "") for n in to.split(",") if n.strip()]:
        body = {
            "messaging_product": "whatsapp",
            "to": num,
            "type": "template",
            "template": {
                "name": tpl,
                "language": {"code": lang},
                "components": [{
                    "type": "body",
                    "parameters": [{"type": "text", "text": day_hi},
                                   {"type": "text", "text": names_hi}],
                }],
            },
        }
        req = urllib.request.Request(
            f"https://graph.facebook.com/v23.0/{phone_id}/messages",
            data=json.dumps(body).encode(),
            headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                print(f"sent to ...{num[-4:]}: HTTP {r.status}")
        except urllib.error.HTTPError as e:
            failed += 1
            print(f"failed for ...{num[-4:]}: HTTP {e.code} {e.read().decode(errors='replace')[:400]}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
