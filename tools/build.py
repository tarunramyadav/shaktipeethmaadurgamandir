"""Build the public visitor version of the mandir website.

Takes the admin page (index.html), a snapshot of its database content
(snapshot.json) and the local photo files, and writes a self-contained
site to ../visitor/ (index.html + img/<asset id>.jpg) that needs no
database or sign-in.
"""
import hashlib, io, json, os, shutil, sys
from PIL import Image, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
def _arg(name, default):
    if name in sys.argv:
        return os.path.abspath(sys.argv[sys.argv.index(name) + 1])
    return default

OUT = _arg("--visitor-out", os.path.join(os.path.dirname(HERE), "visitor"))
M = "/home/claude/media"
SITE_IMG = _arg("--site", None)        # an existing built site whose img/ folder can supply photos
INCOMING = _arg("--incoming", os.path.join(HERE, "incoming"))  # new uploads fetched from the admin page
UPLOADS = os.path.join(HERE, "uploads")                         # shringar photos sent through the upload link


def load_snapshot():
    """snapshot.json with shringar photos from the upload link (tools/shringar_uploads.json) applied on top.

    An upload wins over the admin page's photo for the same deity when its date is the same or newer."""
    snap = json.load(open(os.path.join(HERE, "snapshot.json")))
    p = os.path.join(HERE, "shringar_uploads.json")
    if os.path.exists(p):
        st = snap.setdefault("docs", {}).setdefault("site/settings", {})
        for did, u in json.load(open(p)).items():
            if not isinstance(u, dict) or not u.get("image") or not u.get("date"):
                continue
            if not os.path.exists(os.path.join(UPLOADS, u["image"] + ".jpg")):
                continue
            if str(u["date"]) >= str(st.get("sh_" + did + "_date") or ""):
                st["sh_" + did], st["sh_" + did + "_date"] = u["image"], str(u["date"])
    return snap

