#!/usr/bin/env python3
"""Pictures for the 500 words, from Openverse (openly licensed images from Flickr, Wikimedia Commons and others;
no key needed), searched with tools/img_queries.txt: a thing you can see for each word. Saved small in img/<word>.webp so they show offline, with who made each and its license in
data/images.js (shown under the picture: CC licenses ask for that).

  python3 tools/fetch_images.py              fetch words that have no picture yet (3 choices each, the first is used)
  python3 tools/fetch_images.py abase nimble just these words (again, even if they have one)
  python3 tools/fetch_images.py --review     write tools/img_review.html: see every word's 3 choices, pick one or none,
                                             then "Download picks" saves picks.json
  python3 tools/fetch_images.py --apply picks.json   use those picks

Choices are kept in tools/img_cand/ (not part of the app). A word picked "none" gets no picture and is not fetched again.
Openverse lets a client without a key make a limited number of searches a day: when it says stop, run this again later;
words already done are skipped.
"""
from concurrent.futures import ThreadPoolExecutor
import io, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG, CAND = os.path.join(ROOT, "img"), os.path.join(ROOT, "tools", "img_cand")
META = os.path.join(CAND, "meta.json")        # every candidate's credit, and which one each word uses
OUT_JS = os.path.join(ROOT, "data", "images.js")
UA = "vocab-app/1.0"
W, H, Q = 480, 360, 72                         # largest size kept, WebP quality

def words():
    text = open(os.path.join(ROOT, "data", "words.js"), encoding="utf-8").read()
    return json.loads(re.search(r"const VWL=(\[.*?\]);", text).group(1))

