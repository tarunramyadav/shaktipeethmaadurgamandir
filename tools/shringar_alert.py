"""Alert the admin when today's shringar photo is missing.

Run by .github/workflows/shringar-alert.yml every morning. It reads
tools/snapshot.json (kept up to date by the "Mandir website sync"), checks
whether each deity in SHRINGAR_DEITIES has a shringar photo dated today
(India time), and if any is missing alerts the admin through every channel
that is set up:

- ntfy push notification (free, no account): the admin installs the ntfy app
  and subscribes to the private topic in NTFY_TOPIC. Tapping the notification
  opens the admin page (ADMIN_URL).
- WhatsApp: an approved template through Meta's WhatsApp Cloud API, with a
  button that opens the admin page.

Settings (GitHub repository secrets / variables):
  NTFY_TOPIC        secret   private ntfy topic name (long and hard to guess)
  NTFY_SERVER       variable ntfy server (default: https://ntfy.sh)
  ADMIN_URL         variable page the notification opens (default: the admin page)
  WA_TOKEN          secret   permanent system-user access token
  WA_PHONE_ID       secret   phone number ID of the sending WhatsApp number
  WA_ADMIN_TO       secret   admin WhatsApp number(s), e.g. 919876543210; comma-separated
  WA_TEMPLATE       variable template name (default: shringar_reminder)
  WA_TEMPLATE_LANG  variable template language code (default: hi)
  SHRINGAR_DEITIES  variable deity ids to check (default: maa-durga)

A channel whose settings are missing is skipped. Nothing is sent without settings.
Pass --dry-run to never send.
"""
import datetime
import json
import os
import sys
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ADMIN_URL_DEFAULT = "https://claude.ai/artifact/Dsa85oHUcVtCyPSkiWx1xu"
MONTHS_HI = ["जनवरी", "फ़रवरी", "मार्च", "अप्रैल", "मई", "जून", "जुलाई",
             "अगस्त", "सितंबर", "अक्टूबर", "नवंबर", "दिसंबर"]


def env(name, default=""):
    return (os.environ.get(name) or "").strip() or default


ALERT_TITLE = "आज का श्रृंगार फ़ोटो बाकी है"


def already_alerted(server, topic, today):
    """True if the alert was already posted to the ntfy topic today (India time).
    The workflow runs several times each morning; this keeps it to one message a day."""
    try:
        with urllib.request.urlopen(f"{server}/{topic}/json?poll=1&since=24h", timeout=20) as r:
            for line in r.read().decode("utf-8", "replace").splitlines():
                try:
                    m = json.loads(line)
                except ValueError:
                    continue
                if m.get("event") == "message" and m.get("title") == ALERT_TITLE:
                    t = datetime.datetime.fromtimestamp(m.get("time", 0), datetime.timezone.utc) + datetime.timedelta(hours=5, minutes=30)
                    if t.date() == today:
                        return True
    except Exception as e:
        print(f"ntfy: could not check earlier alerts ({e}); sending anyway")
    return False


def main():
    dry = "--dry-run" in sys.argv
    now_ist = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=5, minutes=30)
    today = now_ist.date()
    # GitHub sometimes starts scheduled runs hours late. Only alert in the morning window,
    # so a late run never wakes anyone at night. Manual runs (--now) skip this check.
    if "--now" not in sys.argv and not (9 <= now_ist.hour < 13):
        print(f"{now_ist:%Y-%m-%d %H:%M} IST is outside the 9 am to 1 pm alert window; nothing to do.")
        return 0
    snap = json.load(open(os.path.join(HERE, "snapshot.json"), encoding="utf-8"))
    settings = snap.get("docs", {}).get("site/settings", {})
    up_path = os.path.join(HERE, "shringar_uploads.json")
    uploads = json.load(open(up_path, encoding="utf-8")) if os.path.exists(up_path) else {}
    deities = {d["id"]: d.get("data", {}) for d in snap.get("cols", {}).get("deities", [])}

    wanted = [x.strip() for x in env("SHRINGAR_DEITIES", "maa-durga").split(",") if x.strip()]
    missing = []
    for did in wanted:
        if did not in deities:
            print(f"warning: no deity with id {did!r}")
            continue
        has_photo = bool(settings.get("sh_" + did))
        date = str(settings.get("sh_" + did + "_date") or "")[:10]
        u = uploads.get(did) if isinstance(uploads.get(did), dict) else {}
        if u.get("image") and str(u.get("date", ""))[:10] >= date:
            has_photo, date = True, str(u["date"])[:10]
        if not (has_photo and date == today.isoformat()):
            d = deities[did]
            missing.append(d.get("nameHi") or d.get("name") or did)

    if not missing:
        print(f"{today}: today's shringar is up for {', '.join(wanted)}; no alert needed.")
        return 0

    day_hi = f"{today.day} {MONTHS_HI[today.month - 1]}"
    names_hi = ", ".join(missing)
    print(f"{today}: shringar missing for {names_hi}")

    if dry:
        print("dry run: not sending")
        return 0
    sent_any, failed = False, 0

    topic = env("NTFY_TOPIC")
    server = env("NTFY_SERVER", "https://ntfy.sh").rstrip("/")
    deduped = False
    if topic and already_alerted(server, topic, today):
        print("ntfy: today's alert was already sent; not sending again")
        topic, deduped = "", True
    if topic:
        sent_any = True
        msg = {
            "topic": topic,
            "title": ALERT_TITLE,
            "message": "यहाँ टैप करके फ़ोटो अपलोड करें।\nजय माता दी 🙏",
            "click": env("ADMIN_URL", ADMIN_URL_DEFAULT),
            "tags": ["pray", "camera"],
            "priority": 4,
        }
        req = urllib.request.Request(server,
                                     data=json.dumps(msg, ensure_ascii=False).encode(),
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                print(f"ntfy: sent (HTTP {r.status})")
        except Exception as e:
            failed += 1
            print(f"ntfy: failed: {e}")

    token, phone_id, to = env("WA_TOKEN"), env("WA_PHONE_ID"), env("WA_ADMIN_TO")
    if token and phone_id and to:
        sent_any = True
        tpl, lang = env("WA_TEMPLATE", "shringar_reminder"), env("WA_TEMPLATE_LANG", "hi")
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
    if not sent_any and not deduped:
        print("no alert channel set up yet (NTFY_TOPIC or WA_* secrets); nothing sent")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