# asset id -> (local file, sha256 the upload reported)
IMAGES = {
    "da27cfef6f1292f08461b16381cdd4bd": (f"{M}/web/DSC_8442.jpg", "182274c95884f4486260dfd47241abb33a0edbc2f58eae52927de970b6fa9bf1"),
    "95b784a1ac44e4e0c5a64f3e6a3ede9c": (f"{M}/web/IMG_20220219_195233.jpg", "693f0aa0e83cec084f03278127c572fa3528ba6c189fa16ccba03d467bdae9ae"),
    "d8d6dc85b857f72e2fdeeb90d2a1803d": (f"{M}/web/IMG20201114210817.jpg", "f4f86ff43964bb7f27ce0fc617f621b1ad56dc93a8efeb380b8ad86f0b9565c7"),
    "fa1c07547677d980ec5f8634153c8277": (f"{M}/web/IMG_20220219_122053.jpg", "089d88a89c4e3db660d1c121edd6fd089bbed5291df51220b2c3be7c90dd780c"),
    "1c1132ce9e039fb838fee7d22e7b8164": (f"{M}/web/IMG_20220410_065204.jpg", "979d0622d1befdb5645180de9a0a592cbe3a5d6f032d39ff433d8c4986157634"),
    "37e2234565d996c1fc391c8fd18a79c3": (f"{M}/web/IMG_20220410_091052.jpg", "10691da20a9fd947bc64bc9f25fd45a8f47f6deab36a11e520e73f5c2a86d58d"),
    "5696daa7af0fed35a778839b89fd241c": (f"{M}/web/IMG-20220315-WA0027.jpg", "6e791ac8bc5d11d2ea370489e51ecc5d3d42f5d290a221ccf0e282a7807d8934"),
    "da8efe4caf1004c6686abfbb966a0c05": (f"{M}/web/IMG-20220305-WA0024.jpg", "d1b789c84060c2a604aa0e3783ff4f77037bda854925a15e3b71b4ba209f85f7"),
    "c5a10bbe5d968ead66dfbd683f9ba40e": (f"{M}/web/hanuman-ji-crop.jpg", "36de44626922786e9be934b5f8766f4b7fc5ad7f7bfe810ee71c9cd0d1deb0aa"),
    "116762b76ba5a40ec864547b1dc2d549": (f"{M}/a3w/IMG_20220219_110203.jpg", "0992efcfa32b59d333cb7fdffe9911835c2f0644affb408b6d5d77d1fe510c41"),
    "f530c465c4897f989f498c3a03e03ab3": ("/home/claude/media/temple-upi-qr-web.jpg", "8ec1e4f862cbf5ad8b705cb0bff0f74f0fbf186b625ee85a9d1c82c4bfb8c8f4"),
    "f85ce312c03a2fe79bdbffa88cb0847b": ("/home/claude/media/g/darshan-maa-bhog.jpg", "d10b3f8fc91e5f795d18ae2bc05d81b56efec08b26e9799fee4c73e35ce058b8"),
    "6d9d5ee2c8f468f57a6ade2292befc5a": ("/home/claude/media/g/navratri-lane.jpg", "b8b94326b8f059c22f36f4b30e1b6841425d9714aa809ebb9b5e09651f7185a3"),
    "a36e2f5256ab8daace28b000a7ff2409": ("/home/claude/media/g/navratri-lane-lights.jpg", "fd1c10e943505e82b767ea76a23959125bba0aa1f3f68a872cd1622385a6877a"),
    "5660ea29817f79e580edf0e5aff10fbd": ("/home/claude/media/g/navratri-pandal.jpg", "ba94b794694d693f143f0c170fd663661454e91c58a0726eb944ba34acceb491"),
    "7f1de676111b5daa4b44178afd2930eb": ("/home/claude/media/g/navratri-temple-lights.jpg", "c6cbf35262c60f459dc2d7afa8b8fadc9a4f81448f894af1725109435145eedf"),
    "157f9f6534a531e8b0c0210b1d57e8f3": ("/home/claude/media/g/holika-dahan-fire.jpg", "cc8066d0fb7f44c7d6a2308f23d84fb93635e74d7753d655daf4eeb6629842e4"),
    "880d285152944b32e0753cdeecb38315": ("/home/claude/media/g/holika-puja.jpg", "f82180bfb54e56d57f77b1a9c71f13b399c907bee47a7f522a8ef2a4e6349c69"),
    "e0bd93a5ed3fc19627dd1c15cf581021": ("/home/claude/media/g/prasad-plates.jpg", "25ceb39a91c18fe3c6b0f1ff9e03d1ff500351fcf7117afde380828ca922cdad"),
    "3198dfbdef1c81992e0d5a7748b2e3fd": ("/home/claude/media/g/satsang-kirtan.jpg", "dd8499e1c6582055024a7a3512d2b1c71931c14643a04953ad51ea978644d5ae"),
    "a35b5c8e5258f5c72b4a2335aee419de": ("/home/claude/media/g/samaj-courtyard.jpg", "03b1ed5aac1c941389b36d4a06e3bb42674ccfc69fb2439595a871c34354e593"),
    "9e71d463782f29fbd2e9bd7a8da21fb8": ("/home/claude/media/g/samaj-prasad.jpg", "f803a53bbd9fec405cbf09fe6043dd7e924eb34b9304eed42d0c9c5b992f29c7"),
    "d76e12965cc0c5c28a8dd48a5061eb9a": ("/home/claude/media/loops/navratri-lane-loop-poster.jpg", "9975e622d70701584f649058b29472f66b47ef11781f8cbef454ed05bec7d34e"),
    "5fad5fdfb227890a42ac387461c5cdfb": ("/home/claude/media/loops/holika-loop-poster.jpg", "ff30eda550468a84fa6c86a63f4cebabfdb2035ed22cc0352da74753be775f45"),
    "d2f6630696e0d8cf9820337dff4c3326": ("/home/claude/media/loops/jagran-night-loop-poster.jpg", "8d987178350a4ff2b3075ed16640a4d37821b20ce7c0284707277e23ed534791"),
    "74323a50b9b243faf27367c3ffe18eee": ("/home/claude/media/loops/navratri-lane-loop.mp4", "4fd7266743454627133ce826938d6f33de63b57ce61c0582011c2cd1693f91b1"),
    "6d352f3dcfe2d571a1e7a16542bdaa63": ("/home/claude/media/loops/holika-loop.mp4", "b1e788d7149cbf57b58646ca567574d44a085c817828881afe2310b4c330894f"),
    "ba0000cf70c4374ebf1b65c45500ff24": ("/home/claude/media/loops/jagran-night-loop.mp4", "9852e61da72dc7f2fb3e82d2150a5eae78098ab61f142bf40493ad0a9cd20fd2"),
    "d2e1d990bd605b7649495b12675b6d18": ("/home/claude/media/temple-upi-qr-tight.jpg", "e3a5e54ec11bc011183cd54a6454631fba03dd138950ce595d0cbd515c1dc5ea"),
    "9fc2aa53d0d040d80d858008cd1a8f32": ("/home/claude/media/temple-upi-qr-clean.jpg", "2888b03d326b725261ffbdfa016503c4579bf1c03735e1fca444298589ef4e38"),
    "d0326d619579621430bea8096c589f82": ("/home/claude/media/g/ganesh-utsav.jpg", "12a03b5b2e41533fef5d014dd4d596104ef420f990892ef1ebf1ab189dedc504"),
    "7446c58e16ee5351a063d7241e2b610d": ("/home/claude/media/g/navratri-jhanki-2025.jpg", "95efac2a23df69de8004a668f7b2563454f56eeb5c3927f6d36741a58fd3397b"),
    "31ad1d045188ddd2974697d7b77b97c6": ("/home/claude/media/g/satsang-courtyard-2022.jpg", "a60ca700c4ef84ab6c2e80e6407c24d1fafe8878a9b330ee85fc6779755c3bd9"),
    "88b3d8ece15639499944567f7ca0e709": (f"{M}/a3w/IMG_20220219_110425.jpg", "3194b89fc88105ac1ce2e32c86fbd16fca2d914bbb32d8ce013f01746a5f9226"),
}