def get(url, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()

def queries():
    out = {}
    for line in open(os.path.join(ROOT, "tools", "img_queries.txt"), encoding="utf-8"):
        if ":" in line and not line.startswith("#"):
            w, q = line.split(":", 1); out[w.strip()] = q.strip()
    return out

def openverse(q):
    url = "https://api.openverse.org/v1/images/?" + urllib.parse.urlencode({"q": q, "page_size": 12, "mature": "false"})
    for tries in range(3):                             # Openverse is sometimes slow to answer
        try:
            return json.loads(get(url, 60)).get("results", [])
        except urllib.error.HTTPError as e:
            if e.code < 500 or tries == 2: raise       # 429 (too many) stops the run; 502-504 is worth a retry
            time.sleep(10)
        except Exception:
            if tries == 2: raise
            time.sleep(5)

def search(w):
    q = queries().get(w, w)
    found = openverse(q)
    if len(found) < 6 and " " in q:                    # a long phrase finds little: add its last word, the thing itself
        seen = {r["id"] for r in found}
        found += [r for r in openverse(q.split()[-1]) if r["id"] not in seen]
    res = []
    for r in found:
        wd, ht = r.get("width") or 0, r.get("height") or 0
        if wd and ht and not 0.5 <= wd / ht <= 2.2:   # long strips and tall slivers look bad in a card
            continue
        if (r.get("filetype") or "").lower() in ("svg", "gif"):
            continue
        res.append(r)
    return res

def small(url):
    """A 640-pixel copy where the site has one: much quicker than the full picture."""
    m = re.match(r"(https://live\.staticflickr\.com/\d+/\d+_[0-9a-f]+)(?:_[a-z])?\.jpg$", url)
    if m: return m.group(1) + "_z.jpg"
    m = re.match(r"https://upload\.wikimedia\.org/wikipedia/commons/(\w/\w\w)/([^/]+\.(?:jpe?g|png))$", url, re.I)
    if m: return f"https://upload.wikimedia.org/wikipedia/commons/thumb/{m.group(1)}/{m.group(2)}/640px-{m.group(2)}"
    return url

def shrink(data):
    im = Image.open(io.BytesIO(data))
    im = im.convert("RGB")
    im.thumbnail((W, H), Image.LANCZOS)
    b = io.BytesIO(); im.save(b, "WEBP", quality=Q, method=6)
    return b.getvalue()

def credit(r):
    return {"t": (r.get("title") or "")[:120], "by": (r.get("creator") or "")[:80],
            "lic": ("CC0" if r.get("license") == "cc0" else "Public domain" if r.get("license") == "pdm"
                    else "CC " + (r.get("license") or "").upper() + " " + (r.get("license_version") or "")).strip(),
            "u": r.get("foreign_landing_url") or r.get("url")}

def load_meta():
    return json.load(open(META, encoding="utf-8")) if os.path.exists(META) else {}

def save_meta(m):
    json.dump(m, open(META, "w", encoding="utf-8"), ensure_ascii=False, indent=0, sort_keys=True)

def use(meta, w, i):
    """Make choice i (0-2) the word's picture, or None for no picture."""
    meta[w]["use"] = i
    dst = os.path.join(IMG, w + ".webp")
    if i is None:
        if os.path.exists(dst): os.remove(dst)
        return
    with open(os.path.join(CAND, f"{w}_{i + 1}.webp"), "rb") as f, open(dst, "wb") as g:
        g.write(f.read())

def fetch(w):
    got = []
    for r in search(w):
        if len(got) == 3: break
        try:
            data = shrink(get(small(r["url"]), 40))
        except Exception:
            try: data = shrink(get(r["url"], 40))   # a picture smaller than 640 has no such copy
            except Exception: continue
        if len(data) < 2500: continue                 # a blank or "image removed" placeholder
        got.append(credit(r))
        with open(os.path.join(CAND, f"{w}_{len(got)}.webp"), "wb") as f: f.write(data)
    return got

def write_js(meta):
    keep = {w: meta[w]["c"][meta[w]["use"]] for w in sorted(meta)
            if meta[w].get("use") is not None and os.path.exists(os.path.join(IMG, w + ".webp"))}
    with open(OUT_JS, "w", encoding="utf-8") as f:
        f.write("'use strict';\n// made by tools/fetch_images.py: words that have a picture in img/, with its credit"
                " (t: title, by: who made it, lic: license, u: where it came from)\n")
        f.write("const IMAGES=" + json.dumps(keep, ensure_ascii=False, separators=(",", ":")) + ";\n")
    return len(keep)

def review(meta):
    esc = lambda s: (s or "").replace("&", "&amp;").replace("<", "&lt;").replace('"', "&quot;")
    rows = []
    for w in words():
        m = meta.get(w)
        if not m: continue
        cells = "".join(
            f'<label><input type="radio" name="{w}" value="{i}"{" checked" if m["use"] == i else ""}>'
            f'<img src="img_cand/{w}_{i + 1}.webp" loading="lazy"><small>{esc(c["t"])}</small></label>'
            for i, c in enumerate(m["c"]))
        none = f'<label class="none"><input type="radio" name="{w}" value="none"{" checked" if m["use"] is None else ""}>none</label>'
        rows.append(f'<div class="w"><h3>{w}</h3><div class="c">{cells}{none}</div></div>')
    page = """<!DOCTYPE html><html><head><meta charset="utf-8"><title>Pick pictures</title><style>
body{font:14px system-ui;margin:20px;background:#f6f6f2}.w{background:#fff;margin:0 0 12px;padding:10px 14px;border-radius:8px}
h3{margin:0 0 6px}.c{display:flex;gap:12px;align-items:flex-start}label{width:200px;cursor:pointer}
img{width:200px;height:150px;object-fit:cover;display:block;border-radius:6px;border:3px solid transparent}
input{display:none}input:checked+img{border-color:#0A6A4B}.none{width:70px;padding:8px;border:3px solid #ddd;border-radius:6px;text-align:center}
.none:has(input:checked){border-color:#c33;color:#c33}small{display:block;color:#777;height:2.6em;overflow:hidden}
#go{position:fixed;top:12px;right:12px;padding:10px 16px;font-size:15px;background:#0A6A4B;color:#fff;border:0;border-radius:6px}
</style></head><body><button id="go">Download picks</button><p>Click the best picture for each word, or <b>none</b>.
Then <b>Download picks</b> and run <code>python3 tools/fetch_images.py --apply picks.json</code>.</p>""" + "".join(rows) + """
<script>go.onclick=()=>{const p={};for(const e of document.querySelectorAll('input:checked'))p[e.name]=e.value=='none'?null:+e.value;
const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(p)],{type:'application/json'}));a.download='picks.json';a.click()}</script></body></html>"""
    out = os.path.join(ROOT, "tools", "img_review.html")
    open(out, "w", encoding="utf-8").write(page)
    print("open", out)

def main(args):
    os.makedirs(IMG, exist_ok=True); os.makedirs(CAND, exist_ok=True)
    meta = load_meta()
    if args[:1] == ["--review"]:
        return review(meta)
    if args[:1] == ["--apply"]:
        picks = json.load(open(args[1], encoding="utf-8")); n = 0
        for w, i in picks.items():
            if w in meta and meta[w]["use"] != i: use(meta, w, i); n += 1
        save_meta(meta); print(f"changed {n}; {write_js(meta)} words have a picture"); return
    todo = args or [w for w in words() if w not in meta]
    done, stop = 0, False
    def one(w):
        nonlocal stop
        if stop: return w, None
        try:
            got = fetch(w)
            time.sleep(1)
            return w, got
        except urllib.error.HTTPError as e:
            if e.code == 429: stop = True; return w, None
            return w, e
        except Exception as e:
            return w, e
    try:
        with ThreadPoolExecutor(4) as ex:                # 4 words at a time: each search takes Openverse ~10 seconds
            for w, got in ex.map(one, todo):
                if got is None: continue
                if isinstance(got, Exception):
                    print(f"{w}: skipped ({got}); run again to retry", flush=True); continue
                meta[w] = {"c": got, "use": None}
                if got: use(meta, w, 0)
                done += 1
                print(f"{w}: {len(got)} choice{'s' if len(got) != 1 else ''}", flush=True)
                if done % 10 == 0: save_meta(meta)
        if stop: print("Openverse says: too many searches for now. Run this again later to go on.")
    finally:
        save_meta(meta)
        print(f"fetched {done} words; {write_js(meta)} of {len(words())} words have a picture")

if __name__ == "__main__":
    main(sys.argv[1:])
