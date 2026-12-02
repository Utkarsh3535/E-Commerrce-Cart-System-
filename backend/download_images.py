"""Download REAL product photos (needs internet). Run from the backend folder:

    python download_images.py

Food/drink items  -> Open Food Facts (real pack photos, free, no key)
Other items       -> skipped by default (clothes/shoes keep generated pictures);
                     add  --all  to also try Wikimedia Commons (often blocked / inexact)
Takes ~10-15 minutes because the free service limits requests. You can press
Ctrl+C any time and re-run later: photos already saved are skipped.
Photos are saved to frontend/static/products/<id>.jpg and the shop uses them
automatically. Items not found keep their generated picture. Safe to re-run;
use  --force  to re-download everything.
"""
import json, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from app.catalog import PRODUCTS  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "frontend" / "static" / "products"
OUT.mkdir(parents=True, exist_ok=True)
UA = {"User-Agent": "EverydayMarketStudentProject/1.0 (college project)"}
FOOD = {"grocery", "snacks", "cold drinks", "biscuits", "chocolates", "instant food", "breakfast",
        "cooking", "spices", "juices", "tea & coffee", "health drinks", "hair care"}
FORCE = "--force" in sys.argv
ALL = "--all" in sys.argv


def get(url, binary=False):
    for wait in (0, 20, 45, 90):          # retry politely when the server says "too many requests"
        if wait:
            print(f"      busy, waiting {wait}s ...")
            time.sleep(wait)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
                data = r.read()
            return data if binary else json.loads(data.decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code != 429:
                raise
    raise RuntimeError("server kept refusing (429)")


def off_photo(p):
    q = urllib.parse.urlencode({"search_terms": p.name, "search_simple": 1, "action": "process", "json": 1,
                                "page_size": 10, "fields": "product_name,brands,image_front_url"})
    res = get("https://world.openfoodfacts.org/cgi/search.pl?" + q).get("products", [])
    brand = p.brand.lower().replace("'", "").replace("é", "e")
    best = None
    for it in res:
        if not it.get("image_front_url"):
            continue
        b = (it.get("brands") or "").lower().replace("'", "").replace("é", "e")
        if brand.split()[0] in b:
            return it["image_front_url"]
        best = best or it["image_front_url"]
    return best


def commons_photo(p):
    q = urllib.parse.urlencode({"action": "query", "generator": "search", "gsrsearch": p.name,
                                "gsrnamespace": 6, "gsrlimit": 8, "prop": "imageinfo",
                                "iiprop": "url|mime", "iiurlwidth": 700, "format": "json"})
    pages = (get("https://commons.wikimedia.org/w/api.php?" + q).get("query") or {}).get("pages", {})
    for pg in sorted(pages.values(), key=lambda x: x.get("index", 99)):
        info = (pg.get("imageinfo") or [{}])[0]
        if info.get("mime") == "image/jpeg" and info.get("thumburl"):
            return info["thumburl"]
    return None


ok = miss = 0
for pid, p in PRODUCTS.items():
    dest = OUT / f"{pid}.jpg"
    if p.category not in FOOD and not ALL:
        continue
    if dest.exists() and not FORCE:
        ok += 1
        continue
    try:
        url = off_photo(p) if p.category in FOOD else commons_photo(p)
        if not url:
            raise ValueError("no photo found")
        dest.write_bytes(get(url, binary=True))
        ok += 1
        print(f"OK    {pid}  {p.name}")
    except Exception as e:
        miss += 1
        print(f"MISS  {pid}  {p.name}  ({e})")
    time.sleep(7 if p.category in FOOD else 2)   # Open Food Facts allows ~10 searches/min
print(f"\nDone: {ok} photos, {miss} not found (those keep the generated picture).")
print("Restart the server and hard-refresh the browser (Ctrl+F5).")