SNAP_DB = r"""
const SDB={doc:p=>({onSnapshot(f){setTimeout(()=>{const d=SNAP.docs[p];f({exists:!!d,data:()=>d,metadata:{fromCache:false}})});return()=>{}}}),
collection:c=>{const mk=(o,dir)=>({orderBy:(k,d)=>mk(k,d||'asc'),onSnapshot(f){setTimeout(()=>{let a=(SNAP.cols[c]||[]).slice();if(o)a.sort((x,y)=>{const A=x.data[o],B=y.data[o];return (A>B?1:A<B?-1:0)*(dir==='desc'?-1:1)});f({empty:!a.length,metadata:{fromCache:false},docs:a.map(d=>({id:d.id,data:()=>d.data}))})});return()=>{}}});return mk(null,'asc')}};
"""


def sub(h, old, new):
    if h.count(old) != 1:
        sys.exit(f"build_visitor: expected one match for: {old[:70]}")
    return h.replace(old, new)


def find_source(i):
    if i in IMAGES and os.path.exists(IMAGES[i][0]):
        return IMAGES[i][0]
    if os.path.exists(os.path.join(UPLOADS, i + ".jpg")):
        return os.path.join(UPLOADS, i + ".jpg")
    if os.path.isdir(INCOMING):
        for f in sorted(os.listdir(INCOMING)):
            if f.split(".")[0] == i:
                return os.path.join(INCOMING, f)
    if SITE_IMG:
        for ext in (".jpg", ".mp4"):
            p = os.path.join(SITE_IMG, "img", i + ext)
            if os.path.exists(p):
                return p
    return None


