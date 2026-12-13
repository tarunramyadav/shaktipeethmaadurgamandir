// Shringar photo upload for Shaktipeeth Maa Durga Mandir.
//
// A Cloudflare Worker. GET /?k=<UPLOAD_KEY> shows a small Hindi upload page.
// The page shrinks the photo on the phone (max 1600 px JPEG, which also drops
// location data) and posts it with the PIN. The worker checks the key and PIN,
// then commits the photo to tools/uploads/<id>.jpg and records it as today's
// shringar in tools/shringar_uploads.json in the GitHub repo. A GitHub Action
// then rebuilds the website.
//
// Settings (Cloudflare → Worker → Settings → Variables and secrets):
//   GITHUB_TOKEN  secret  fine-grained token: this repo only, Contents read and write
//   UPLOAD_KEY    secret  long random key that is part of the upload link
//   UPLOAD_PIN    secret  short PIN the admin types
//   REPO          text    optional, default tarunramyadav/shaktipeethmaadurgamandir
//   BRANCH        text    optional, default main

const DEITIES = [
  ["maa-durga", "माँ दुर्गा"],
  ["hanuman-ji", "हनुमान जी"],
  ["shani-dev", "शनि देव"],
];
const MAX_BYTES = 4 * 1024 * 1024;

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.pathname === "/favicon.ico") return new Response(null, { status: 204 });
    if (!env.UPLOAD_KEY || !env.UPLOAD_PIN || !env.GITHUB_TOKEN) {
      return text("Upload is not set up yet.", 503);
    }
    if (request.method === "GET" && url.pathname === "/") {
      if (!same(url.searchParams.get("k") || "", env.UPLOAD_KEY)) return text("यह लिंक सही नहीं है।", 404);
      return new Response(PAGE, { headers: { "content-type": "text/html; charset=utf-8", "cache-control": "no-store", "referrer-policy": "no-referrer", "x-robots-tag": "noindex" } });
    }
    if (request.method === "POST" && url.pathname === "/upload") {
      try {
        return await upload(request, env);
      } catch (e) {
        return json({ ok: false, msg: "कुछ गड़बड़ हुई। थोड़ी देर बाद फिर कोशिश करें।" }, 500);
      }
    }
    return text("Not found", 404);
  },
};

async function upload(request, env) {
  const form = await request.formData();
  if (!same(String(form.get("k") || ""), env.UPLOAD_KEY)) return json({ ok: false, msg: "यह लिंक सही नहीं है।" }, 403);
  if (!same(String(form.get("pin") || "").trim(), String(env.UPLOAD_PIN))) return json({ ok: false, msg: "PIN सही नहीं है।" }, 403);
  const deity = String(form.get("deity") || "");
  if (!DEITIES.some(([id]) => id === deity)) return json({ ok: false, msg: "देवता चुनें।" }, 400);
  const file = form.get("photo");
  if (!file || typeof file === "string") return json({ ok: false, msg: "फ़ोटो चुनें।" }, 400);
  const bytes = new Uint8Array(await file.arrayBuffer());
  if (bytes.length < 1000 || bytes.length > MAX_BYTES) return json({ ok: false, msg: "फ़ोटो बहुत बड़ी या खाली है।" }, 400);
  if (!(bytes[0] === 0xff && bytes[1] === 0xd8 && bytes[2] === 0xff)) return json({ ok: false, msg: "केवल फ़ोटो (JPEG) भेजें।" }, 400);

  const hash = [...new Uint8Array(await crypto.subtle.digest("SHA-256", bytes))].map(b => b.toString(16).padStart(2, "0")).join("");
  const id = hash.slice(0, 32);
  const now = new Date();
  const ist = new Date(now.getTime() + 330 * 60000);
  const date = ist.toISOString().slice(0, 10);
  const gh = github(env);

  await gh.put(`tools/uploads/${id}.jpg`, b64(bytes), `Shringar photo for ${deity}, ${date}`);
  for (let attempt = 0; attempt < 3; attempt++) {
    const cur = await gh.get("tools/shringar_uploads.json");
    let data = {};
    if (cur) {
      try { data = JSON.parse(new TextDecoder().decode(unb64(cur.content))); } catch (e) { data = {}; }
    }
    data[deity] = { image: id, date, at: now.toISOString() };
    const body = b64(new TextEncoder().encode(JSON.stringify(data, null, 2) + "\n"));
    const ok = await gh.put("tools/shringar_uploads.json", body, `Today's shringar for ${deity} (${date}) via upload link`, cur && cur.sha);
    if (ok) return json({ ok: true, msg: "फ़ोटो मिल गया 🙏 कुछ मिनट में वेबसाइट पर दिखेगा।", date });
  }
  return json({ ok: false, msg: "कुछ गड़बड़ हुई। थोड़ी देर बाद फिर कोशिश करें।" }, 500);
}

