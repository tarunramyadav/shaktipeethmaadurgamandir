// Backup for the daily shringar alert (tools/shringar_alert.py), run by Cloudflare's scheduler.
//
// GitHub sometimes skips or delays scheduled workflow runs (on 15 Dec 2026 it skipped all
// four morning runs), so this worker does the same check on Cloudflare's dependable
// timers at about 10:05 and 12:05 India time. Both alerts post to the same ntfy topic and
// first check it for today's message, so the admin gets at most one alert a day.
//
// It reads tools/snapshot.json and tools/shringar_uploads.json from the public repo,
// exactly as the GitHub alert does, and alerts only between 9 am and 1 pm India time.
//
// Secrets (set by .github/workflows/ask-worker.yml from the GitHub secrets of the same name):
//   NTFY_TOPIC   private ntfy topic
//   UPLOAD_URL   the upload link the notification opens
// Optional text variables: NTFY_SERVER (default https://ntfy.sh), SHRINGAR_DEITIES (default maa-durga).

const RAW = "https://raw.githubusercontent.com/tarunramyadav/shaktipeethmaadurgamandir/main/tools/";
const TITLE = "आज का श्रृंगार फ़ोटो बाकी है";
const MESSAGE = "यहाँ टैप करके फ़ोटो अपलोड करें।\nजय माता दी 🙏";

export default {
  async scheduled(event, env, ctx) {
    ctx.waitUntil(run(env, Date.now()).then((r) => console.log(r)));
  },
  async fetch() {
    return new Response("Not found", { status: 404 });
  },
};

export async function run(env, nowMs, opts = {}) {
  const ist = new Date(nowMs + 5.5 * 3600e3);
  const today = ist.toISOString().slice(0, 10), hour = ist.getUTCHours();
  if (!opts.now && (hour < 9 || hour >= 13)) return `${today} ${hour}h IST: outside the 9 am to 1 pm window; nothing to do`;
  if (!env.NTFY_TOPIC) return "NTFY_TOPIC is not set; nothing sent";

  const get = async (name) => {
    const r = await fetch(RAW + name + "?t=" + nowMs, { cf: { cacheTtl: 0 } });
    if (r.status === 404) return {};
    if (!r.ok) throw new Error(`${name}: HTTP ${r.status}`);
    return r.json();
  };
  const [snap, uploads] = await Promise.all([get("snapshot.json"), get("shringar_uploads.json")]);
  const settings = (snap.docs && snap.docs["site/settings"]) || {};
  const deities = Object.fromEntries(((snap.cols && snap.cols.deities) || []).map((d) => [d.id, d.data || {}]));
  const wanted = (env.SHRINGAR_DEITIES || "maa-durga").split(",").map((s) => s.trim()).filter(Boolean);
  const missing = [];
  for (const id of wanted) {
    if (!deities[id]) continue;
    let has = !!settings["sh_" + id], date = String(settings["sh_" + id + "_date"] || "").slice(0, 10);
    const u = uploads && typeof uploads[id] === "object" ? uploads[id] : null;
    if (u && u.image && String(u.date || "").slice(0, 10) >= date) { has = true; date = String(u.date).slice(0, 10); }
    if (!(has && date === today)) missing.push(deities[id].nameHi || deities[id].name || id);
  }
  if (!missing.length) return `${today}: today's shringar is up; no alert needed`;

  const server = (env.NTFY_SERVER || "https://ntfy.sh").replace(/\/+$/, "");
  if (await alreadyAlerted(server, env.NTFY_TOPIC, today)) return `${today}: alert already sent today; not sending again`;
  if (opts.dry) return `${today}: would alert for ${missing.join(", ")} (dry run)`;
  const r = await fetch(server, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ topic: env.NTFY_TOPIC, title: TITLE, message: MESSAGE, click: env.UPLOAD_URL || undefined, tags: ["pray", "camera"], priority: 4 }),
  });
  return `${today}: alert for ${missing.join(", ")}: ntfy HTTP ${r.status}`;
}

async function alreadyAlerted(server, topic, today) {
  try {
    const r = await fetch(`${server}/${topic}/json?poll=1&since=24h`);
    for (const line of (await r.text()).split("\n")) {
      let m;
      try { m = JSON.parse(line); } catch { continue; }
      if (m.event === "message" && m.title === TITLE && new Date(m.time * 1000 + 5.5 * 3600e3).toISOString().slice(0, 10) === today) return true;
    }
  } catch (e) {
    console.log("could not check earlier alerts; sending anyway: " + e);
  }
  return false;
}