def load_source(i):
    """Bytes for asset i: a known original (checked against its upload hash), a new upload, or the live site's copy."""
    path = find_source(i)
    data = open(path, "rb").read()
    if i in IMAGES and path == IMAGES[i][0] and hashlib.sha256(data).hexdigest() != IMAGES[i][1]:
        sys.exit(f"build_visitor: {path} does not match the uploaded photo {i}")
    if path.startswith(INCOMING + os.sep) or path.startswith(UPLOADS + os.sep):
        if path.lower().endswith(".mp4"):
            return path, data
        im = Image.open(io.BytesIO(data))
        im = ImageOps.exif_transpose(im).convert("RGB")
        im.thumbnail((1600, 1600), Image.LANCZOS)
        buf = io.BytesIO(); im.save(buf, "JPEG", quality=84, optimize=True, progressive=True)
        return i + ".jpg", buf.getvalue()
    return path, data


def key_images(snap):
    """Photos outside the gallery (banner, deities, QR) plus pinned gallery photos: saved for offline use."""
    ids = set()
    for d in snap["docs"].values():
        ids |= {d.get(k) for k in ("deityImage", "heroImage", "heroImage2", "qrImage", "shringarImage")}
        ids |= {v for k, v in d.items() if k.startswith("sh_") and not k.endswith("_date") and isinstance(v, str)}
    for r in snap["cols"].get("deities", []):
        ids.add(r["data"].get("image"))
    for r in snap["cols"].get("gallery", []):
        if r["data"].get("featured"):
            ids.add(r["data"].get("image"))
    ids.discard(None); ids.discard("")
    return ids


def main():
    snap = load_snapshot()
    used = set()
    for d in snap["docs"].values():
        used |= {d.get(k) for k in ("deityImage", "heroImage", "heroImage2", "qrImage", "shringarImage")}
        used |= {v for k, v in d.items() if k.startswith("sh_") and not k.endswith("_date") and isinstance(v, str)}
    for rows in snap["cols"].values():
        used |= {r["data"].get(k) for r in rows for k in ("image", "video")}
    used.discard(None); used.discard("")
    used.discard(None); used.discard("")
    missing = sorted(i for i in used if not find_source(i))
    if "--check-missing" in sys.argv:
        print("\n".join(missing) if missing else "none")
        return
    if missing:
        sys.exit(f"build_visitor: no file for {missing}. Fetch them into {INCOMING}/<id>.<ext> first.")

    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(os.path.join(OUT, "img"))
    for i in sorted(used):
        path, data = load_source(i)
        ext = os.path.splitext(path)[1].lower()
        if ext == ".mp4":
            open(os.path.join(OUT, "img", i + ".mp4"), "wb").write(data)
            continue
        open(os.path.join(OUT, "img", i + ".jpg"), "wb").write(data)
        im = Image.open(io.BytesIO(data)).convert("RGB")
        md = im.copy(); md.thumbnail((960, 960), Image.LANCZOS)
        os.makedirs(os.path.join(OUT, "img", "m"), exist_ok=True)
        md.save(os.path.join(OUT, "img", "m", i + ".jpg"), quality=78, optimize=True, progressive=True)
        im.thumbnail((480, 480), Image.LANCZOS)
        os.makedirs(os.path.join(OUT, "img", "t"), exist_ok=True)
        im.save(os.path.join(OUT, "img", "t", i + ".jpg"), quality=74, optimize=True, progressive=True)

    h = open(os.path.join(HERE, "index.html")).read()
    h = sub(h, "const img=id=>id?'/_blob/'+encodeURIComponent(id):'';",
            "const img=id=>id?'img/'+encodeURIComponent(id)+'.jpg':'';")
    h = sub(h, "const thumb=id=>img(id),mid=id=>img(id),vsrc=id=>img(id);",
            "const thumb=id=>id?'img/t/'+encodeURIComponent(id)+'.jpg':'',mid=id=>id?'img/m/'+encodeURIComponent(id)+'.jpg':'',vsrc=id=>id?'img/'+encodeURIComponent(id)+'.mp4':'';")
    h = sub(h, "let db=null;try{db=await claude.use('db')}catch(e){}", "let db=SDB;")
    h = sub(h, "try{const u=await claude.use('user');S.canEdit=!!(u&&await u.canEdit())}catch(e){}", "")
    blob = json.dumps(snap, ensure_ascii=False).replace("<", "\\u003c")
    h = sub(h, "<script>\n{\nconst $=", "<script>\nconst SNAP=" + blob + ";" + SNAP_DB + "\n</script>\n<script>\n{\nconst $=")
    open(os.path.join(OUT, "index.html"), "w").write(h)
    print(f"visitor site: {OUT} ({len(used)} photos)")
    if "--netlify" in sys.argv:
        netlify(h)