function github(env) {
  const repo = env.REPO || "tarunramyadav/shaktipeethmaadurgamandir";
  const branch = env.BRANCH || "main";
  const base = `https://api.github.com/repos/${repo}/contents/`;
  const headers = {
    authorization: `Bearer ${env.GITHUB_TOKEN}`,
    accept: "application/vnd.github+json",
    "user-agent": "mdm-upload-worker",
    "x-github-api-version": "2022-11-28",
  };
  return {
    async get(path) {
      const r = await fetch(base + path + "?ref=" + encodeURIComponent(branch), { headers });
      if (r.status === 404) return null;
      if (!r.ok) throw new Error("GitHub read failed " + r.status);
      return r.json();
    },
    async put(path, content, message, sha) {
      const body = { message, content, branch, committer: { name: "Mandir upload link", email: "tarunramyadav@users.noreply.github.com" } };
      if (sha) body.sha = sha;
      const r = await fetch(base + path, { method: "PUT", headers: { ...headers, "content-type": "application/json" }, body: JSON.stringify(body) });
      if (r.status === 409 || r.status === 422 && sha) return false;
      if (r.status === 422 && !sha) return true; // same photo already uploaded
      if (!r.ok) throw new Error("GitHub write failed " + r.status);
      return true;
    },
  };
}

function same(a, b) {
  a = String(a); b = String(b);
  let d = a.length ^ b.length;
  for (let i = 0; i < Math.max(a.length, b.length); i++) d |= (a.charCodeAt(i) || 0) ^ (b.charCodeAt(i) || 0);
  return d === 0;
}
function b64(bytes) {
  let s = "";
  for (let i = 0; i < bytes.length; i += 0x8000) s += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
  return btoa(s);
}
function unb64(s) {
  const bin = atob(String(s).replace(/\s/g, ""));
  return Uint8Array.from(bin, c => c.charCodeAt(0));
}
function text(s, status) {
  return new Response(s, { status, headers: { "content-type": "text/plain; charset=utf-8" } });
}
function json(o, status = 200) {
  return new Response(JSON.stringify(o), { status, headers: { "content-type": "application/json; charset=utf-8" } });
}