SITE = "https://tarunramyadav.github.io/shaktipeethmaadurgamandir"
NET_OUT = _arg("--out", "/mnt/user-data/outputs/shaktipeethmaadurga-site")
FAVICON = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 40 40'%3E%3Ccircle cx='20' cy='20' r='19' fill='%23f2a516'/%3E"
           "%3Cpath d='M20 6v28M12 12c0 7 4 9 8 9s8-2 8-9M12 12l-2-3M28 12l2-3M20 6l-2 3h4zM15 34h10' stroke='%2386090f' stroke-width='2.6' fill='none' stroke-linecap='round'/%3E%3C/svg%3E")


def netlify(h):
    h = sub(h, "const CAN_DL=false;", "const CAN_DL=true;")
    ver = "v" + datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30))).strftime("%Y.%m.%d.%H%M")
    h = sub(h, "const APP_VER='dev';", f"const APP_VER='{ver}';")
    """Standalone copy for Netlify: social preview tags, favicon, no Claude runtime calls."""
    h = sub(h, "try{ASSETS=await claude.use('assets')}catch(e){}", "")
    desc = "दर्शन व आरती समय, आज का पंचांग, पर्व-उत्सव, सेवा व दान और मंदिर का पता। राठी नगर, डोरी नगर, अलीगढ़। Darshan and aarti timings, festivals, seva and location."
    head = (f'<meta name="description" content="{desc}">\n'
            f'<meta property="og:type" content="website">\n'
            f'<meta property="og:title" content="शक्तिपीठ माँ दुर्गा मंदिर, अलीगढ़ | Shaktipeeth Maa Durga Mandir">\n'
            f'<meta property="og:site_name" content="शक्तिपीठ माँ दुर्गा मंदिर">\n'
            f'<meta property="og:locale" content="hi_IN"><meta property="og:locale:alternate" content="en_IN">\n'
            f'<meta property="og:description" content="{desc}">\n'
            f'<meta property="og:url" content="{SITE}/">\n'
            f'<meta property="og:image" content="{SITE}/og.jpg">\n'
            f'<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">\n'
            f'<meta property="og:image:type" content="image/jpeg"><meta property="og:image:alt" content="माँ दुर्गा की प्रतिमा, शक्तिपीठ माँ दुर्गा मंदिर">\n'
            f'<meta name="twitter:card" content="summary_large_image">\n'
            f'<link rel="icon" href="{FAVICON}">\n'
            '<meta name="theme-color" content="#86090f">\n')
    h = sub(h, '<link rel="preconnect" href="https://fonts.googleapis.com">', head + '<link rel="preconnect" href="https://fonts.googleapis.com">')
    if os.path.isdir(NET_OUT):
        shutil.rmtree(NET_OUT)
    shutil.copytree(OUT, NET_OUT)
    open(os.path.join(NET_OUT, "index.html"), "w").write(h)
    shutil.copy(os.path.join(HERE, "og.jpg"), os.path.join(NET_OUT, "og.jpg"))
    pwa(NET_OUT)
    print(f"netlify site: {NET_OUT}")




# ---------------- installable app (PWA) + festival calendar ----------------
import re, datetime, uuid as _uuid
PWA = os.path.join(HERE, "pwa")