const PAGE = `<!doctype html>
<html lang="hi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex">
<title>आज का श्रृंगार फ़ोटो</title>
<style>
*{box-sizing:border-box}body{margin:0;font-family:system-ui,"Noto Sans Devanagari",sans-serif;background:#fbf4e6;color:#3a0d0d}
header{background:#8a1010;color:#fff;padding:18px 20px}header h1{margin:0;font-size:22px}header p{margin:4px 0 0;opacity:.85;font-size:14px}
main{max-width:480px;margin:0 auto;padding:18px}
label{display:block;font-weight:700;margin:16px 0 8px}
.dei{display:flex;gap:8px;flex-wrap:wrap}.dei label{margin:0;font-weight:600;border:2px solid #e3c79a;border-radius:999px;padding:8px 14px;background:#fff}
.dei input{margin-right:6px}.dei label:has(input:checked){border-color:#8a1010;background:#fde9c6}
.pick{display:flex;align-items:center;justify-content:center;flex-direction:column;gap:6px;border:2px dashed #c9a56a;border-radius:16px;background:#fff;min-height:180px;cursor:pointer;text-align:center;padding:12px;font-weight:600}
.pick img{max-width:100%;max-height:320px;border-radius:10px}
input[type=file]{display:none}
input[type=password],input[inputmode=numeric]{width:100%;font-size:20px;padding:12px;border:2px solid #e3c79a;border-radius:12px;letter-spacing:4px}
button{width:100%;margin-top:20px;font-size:20px;font-weight:700;padding:14px;border:0;border-radius:14px;background:#f2a516;color:#3a0d0d}
button:disabled{opacity:.6}
.note{margin:-4px 0 10px;font-size:14px;color:#7a4a12;background:#fff3dc;border-radius:10px;padding:8px 10px}
.msg{margin-top:16px;padding:12px 14px;border-radius:12px;font-weight:600;display:none}
.msg.ok{display:block;background:#e3f4dc;color:#1f4d0f}.msg.err{display:block;background:#fde2e2;color:#7a1414}
</style></head><body>
<header><h1>आज का श्रृंगार फ़ोटो</h1><p>शक्तिपीठ माँ दुर्गा मंदिर</p></header>
<main>
<form id="f">
<label>देवता</label>
<div class="dei">${DEITIES.map(([id, n], i) => `<label><input type="radio" name="deity" value="${id}"${i ? "" : " checked"}>${n}</label>`).join("")}</div>
<label for="ph">फ़ोटो</label>
<p class="note">केवल देवता के श्रृंगार की फ़ोटो भेजें। लोगों या बच्चों के चेहरे वाली फ़ोटो न भेजें, यह तुरंत वेबसाइट पर दिखती है।</p>
<label class="pick" for="ph" id="pk"><span>📷 यहाँ टैप करके फ़ोटो चुनें</span></label>
<input type="file" id="ph" accept="image/*">
<label for="pin">PIN</label>
<input id="pin" type="password" inputmode="numeric" autocomplete="off" maxlength="12">
<button id="go" type="submit">भेजें</button>
<div class="msg" id="m"></div>
</form>
</main>
<script>
const k=new URLSearchParams(location.search).get('k')||'';let blob=null;
const $=id=>document.getElementById(id),show=(t,ok)=>{const m=$('m');m.textContent=t;m.className='msg '+(ok?'ok':'err')};
async function shrink(file){
  let src;try{src=await createImageBitmap(file,{imageOrientation:'from-image'})}catch(e){src=await new Promise((res,rej)=>{const i=new Image();i.onload=()=>res(i);i.onerror=rej;i.src=URL.createObjectURL(file)})}
  const w=src.width,h=src.height,s=Math.min(1,1600/Math.max(w,h));const c=document.createElement('canvas');c.width=Math.round(w*s);c.height=Math.round(h*s);
  c.getContext('2d').drawImage(src,0,0,c.width,c.height);return await new Promise(r=>c.toBlob(r,'image/jpeg',0.85));
}
$('ph').onchange=async e=>{const f=e.target.files[0];if(!f)return;show('',true);$('m').className='msg';
  try{blob=await shrink(f);$('pk').innerHTML='';const im=document.createElement('img');im.src=URL.createObjectURL(blob);im.alt='';$('pk').append(im)}catch(err){blob=null;show('यह फ़ोटो खुल नहीं पाई। दूसरी फ़ोटो चुनें।')}};
$('f').onsubmit=async e=>{e.preventDefault();
  if(!blob)return show('पहले फ़ोटो चुनें।');if(!$('pin').value.trim())return show('PIN लिखें।');
  const fd=new FormData();fd.append('k',k);fd.append('pin',$('pin').value);fd.append('deity',document.querySelector('input[name=deity]:checked').value);fd.append('photo',blob,'shringar.jpg');
  $('go').disabled=true;$('go').textContent='भेज रहे हैं…';
  try{const r=await fetch('/upload',{method:'POST',body:fd});const j=await r.json();show(j.msg,j.ok);if(j.ok){$('pin').value=''}}catch(err){show('नेटवर्क की समस्या। फिर कोशिश करें।')}
  $('go').disabled=false;$('go').textContent='भेजें'};
</script>
</body></html>`;