APP_SNIPPET = r"""
<style>
.appbar{display:none;position:fixed;left:0;right:0;bottom:0;z-index:40;grid-template-columns:repeat(5,minmax(0,1fr));background:#86090f;padding-bottom:env(safe-area-inset-bottom);box-shadow:0 -3px 0 #f2a516}
.appbar a{display:flex;flex-direction:column;align-items:center;gap:2px;padding:8px 0 6px;min-height:58px;color:#ffe2cf;text-decoration:none;font:600 12px "Mukta",sans-serif}
.appbar a.on{color:#f6c453}
.appbar svg{width:24px;height:24px}
@media (display-mode: standalone){body{padding-bottom:calc(66px + env(safe-area-inset-bottom))}.appbar{display:grid}.nav{display:none!important}.top{padding-top:max(8px,env(safe-area-inset-top))}}
.iosnote{position:fixed;left:12px;right:12px;bottom:12px;z-index:45;background:#2a0709;color:#fff;border-radius:16px;padding:14px 48px 14px 16px;box-shadow:0 10px 30px rgba(0,0,0,.45);font-size:15px;line-height:1.45}
.iosnote b{color:#f6c453}
.iosnote button{position:absolute;top:4px;right:4px;width:44px;height:44px;border:0;background:none;color:#fff;font-size:24px;cursor:pointer}
</style>
<nav class="appbar" id="appbar" aria-label="App">
<a href="#top" data-k="home"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M3 11l9-7 9 7v9a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z"/></svg><span>Home</span></a>
<a href="#panchang" data-k="panchang"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5z"/></svg><span>Panchang</span></a>
<a href="#darshan" data-k="darshan"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg><span>Darshan</span></a>
<a href="#gallery" data-k="gallery"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="5" width="18" height="14" rx="2"/><circle cx="9" cy="10" r="2"/><path d="M21 16l-5-5-9 8"/></svg><span>Gallery</span></a>
<a href="#seva" data-k="daan"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="9" width="16" height="11" rx="2"/><path d="M9 9V6h6v3"/><path d="M12 17c-2-1.5-3-2.5-3-4a1.5 1.5 0 0 1 3-.5 1.5 1.5 0 0 1 3 .5c0 1.5-1 2.5-3 4z"/></svg><span>Daan</span></a>
</nav>
<script>
{
const L={en:{home:'Home',panchang:'Panchang',darshan:'Darshan',gallery:'Gallery',daan:'Daan',install:'Install app',ios:'<b>Install this app:</b> tap the Share button, then <b>Add to Home Screen</b>.'},
hi:{home:'होम',panchang:'पंचांग',darshan:'दर्शन',gallery:'झलकियाँ',daan:'दान',install:'ऐप इंस्टॉल करें',ios:'<b>ऐप इंस्टॉल करें:</b> शेयर बटन दबाएँ, फिर <b>Add to Home Screen</b> चुनें।'}};
const lg=()=>document.documentElement.lang==='hi'?'hi':'en';
let deferred=null;const lang0=document.getElementById('langBtn');
const ib=document.createElement('button');ib.className='tog';ib.type='button';ib.id='instBtn';ib.hidden=true;lang0&&lang0.parentNode.insertBefore(ib,lang0);
function label(){const l=L[lg()];ib.textContent=l.install;document.querySelectorAll('#appbar a').forEach(a=>a.querySelector('span').textContent=l[a.dataset.k]);const n=document.getElementById('iosnote');if(n)n.querySelector('p').innerHTML=l.ios}
new MutationObserver(label).observe(document.documentElement,{attributes:true,attributeFilter:['lang']});label();
addEventListener('beforeinstallprompt',e=>{e.preventDefault();deferred=e;ib.hidden=false});
ib.onclick=async()=>{if(!deferred)return;deferred.prompt();try{await deferred.userChoice}catch(e){}deferred=null;ib.hidden=true};
addEventListener('appinstalled',()=>{ib.hidden=true});
const standalone=matchMedia('(display-mode: standalone)').matches||navigator.standalone;
let dismissed=false;try{dismissed=localStorage.getItem('mdm-ios')==='1'}catch(e){}
if(/iphone|ipad|ipod/i.test(navigator.userAgent)&&!standalone&&!dismissed){const n=document.createElement('div');n.className='iosnote';n.id='iosnote';n.setAttribute('role','note');n.innerHTML='<p style="margin:0"></p><button type="button" aria-label="Close">×</button>';document.body.appendChild(n);n.querySelector('button').onclick=()=>{n.remove();try{localStorage.setItem('mdm-ios','1')}catch(e){}};label()}
if(standalone){const secs=['top','panchang','darshan','gallery','seva'].map(id=>document.getElementById(id)).filter(Boolean),links=[...document.querySelectorAll('#appbar a')];
 const io=new IntersectionObserver(es=>{es.forEach(en=>{if(en.isIntersecting){const id=en.target.id;links.forEach(a=>a.classList.toggle('on',a.getAttribute('href')==='#'+id))}})},{rootMargin:'-45% 0px -50% 0px'});secs.forEach(s=>io.observe(s))}
if('serviceWorker' in navigator)addEventListener('load',()=>navigator.serviceWorker.register('./sw.js').catch(()=>{}));
}
</script>
"""

def _ics_text(v):
    return v.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")

def _fold(line):
    out, cur = [], b""
    for ch in line:
        b = ch.encode("utf-8")
        if len(cur) + len(b) > 74:
            out.append(cur.decode("utf-8")); cur = b" " + b
        else:
            cur += b
    out.append(cur.decode("utf-8"))
    return "\r\n".join(out)

def build_ics(index_html, snap):
    fest = json.loads(re.search(r"const FEST=(\{.*?\});", index_html).group(1))
    grahan = json.loads(re.search(r"const GRAHAN=(\[.*?\]);", index_html).group(1))
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    ev = []
    def add(day, summary, desc, key):
        d = datetime.date.fromisoformat(day); e = d + datetime.timedelta(days=1)
        uid = _uuid.uuid5(_uuid.NAMESPACE_URL, f"mdm/{day}/{key}")
        ev.extend(["BEGIN:VEVENT", f"UID:{uid}@shaktipeethmaadurgamandir", f"DTSTAMP:{now}",
               f"DTSTART;VALUE=DATE:{d:%Y%m%d}", f"DTEND;VALUE=DATE:{e:%Y%m%d}",
               f"SUMMARY:{_ics_text(summary)}", f"DESCRIPTION:{_ics_text(desc)}", "TRANSP:TRANSPARENT",
               "BEGIN:VALARM", "ACTION:DISPLAY", f"DESCRIPTION:{_ics_text(summary)}", "TRIGGER:-PT6H", "END:VALARM", "END:VEVENT"])
    place = "Shaktipeeth Maa Durga Mandir, Rathi Nagar, Aligarh"
    for day, names in sorted(fest.items()):
        add(day, ", ".join(names), f"{place}. Date as per the New Delhi panchang.", "fest")
    for g in grahan:
        add(g["d"], g["en"], f'{g["nen"]} {place}.', "grahan")
    for r in snap["cols"].get("events", []):
        d = r["data"]
        if d.get("date", "") >= datetime.date.today().isoformat():
            add(d["date"], "At the mandir: " + d["title"], (d.get("desc") or "") + f" {place}.", "ev-" + r["id"])
    head = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Shaktipeeth Maa Durga Mandir//Festivals//EN", "CALSCALE:GREGORIAN",
            "METHOD:PUBLISH", "X-WR-CALNAME:Maa Durga Mandir festivals", "X-WR-TIMEZONE:Asia/Kolkata",
            "X-WR-CALDESC:Festivals\\, Ekadashis\\, eclipses and events at Shaktipeeth Maa Durga Mandir\\, Aligarh",
            "REFRESH-INTERVAL;VALUE=DURATION:P1D", "X-PUBLISHED-TTL:P1D"]
    return "\r\n".join(_fold(l) for l in head + ev + ["END:VCALENDAR"]) + "\r\n"

def pwa(out):
    h = open(os.path.join(out, "index.html")).read()
    head = ('<link rel="manifest" href="manifest.webmanifest">\n<link rel="apple-touch-icon" href="icons/apple-touch-icon.png">\n'
            '<meta name="apple-mobile-web-app-capable" content="yes">\n<meta name="mobile-web-app-capable" content="yes">\n'
            '<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">\n<meta name="apple-mobile-web-app-title" content="Maa Durga Mandir">\n')
    h = sub(h, '<meta name="theme-color" content="#86090f">', head + '<meta name="theme-color" content="#86090f">')
    h = sub(h, 'content="width=device-width, initial-scale=1"', 'content="width=device-width, initial-scale=1, viewport-fit=cover"')
    h = sub(h, "</body>", APP_SNIPPET + "</body>")
    open(os.path.join(out, "index.html"), "w").write(h)
    shutil.copytree(os.path.join(PWA, "icons"), os.path.join(out, "icons"))
    sc = lambda n, u, i: {"name": n, "short_name": n.split()[0], "url": u, "icons": [{"src": f"icons/sc-{i}.png", "sizes": "96x96", "type": "image/png"}]}
    manifest = {"name": "Shaktipeeth Maa Durga Mandir", "short_name": "Maa Durga Mandir", "id": "./", "start_url": "./?source=app", "scope": "./",
                "display": "standalone", "orientation": "portrait", "background_color": "#86090f", "theme_color": "#86090f", "lang": "hi",
                "description": "Darshan and aarti timings, today's panchang, festivals, seva and photos of Shaktipeeth Maa Durga Mandir, Aligarh.",
                "categories": ["lifestyle", "education"],
                "icons": [{"src": "icons/icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any"},
                          {"src": "icons/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any"},
                          {"src": "icons/maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"}],
                "shortcuts": [sc("Panchang today", "./?source=app#panchang", "panchang"), sc("Darshan timings", "./?source=app#darshan", "darshan"),
                              sc("Gallery", "./?source=app#gallery", "gallery"), sc("Daan and seva", "./?source=app#seva", "daan")]}
    json.dump(manifest, open(os.path.join(out, "manifest.webmanifest"), "w"), ensure_ascii=False, indent=1)
    snap = load_snapshot()
    open(os.path.join(out, "festivals.ics"), "w", newline="").write(build_ics(h, snap))
    files = ["./", "./index.html", "./og.jpg", "./manifest.webmanifest"] + [f"./icons/{f}" for f in sorted(os.listdir(os.path.join(out, "icons")))] + [f"./img/t/{f}" for f in sorted(os.listdir(os.path.join(out, "img", "t")))] + sorted(f"./img/m/{i}.jpg" for i in key_images(snap) if os.path.exists(os.path.join(out, "img", "m", i + ".jpg")))
    ver = hashlib.sha256((h + json.dumps(files)).encode()).hexdigest()[:10]
    sw = f"""const V='mdm-{ver}',CORE={json.dumps(files)};
self.addEventListener('install',e=>{{e.waitUntil(caches.open(V).then(c=>c.addAll(CORE)).then(()=>self.skipWaiting()))}});
self.addEventListener('activate',e=>{{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k!==V).map(k=>caches.delete(k)))).then(()=>self.clients.claim()))}});
self.addEventListener('fetch',e=>{{const r=e.request;if(r.method!=='GET')return;
 if(r.mode==='navigate'){{e.respondWith(fetch(r).then(res=>{{const c=res.clone();caches.open(V).then(x=>x.put('./index.html',c));return res}}).catch(()=>caches.match('./index.html')));return}}
 if(new URL(r.url).pathname.endsWith('.mp4'))return;
 if(new URL(r.url).pathname.endsWith('.ics')){{e.respondWith(fetch(r).catch(()=>caches.match(r)));return}}
 e.respondWith(caches.match(r).then(m=>m||fetch(r).then(res=>{{if(res.ok||res.type==='opaque'){{const c=res.clone();caches.open(V).then(x=>x.put(r,c))}}return res}})))}});
"""
    open(os.path.join(out, "sw.js"), "w").write(sw)


if __name__ == "__main__":
    main()
