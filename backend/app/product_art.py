"""Offline product artwork.

Every product image is drawn here from the product's *own* data (name, brand,
colour, type), so a product can never show another product's picture or
another brand's name. No internet connection is needed.
"""
from __future__ import annotations

from html import escape

# --------------------------------------------------------------------------
# colour helpers
# --------------------------------------------------------------------------
COLOR_WORDS = {
    "white": "#f4f4f2", "black": "#1d1d20", "navy": "#1f2f5c", "red": "#d62828",
    "grey": "#8d949e", "gray": "#8d949e", "blue": "#2f6fbd", "brown": "#7b4a2a",
    "olive": "#6b7236", "green": "#2e8b57", "light": "#8fbbe8", "dark": "#1e3a6e",
    "indigo": "#2c3e82", "beige": "#d8c3a0", "khaki": "#b8a56d", "tan": "#b98c5a",
    "cream": "#efe6cf", "charcoal": "#3b3f46", "maroon": "#7a1f2b", "stone": "#bdb5a6",
    "bone": "#e5dccb", "printed": "#e0662f", "check": "#3f8f5d",
}

BRAND_COLORS = {
    "Nike": "#111111", "PUMA": "#c8102e", "Adidas": "#1b1b1b", "Campus": "#0c4da2",
    "Skechers": "#1565c0", "Red Tape": "#b71c1c", "Woodland": "#6d4c2b",
    "Crocs": "#2e9e3f", "Bata": "#d32f2f", "U.S. Polo Assn.": "#13294b",
    "Flying Machine": "#0d47a1", "Roadster": "#c0392b", "Max": "#1e88e5",
    "Levi's": "#b3172b", "Allen Solly": "#2a3a6b", "Peter England": "#0b3d91",
    "Wrangler": "#d4a017", "Lee Cooper": "#00695c", "Decathlon": "#0082c3",
    "Fortune": "#f39200", "India Gate": "#7b1e1e", "Aashirvaad": "#b5121b",
    "Tata Sampann": "#2e7d32", "Amul": "#0a5da8", "Tata": "#1f4e9c",
    "Maggi": "#e2231a", "Tata Tea": "#8e1b1b", "Parachute": "#0057b8",
    "Dabur": "#00843d", "Indulekha": "#2e7d32", "Skybags": "#e91e63",
    "Lay's": "#ffc400", "Kurkure": "#e65100", "Bingo!": "#0b3d91",
    "Coca-Cola": "#e61a27", "Sprite": "#00a651", "Thums Up": "#202020",
    "Jean Paul Gaultier": "#274690", "Davidoff": "#1e88e5", "Jaguar": "#1b1b1b",
    "Titan": "#8d5a3b", "Logitech": "#00a3d9", "boAt": "#e4002b", "JBL": "#ff6a00",
    "Generic": "#555555",
}


def _clamp(v: float) -> int:
    return max(0, min(255, int(round(v))))


def _rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def shade(h: str, f: float) -> str:
    """f<0 darkens, f>0 lightens (towards white)."""
    r, g, b = _rgb(h)
    if f >= 0:
        r, g, b = (r + (255 - r) * f, g + (255 - g) * f, b + (255 - b) * f)
    else:
        r, g, b = (r * (1 + f), g * (1 + f), b * (1 + f))
    return "#%02x%02x%02x" % (_clamp(r), _clamp(g), _clamp(b))


def luma(h: str) -> float:
    r, g, b = _rgb(h)
    return (0.299 * r + 0.587 * g + 0.114 * b) / 255


def on(h: str) -> str:
    return "#111111" if luma(h) > 0.62 else "#ffffff"


def color_from_text(text: str, default: str = "#6b7a99") -> str:
    t = (text or "").lower().replace("/", " ")
    words = t.split()
    if not words:
        return default
    if words[0] in ("light", "dark") and len(words) > 1:
        base = COLOR_WORDS.get(words[1], default)
        return shade(base, 0.35) if words[0] == "light" else shade(base, -0.35)
    for w in words:
        if w in COLOR_WORDS:
            return COLOR_WORDS[w]
    return default


def accent_from_text(text: str, main: str) -> str:
    """Second colour for 'White/Navy', 'Black/White' style names."""
    parts = (text or "").replace("/", " ").lower().split()
    cols = [COLOR_WORDS[p] for p in parts if p in COLOR_WORDS]
    if len(cols) >= 2 and cols[1] != main:
        return cols[1]
    return shade(main, -0.35) if luma(main) > 0.4 else shade(main, 0.45)


def wrap(text: str, width: int, max_lines: int = 3) -> list[str]:
    words, lines, cur = text.split(), [], ""
    for w in words:
        if len(cur) + len(w) + (1 if cur else 0) <= width:
            cur = f"{cur} {w}".strip()
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines[:max_lines]


def txt(x, y, s, size=20, fill="#fff", weight=800, anchor="middle", spacing=0, extra=""):
    return (f'<text x="{x}" y="{y}" font-family="Arial Black,Arial,Helvetica,sans-serif" '
            f'font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}" '
            f'letter-spacing="{spacing}" {extra}>{escape(s)}</text>')


def label_block(cx, cy, name, brand, w, h, bg, fg, brand_size=24):
    """Brand + product name printed on a pack/bottle label (always fits the label)."""
    b = brand.upper()
    blines = wrap(b, 11, 2) if len(b) > 11 else [b]
    size = min(brand_size, max(10, int(w / (max(len(l) for l in blines) * 0.74))))
    out, y = [], cy
    for l in blines:
        out.append(txt(cx, y, l, size, fg, 900, spacing=0.3))
        y += size + 2
    sub = name
    if sub.lower().startswith(brand.lower()):
        sub = sub[len(brand):].strip()
    lines = wrap(sub, max(8, int(w / 9.5)), 3)
    y += 8
    for ln in lines:
        out.append(txt(cx, y, ln, 14, fg, 700))
        y += 19
    return "".join(out)


# --------------------------------------------------------------------------
# garments & footwear
# --------------------------------------------------------------------------
def _sneaker(c, a, brand, **_):
    d = shade(c, -0.25)
    return f'''
<path d="M52 268 Q52 300 92 300 H334 Q362 300 362 276 V262 H52Z" fill="#f8f8f6" stroke="#cfcfca" stroke-width="2"/>
<path d="M56 262 V204 Q56 188 76 186 L138 180 Q170 150 202 162 L228 192 Q262 206 322 226 Q358 238 360 262Z" fill="{c}"/>
<path d="M138 180 Q170 150 202 162 L228 192 Q190 196 150 192Z" fill="{d}" opacity=".55"/>
<path d="M90 262 Q170 236 330 250 V262Z" fill="{a}"/>
<g stroke="{on(c)}" stroke-width="3" stroke-linecap="round" opacity=".85"><path d="M168 176 l26 14"/><path d="M182 168 l26 15"/><path d="M196 164 l24 14"/></g>
<rect x="70" y="214" width="46" height="14" rx="7" fill="{a}"/>
'''


def _clog(c, a, brand, **_):
    d = shade(c, -0.25)
    holes = "".join(f'<circle cx="{x}" cy="{y}" r="7" fill="{d}"/>' for x, y in
                    [(150, 190), (178, 182), (206, 184), (234, 196), (162, 214), (192, 210), (222, 218), (252, 224)])
    return f'''
<path d="M54 270 Q54 304 96 304 H326 Q362 304 362 272 Q362 252 330 246 Q292 238 262 212 Q238 168 190 170 Q132 172 112 196 Q54 214 54 270Z" fill="{c}"/>
<path d="M54 272 Q54 304 96 304 H326 Q362 304 362 274 V268 H54Z" fill="{d}" opacity=".35"/>
{holes}
<path d="M112 196 Q176 120 258 190" fill="none" stroke="{a}" stroke-width="16" stroke-linecap="round"/>
<circle cx="112" cy="198" r="9" fill="#e9e9e5" stroke="#bdbdb8"/><circle cx="258" cy="190" r="9" fill="#e9e9e5" stroke="#bdbdb8"/>
'''


def _slide(c, a, brand, **_):
    d = shade(c, -0.3)
    return f'''
<path d="M70 280 Q58 230 98 160 Q130 112 168 116 Q214 120 236 188 Q252 236 238 282 Q226 312 160 312 Q92 312 70 280Z" fill="#e6e3dc" stroke="#c8c4ba" stroke-width="2"/>
<path d="M84 270 Q74 228 106 168 Q130 128 164 130 Q204 134 222 190 Q236 232 226 272 Q214 296 160 296 Q106 296 84 270Z" fill="{d}" opacity=".35"/>
<path d="M94 210 Q158 164 236 214 L226 256 Q160 214 104 258Z" fill="{c}"/>
<path d="M94 210 Q158 164 236 214" fill="none" stroke="{a}" stroke-width="6" stroke-linecap="round"/>
'''


def _tee(c, a, brand, name="", polo=False, **_):
    t = on(c)
    collar = (f'<path d="M168 92 L200 130 L232 92 L254 100 L222 146 H178 L146 100Z" fill="{shade(c,-0.18)}"/>'
              f'<path d="M200 130 V200" stroke="{shade(c,-0.35)}" stroke-width="3"/>'
              f'<circle cx="200" cy="152" r="3.5" fill="{shade(c,-0.4)}"/><circle cx="200" cy="176" r="3.5" fill="{shade(c,-0.4)}"/>'
              if polo else
              f'<path d="M166 92 Q200 140 234 92" fill="none" stroke="{shade(c,-0.2)}" stroke-width="12" stroke-linecap="round"/>')
    chest = "" if polo else txt(200, 190, brand.upper()[:14], 22 if len(brand) < 9 else 15, t, 900, spacing=1)
    return f'''
<path d="M146 92 L92 118 L60 178 L104 200 L124 168 V316 H276 V168 L296 200 L340 178 L308 118 L254 92 Q200 136 146 92Z" fill="{c}" stroke="{shade(c,-0.2)}" stroke-width="2"/>
<path d="M60 178 L104 200 L112 184 L74 164Z M340 178 L296 200 L288 184 L326 164Z" fill="{a}" opacity=".9"/>
{collar}{chest}
'''


def _shirt(c, a, brand, **_):
    d = shade(c, -0.22)
    btn = "".join(f'<circle cx="200" cy="{y}" r="3.5" fill="{d}"/>' for y in (170, 206, 242, 278))
    return f'''
<path d="M146 92 L88 118 L58 232 L102 242 L124 176 V318 H276 V176 L298 242 L342 232 L312 118 L254 92Z" fill="{c}" stroke="{d}" stroke-width="2"/>
<path d="M146 92 L200 150 L254 92 L236 84 L200 112 L164 84Z" fill="{shade(c,.18)}" stroke="{d}" stroke-width="2"/>
<path d="M200 150 V318" stroke="{d}" stroke-width="3"/>{btn}
<rect x="214" y="190" width="46" height="44" rx="4" fill="none" stroke="{d}" stroke-width="2.5"/>
<path d="M58 232 L102 242 L106 226 L64 214Z M342 232 L298 242 L294 226 L336 214Z" fill="{a}" opacity=".8"/>
'''


def _jeans(c, a, brand, **_):
    d = shade(c, -0.3)
    return f'''
<path d="M112 70 H288 L318 330 H224 L200 160 L176 330 H82Z" fill="{c}" stroke="{d}" stroke-width="2"/>
<rect x="112" y="70" width="176" height="26" fill="{shade(c,-.15)}"/>
<path d="M200 96 V160" stroke="{d}" stroke-width="3"/>
<path d="M126 98 Q150 130 176 112" fill="none" stroke="{a}" stroke-width="3" stroke-dasharray="6 5"/>
<path d="M274 98 Q250 130 224 112" fill="none" stroke="{a}" stroke-width="3" stroke-dasharray="6 5"/>
<g fill="{d}"><circle cx="150" cy="84" r="3"/><circle cx="200" cy="84" r="3"/><circle cx="250" cy="84" r="3"/></g>
<rect x="228" y="170" width="46" height="24" rx="3" fill="{a}"/>
{txt(251, 187, brand.upper()[:6], 11, on(a), 900)}
'''


def _pants(c, a, brand, **_):
    d = shade(c, -0.3)
    return f'''
<path d="M120 70 H280 L304 330 H222 L200 150 L178 330 H96Z" fill="{c}" stroke="{d}" stroke-width="2"/>
<rect x="120" y="70" width="160" height="24" fill="{d}" opacity=".6"/>
<path d="M156 94 L122 330" stroke="{a}" stroke-width="7"/><path d="M244 94 L278 330" stroke="{a}" stroke-width="7"/>
<path d="M170 94 Q200 116 230 94" fill="none" stroke="{a}" stroke-width="4"/>
<g stroke="{a}" stroke-width="3"><path d="M184 94 l-6 22"/><path d="M216 94 l6 22"/></g>
'''


def _hoodie(c, a, brand, name="", zip_=False, **_):
    d = shade(c, -0.22)
    t = on(c)
    mid = (f'<path d="M200 128 V318" stroke="{d}" stroke-width="4"/><rect x="195" y="128" width="10" height="16" rx="2" fill="{a}"/>'
           if zip_ else
           f'<path d="M168 280 Q200 296 232 280 L226 250 H174Z" fill="{d}" opacity=".5"/>')
    return f'''
<path d="M140 84 L84 112 L54 250 L98 260 L122 190 V322 H278 V190 L302 260 L346 250 L316 112 L260 84 Q200 66 140 84Z" fill="{c}" stroke="{d}" stroke-width="2"/>
<path d="M146 86 Q200 36 254 86 Q252 130 200 150 Q148 130 146 86Z" fill="{shade(c,-.1)}" stroke="{d}" stroke-width="2"/>
<path d="M162 90 Q200 60 238 90 Q232 122 200 134 Q168 122 162 90Z" fill="{d}" opacity=".55"/>
<path d="M186 134 V176 M214 134 V176" stroke="{a}" stroke-width="4" stroke-linecap="round"/>
<path d="M122 300 H278" stroke="{d}" stroke-width="10"/>
{mid}{txt(200, 232 if not zip_ else 214, brand.upper()[:12], 22 if len(brand) < 9 else 15, t, 900, spacing=1, extra='' if not zip_ else 'transform="translate(60 0)" ')}
'''


def _jacket(c, a, brand, name="", denim=False, **_):
    d = shade(c, -0.3)
    t = on(c)
    stitch = f'stroke="{a}" stroke-dasharray="5 4"' if denim else f'stroke="{d}"'
    return f'''
<path d="M140 80 L82 108 L52 270 L100 280 L124 200 V322 H276 V200 L300 280 L348 270 L318 108 L260 80Z" fill="{c}" stroke="{d}" stroke-width="2"/>
<path d="M140 80 L200 140 L260 80 L240 70 L200 100 L160 70Z" fill="{shade(c,.12)}" stroke="{d}" stroke-width="2"/>
<path d="M200 140 V322" stroke="{d}" stroke-width="4"/>
<rect x="138" y="214" width="44" height="42" rx="4" fill="none" {stitch} stroke-width="3"/>
<rect x="218" y="214" width="44" height="42" rx="4" fill="none" {stitch} stroke-width="3"/>
<path d="M124 150 H276" fill="none" {stitch} stroke-width="3"/>
{txt(238, 186, brand.upper()[:8], 12, t, 900, spacing=.5)}
<circle cx="200" cy="168" r="5" fill="{a}"/><circle cx="200" cy="198" r="5" fill="{a}"/><circle cx="200" cy="228" r="5" fill="{a}"/>
'''


def _shorts(c, a, brand, **_):
    d = shade(c, -0.3)
    return f'''
<path d="M104 110 H296 L322 270 H224 L200 206 L176 270 H78Z" fill="{c}" stroke="{d}" stroke-width="2"/>
<rect x="104" y="110" width="192" height="28" fill="{d}" opacity=".6"/>
<path d="M168 112 Q200 134 232 112" fill="none" stroke="{a}" stroke-width="4"/>
<path d="M104 160 L90 270" stroke="{a}" stroke-width="7"/><path d="M296 160 L310 270" stroke="{a}" stroke-width="7"/>
{txt(200, 186, brand.upper()[:10], 14, on(c), 900, spacing=1)}
'''


def _backpack(c, a, brand, **_):
    d = shade(c, -0.3)
    return f'''
<path d="M160 80 Q160 52 200 52 Q240 52 240 80" fill="none" stroke="{d}" stroke-width="10" stroke-linecap="round"/>
<rect x="104" y="76" width="192" height="240" rx="56" fill="{c}" stroke="{d}" stroke-width="2"/>
<rect x="132" y="206" width="136" height="78" rx="18" fill="{shade(c,-.18)}" stroke="{d}" stroke-width="2"/>
<path d="M132 238 H268" stroke="{a}" stroke-width="5"/><rect x="190" y="230" width="20" height="18" rx="4" fill="{a}"/>
<path d="M150 124 H250" stroke="{a}" stroke-width="5" stroke-linecap="round"/>
<path d="M104 160 Q80 200 104 250 M296 160 Q320 200 296 250" fill="none" stroke="{d}" stroke-width="12" stroke-linecap="round"/>
{txt(200, 170, brand.upper()[:10], 22, on(c), 900, spacing=1)}
'''


# --------------------------------------------------------------------------
# packs, bottles, gadgets (brand + product name printed on the label)
# --------------------------------------------------------------------------
def _bag(c, a, brand, name="", **_):          # rice / atta sack
    fg = on(c)
    return f'''
<path d="M116 72 Q200 54 284 72 L300 318 Q200 334 100 318Z" fill="{c}" stroke="{shade(c,-.3)}" stroke-width="2"/>
<path d="M116 72 Q200 90 284 72" fill="none" stroke="{shade(c,-.3)}" stroke-width="4"/>
<path d="M120 84 Q200 100 280 84" fill="none" stroke="{a}" stroke-width="3" stroke-dasharray="5 4"/>
<rect x="128" y="130" width="144" height="150" rx="14" fill="{a}"/>
{label_block(200, 176, name, brand, 130, 130, a, on(a), 22 if len(brand) < 10 else 17)}
<circle cx="200" cy="262" r="0" fill="{fg}"/>
'''


def _pouch(c, a, brand, name="", **_):        # dal / pulses pouch
    return f'''
<path d="M122 70 H278 L292 318 H108Z" fill="{c}" stroke="{shade(c,-.3)}" stroke-width="2"/>
<path d="M122 70 H278 M120 84 H280" stroke="{shade(c,-.3)}" stroke-width="3" stroke-dasharray="4 3"/>
<ellipse cx="200" cy="268" rx="70" ry="30" fill="{a}"/>
<ellipse cx="184" cy="266" rx="14" ry="8" fill="{shade(a,-.2)}"/><ellipse cx="214" cy="272" rx="14" ry="8" fill="{shade(a,.25)}"/>
<rect x="128" y="108" width="144" height="112" rx="12" fill="#fffdf6"/>
{label_block(200, 148, name, brand, 130, 100, "#fffdf6", c, 20 if len(brand) < 10 else 15)}
'''


def _carton(c, a, brand, name="", **_):       # milk carton
    return f'''
<path d="M130 120 L170 60 H270 L230 120Z" fill="{shade(c,.25)}" stroke="{shade(c,-.3)}" stroke-width="2"/>
<path d="M130 120 H230 V326 H130Z" fill="{c}" stroke="{shade(c,-.3)}" stroke-width="2"/>
<path d="M230 120 L270 60 V266 L230 326Z" fill="{shade(c,-.2)}" stroke="{shade(c,-.3)}" stroke-width="2"/>
<rect x="140" y="170" width="80" height="110" rx="8" fill="#ffffff"/>
{txt(180, 206, brand.upper(), 22, c, 900, spacing=.3)}{txt(180, 232, 'TAAZA' if 'Taaza' in name else '', 16, a if luma(a)<.7 else c, 800)}{txt(180, 256, '1 LITRE', 13, '#555', 700)}
<circle cx="180" cy="146" r="12" fill="{a}"/>
'''


def _salt(c, a, brand, name="", **_):         # small flat pack
    return f'''
<path d="M112 72 H288 L296 316 H104Z" fill="{c}" stroke="{shade(c,-.3)}" stroke-width="2"/>
<rect x="112" y="72" width="176" height="20" fill="{shade(c,-.2)}"/>
<rect x="126" y="130" width="148" height="118" rx="12" fill="#ffffff"/>
{label_block(200, 176, name, brand, 140, 100, "#fff", c, 28)}
<path d="M120 276 H280" stroke="{a}" stroke-width="6" stroke-linecap="round"/>
'''


def _noodles(c, a, brand, name="", **_):      # pillow pack
    return f'''
<path d="M70 120 Q200 90 330 120 L316 296 Q200 322 84 296Z" fill="{c}" stroke="{shade(c,-.3)}" stroke-width="2"/>
<path d="M70 120 Q200 90 330 120" fill="none" stroke="{shade(c,-.3)}" stroke-width="3" stroke-dasharray="3 3"/>
<ellipse cx="200" cy="226" rx="110" ry="62" fill="{a}"/>
<ellipse cx="200" cy="226" rx="96" ry="50" fill="#fff6d6"/>
<path d="M130 224 q14 -22 30 0 t30 0 t30 0 t30 0" fill="none" stroke="#e8b830" stroke-width="5"/>
<path d="M136 242 q14 -22 30 0 t30 0 t30 0 t30 0" fill="none" stroke="#e8b830" stroke-width="5"/>
{txt(200, 172, brand.upper(), 38, on(c), 900, spacing=1)}
{txt(200, 198, '2-MINUTE NOODLES', 12, on(c), 800, spacing=1)}
'''


def _tea(c, a, brand, name="", **_):          # tea box
    return f'''
<rect x="118" y="64" width="164" height="256" rx="6" fill="{c}" stroke="{shade(c,-.3)}" stroke-width="2"/>
<rect x="118" y="64" width="164" height="22" fill="{shade(c,-.25)}"/>
<rect x="132" y="108" width="136" height="150" rx="10" fill="{a}"/>
{label_block(200, 152, name, brand, 120, 120, a, on(a), 22 if len(brand) < 9 else 18)}
<path d="M150 284 H250" stroke="{a}" stroke-width="5" stroke-linecap="round"/>
'''


def _oil(c, a, brand, name="", **_):          # hair oil bottle
    return f'''
<rect x="176" y="52" width="48" height="36" rx="6" fill="{shade(c,-.3)}"/>
<rect x="186" y="84" width="28" height="22" fill="{shade(c,.2)}"/>
<path d="M140 130 Q140 104 176 104 H224 Q260 104 260 130 V300 Q260 322 238 322 H162 Q140 322 140 300Z" fill="{c}" stroke="{shade(c,-.3)}" stroke-width="2"/>
<rect x="150" y="150" width="100" height="130" rx="10" fill="#fffdf4"/>
{label_block(200, 188, name, brand, 90, 110, "#fffdf4", c, 17 if len(brand) < 10 else 14)}
<path d="M164 124 V300" stroke="#fff" stroke-width="5" opacity=".25"/>
'''


def _chips(c, a, brand, name="", **_):        # snack packet
    fg = on(c)
    return f'''
<path d="M96 76 Q200 56 304 76 L320 320 Q200 340 80 320Z" fill="{c}" stroke="{shade(c,-.3)}" stroke-width="2"/>
<path d="M96 76 Q200 92 304 76" fill="none" stroke="{shade(c,-.3)}" stroke-width="4" stroke-dasharray="3 3"/>
<ellipse cx="200" cy="240" rx="92" ry="66" fill="{a}" opacity=".95"/>
<circle cx="168" cy="226" r="26" fill="#f6c453" stroke="#e0a22c" stroke-width="3"/><circle cx="214" cy="248" r="26" fill="#f2b93e" stroke="#e0a22c" stroke-width="3"/><circle cx="238" cy="214" r="20" fill="#f6c453" stroke="#e0a22c" stroke-width="3"/>
{txt(200, 138, brand.upper(), 34 if len(brand) < 8 else 28, fg, 900, spacing=0.5)}
{txt(200, 164, ' '.join(name.replace(brand,'').split())[:22], 14, fg, 800)}
'''


def _bottle(c, a, brand, name="", **_):       # cold drink bottle
    return f'''
<rect x="178" y="48" width="44" height="26" rx="6" fill="{a}"/>
<path d="M182 74 H218 V108 Q258 140 262 190 V304 Q262 326 240 326 H160 Q138 326 138 304 V190 Q142 140 182 108Z" fill="{shade(c,.15)}" stroke="{shade(c,-.3)}" stroke-width="2"/>
<path d="M138 190 H262 V304 Q262 326 240 326 H160 Q138 326 138 304Z" fill="{shade(c,-.35)}" opacity=".35"/>
<rect x="138" y="170" width="124" height="96" fill="{c}"/>
{txt(200, 212, brand.upper(), 21 if len(brand) < 9 else 17, on(c), 900, spacing=.5)}
{txt(200, 240, '750 ML', 14, on(c), 800)}
<path d="M138 258 Q200 238 262 258" fill="none" stroke="#fff" stroke-width="4" opacity=".7"/>
<path d="M156 130 Q150 190 154 290" stroke="#fff" stroke-width="5" opacity=".3" fill="none"/>
'''


def _perfume(c, a, brand, name="", **_):
    return f'''
<rect x="168" y="56" width="64" height="58" rx="8" fill="{shade(a,-.1)}" stroke="{shade(a,-.4)}" stroke-width="2"/>
<rect x="190" y="112" width="20" height="18" fill="#d5d8dc"/>
<rect x="116" y="128" width="168" height="190" rx="22" fill="{shade(c,.12)}" stroke="{shade(c,-.3)}" stroke-width="2"/>
<rect x="128" y="140" width="144" height="166" rx="14" fill="{c}" opacity=".9"/>
<rect x="138" y="172" width="124" height="96" rx="6" fill="#fbfbf8"/>
{label_block(200, 196, name, brand, 112, 80, "#fbfbf8", shade(c,-.25), 14 if len(brand) > 9 else 18)}
<path d="M134 150 V300" stroke="#fff" stroke-width="6" opacity=".25"/>
'''


def _mouse(c, a, brand, **_):
    return f'''
<path d="M200 70 Q290 70 300 170 Q308 300 200 318 Q92 300 100 170 Q110 70 200 70Z" fill="{c}" stroke="{shade(c,-.3)}" stroke-width="2"/>
<path d="M200 70 V160 M100 170 Q200 190 300 170" stroke="{shade(c,-.35)}" stroke-width="3" fill="none"/>
<rect x="190" y="104" width="20" height="40" rx="10" fill="{a}"/>
{txt(200, 252, brand.upper(), 20, on(c), 900, spacing=1)}
'''


def _headphones(c, a, brand, **_):
    return f'''
<path d="M96 220 Q96 74 200 74 Q304 74 304 220" fill="none" stroke="{shade(c,-.1)}" stroke-width="20" stroke-linecap="round"/>
<rect x="72" y="198" width="64" height="112" rx="26" fill="{c}" stroke="{shade(c,-.3)}" stroke-width="2"/>
<rect x="264" y="198" width="64" height="112" rx="26" fill="{c}" stroke="{shade(c,-.3)}" stroke-width="2"/>
<rect x="84" y="214" width="40" height="80" rx="18" fill="{a}"/><rect x="276" y="214" width="40" height="80" rx="18" fill="{a}"/>
{txt(200, 128, brand.upper(), 20, on(a) if False else c, 900, spacing=2)}
'''


def _speaker(c, a, brand, **_):
    dots = "".join(f'<circle cx="{x}" cy="{y}" r="3" fill="{shade(c,.35)}"/>' for x in range(150, 260, 18) for y in range(150, 250, 18))
    return f'''
<rect x="92" y="108" width="216" height="180" rx="48" fill="{c}" stroke="{shade(c,-.3)}" stroke-width="2"/>
<rect x="92" y="108" width="216" height="180" rx="48" fill="none" stroke="{a}" stroke-width="6" stroke-dasharray="1 0"/>
<path d="M140 108 Q200 56 260 108" fill="none" stroke="{shade(c,-.25)}" stroke-width="12" stroke-linecap="round"/>
{dots}{txt(200, 276, brand.upper(), 18, on(c), 900, spacing=3)}
'''


def _watch(c, a, brand, **_):
    marks = "".join(f'<line x1="200" y1="124" x2="200" y2="136" stroke="#222" stroke-width="3" transform="rotate({i*30} 200 200)"/>' for i in range(12))
    return f'''
<rect x="170" y="40" width="60" height="320" rx="20" fill="{a}"/>
<circle cx="200" cy="200" r="92" fill="#caa24a" stroke="#8a6b1f" stroke-width="4"/>
<circle cx="200" cy="200" r="76" fill="#fdfcf7" stroke="#8a6b1f" stroke-width="2"/>
{marks}<path d="M200 200 V146 M200 200 L238 218" stroke="#222" stroke-width="5" stroke-linecap="round"/>
<circle cx="200" cy="200" r="6" fill="#8a6b1f"/>
'''



# --------------------------------------------------------------------------
# extra packaged-food drawers (biscuits, chocolates, cereal, jars, cans ...)
# `v` is a per-product number so two products of the same kind still differ.
# --------------------------------------------------------------------------

def name_block(cx, cy, text, w, fg, size=15):
    out, y = [], cy
    for ln in wrap(text, max(8, int(w / 9.0)), 3):
        out.append(txt(cx, y, ln.upper(), size, fg, 800))
        y += size + 5
    return "".join(out)


def _flavour(name, brand):
    sub = name
    if sub.lower().startswith(brand.lower()):
        sub = sub[len(brand):].strip()
    return sub or name


def _biscuit(c, a, brand, name="", v=0, **_):   # flow-wrap biscuit packet
    fg = on(c)
    kind = v % 3
    cookies = ""
    for i, (cx, cy) in enumerate([(150, 236), (200, 250), (250, 236)]):
        if kind == 0:      # round cookie with dots
            cookies += f'<circle cx="{cx}" cy="{cy}" r="26" fill="#d9a05b" stroke="#a8702f" stroke-width="3"/><circle cx="{cx-8}" cy="{cy-6}" r="3" fill="#7a4a1d"/><circle cx="{cx+9}" cy="{cy+4}" r="3" fill="#7a4a1d"/><circle cx="{cx-2}" cy="{cy+12}" r="3" fill="#7a4a1d"/>'
        elif kind == 1:    # sandwich cream biscuit
            cookies += f'<circle cx="{cx}" cy="{cy}" r="26" fill="#4a2c1a" stroke="#2b190e" stroke-width="3"/><circle cx="{cx}" cy="{cy}" r="15" fill="none" stroke="#6a4630" stroke-width="3"/><circle cx="{cx}" cy="{cy}" r="5" fill="#f4ead8"/>'
        else:              # rectangular marie
            cookies += f'<rect x="{cx-26}" y="{cy-20}" width="52" height="40" rx="6" fill="#e2b676" stroke="#b98543" stroke-width="3"/><path d="M{cx-18} {cy-12} h36 M{cx-18} {cy} h36 M{cx-18} {cy+12} h36" stroke="#c99650" stroke-width="2" stroke-dasharray="3 4"/>'
    return f'''
<path d="M54 112 Q200 92 346 112 L336 306 Q200 326 64 306Z" fill="{c}" stroke="{shade(c,-.3)}" stroke-width="2"/>
<path d="M54 112 L66 306 M346 112 L334 306" stroke="{shade(c,-.3)}" stroke-width="10" stroke-dasharray="3 3" opacity=".55"/>
<rect x="84" y="128" width="232" height="46" rx="10" fill="{a}"/>
{txt(200, 160, brand.upper()[:14], 26 if len(brand) < 10 else 20, on(a), 900, spacing=.5)}
<ellipse cx="200" cy="244" rx="104" ry="52" fill="{shade(c,.55)}" opacity=".9"/>
{cookies}
{txt(200, 300, "BISCUITS", 12, fg, 800, spacing=2)}
'''


def _choc(c, a, brand, name="", v=0, **_):      # chocolate bar
    fg = on(c)
    sq = ""
    for r in range(2):
        for k in range(3):
            sq += f'<rect x="{128+k*48}" y="{236+r*34}" width="42" height="28" rx="4" fill="{shade("#4b2a17", .06*((r+k+v)%3))}" stroke="#2f1809" stroke-width="2"/>'
    return f'''
<g transform="rotate({-6 + (v % 3) * 3} 200 200)">
<rect x="96" y="62" width="208" height="270" rx="10" fill="{c}" stroke="{shade(c,-.35)}" stroke-width="2"/>
<rect x="96" y="62" width="208" height="22" fill="{shade(c,-.2)}"/>
<rect x="96" y="310" width="208" height="22" fill="{shade(c,-.2)}"/>
<path d="M96 84 H304 M96 310 H304" stroke="#fff" stroke-width="2" stroke-dasharray="4 4" opacity=".6"/>
<path d="M96 200 Q200 150 304 200 V232 H96Z" fill="{a}"/>
{txt(200, 128, brand.upper()[:12], 32 if len(brand) < 9 else 24, fg, 900, spacing=.5)}
{name_block(200, 158, _flavour(name, brand), 180, fg, 12)}
{sq}
</g>
'''


def _cereal(c, a, brand, name="", v=0, **_):    # cereal / oats box
    fg = on(c)
    return f'''
<path d="M118 70 L282 70 L282 322 L118 322Z" fill="{c}" stroke="{shade(c,-.3)}" stroke-width="2"/>
<path d="M282 70 L310 90 V342 L282 322Z" fill="{shade(c,-.25)}" stroke="{shade(c,-.3)}" stroke-width="2"/>
<rect x="118" y="70" width="164" height="30" fill="{a}"/>
{txt(200, 92, brand.upper()[:14], 17, on(a), 900, spacing=.5)}
{label_block(200, 142, name, brand, 140, 70, c, fg, 18 if len(brand) < 9 else 15)}
<ellipse cx="200" cy="268" rx="62" ry="30" fill="{shade(c,.7)}" stroke="{shade(c,-.2)}" stroke-width="3"/>
<ellipse cx="200" cy="262" rx="50" ry="20" fill="#f1d9a0"/>
<circle cx="180" cy="258" r="9" fill="#d89a3a"/><circle cx="204" cy="264" r="9" fill="#c4812a"/><circle cx="222" cy="256" r="8" fill="#e0a949"/>
'''


def _jar(c, a, brand, name="", v=0, **_):       # jam / coffee / peanut-butter jar
    return f'''
<rect x="132" y="62" width="136" height="44" rx="8" fill="{a}" stroke="{shade(a,-.4)}" stroke-width="2"/>
<path d="M126 106 H274 V310 Q274 330 254 330 H146 Q126 330 126 310Z" fill="{shade(c,.25)}" stroke="{shade(c,-.3)}" stroke-width="2"/>
<path d="M126 150 H274 V300 H126Z" fill="{c}" opacity=".35"/>
<rect x="136" y="148" width="128" height="140" rx="8" fill="#fffdf6"/>
<rect x="136" y="148" width="128" height="26" fill="{c}"/>
{txt(200, 167, brand.upper()[:12], 15, on(c), 900, spacing=.4)}
{name_block(200, 206, _flavour(name, brand), 112, c, 14)}
<path d="M142 120 V316" stroke="#fff" stroke-width="5" opacity=".3"/>
'''


def _ketchup(c, a, brand, name="", v=0, **_):   # squeeze bottle / sauce
    return f'''
<path d="M186 48 H214 L220 78 H180Z" fill="{a}" stroke="{shade(a,-.4)}" stroke-width="2"/>
<rect x="172" y="78" width="56" height="18" rx="4" fill="{shade(a,-.15)}"/>
<path d="M150 124 Q150 96 178 96 H222 Q250 96 250 124 V306 Q250 328 228 328 H172 Q150 328 150 306Z" fill="{c}" stroke="{shade(c,-.3)}" stroke-width="2"/>
<rect x="158" y="150" width="84" height="132" rx="10" fill="#fffdf6"/>
<circle cx="200" cy="182" r="18" fill="{c}"/><path d="M194 166 q6 -10 12 0" stroke="#2e7d32" stroke-width="4" fill="none"/>
{txt(200, 226, brand.upper()[:10], 15, c, 900, spacing=.3)}
{txt(200, 246, _flavour(name, brand)[:14].upper(), 10, "#555", 800)}
<path d="M164 128 V306" stroke="#fff" stroke-width="5" opacity=".25"/>
'''


def _oilpouch(c, a, brand, name="", v=0, **_):  # oil / ghee pouch
    return f'''
<path d="M118 66 H282 L296 322 H104Z" fill="{c}" stroke="{shade(c,-.3)}" stroke-width="2"/>
<path d="M118 66 H282 M116 80 H284 M108 312 H292" stroke="{shade(c,-.3)}" stroke-width="3" stroke-dasharray="4 3"/>
<path d="M200 112 Q166 158 200 188 Q234 158 200 112Z" fill="{a}" stroke="{shade(a,-.3)}" stroke-width="3"/>
<rect x="128" y="204" width="144" height="86" rx="10" fill="#fffdf6"/>
{label_block(200, 236, name, brand, 130, 80, "#fffdf6", c, 20 if len(brand) < 10 else 15)}
'''


def _juice(c, a, brand, name="", v=0, **_):     # tetra-pak juice carton with straw
    return f'''
<path d="M236 40 L246 40 L250 90" stroke="#e53935" stroke-width="6" fill="none" stroke-linecap="round"/>
<path d="M124 100 L166 62 H274 L232 100Z" fill="{shade(c,.3)}" stroke="{shade(c,-.3)}" stroke-width="2"/>
<rect x="124" y="100" width="108" height="228" fill="{c}" stroke="{shade(c,-.3)}" stroke-width="2"/>
<path d="M232 100 L274 62 V290 L232 328Z" fill="{shade(c,-.22)}" stroke="{shade(c,-.3)}" stroke-width="2"/>
<circle cx="178" cy="176" r="32" fill="{a}" stroke="{shade(a,-.3)}" stroke-width="3"/>
<path d="M178 146 q8 -12 18 -10" stroke="#2e7d32" stroke-width="5" fill="none"/>
{txt(178, 244, brand.upper()[:9], 19 if len(brand) < 8 else 15, on(c), 900, spacing=.3)}
{txt(178, 266, _flavour(name, brand)[:12].upper(), 10, on(c), 800)}
{txt(178, 296, "1 LITRE", 11, on(c), 700)}
'''


def _can(c, a, brand, name="", v=0, **_):       # aluminium can
    return f'''
<path d="M140 74 H260 L268 92 V312 L258 330 H142 L132 312 V92Z" fill="{c}" stroke="{shade(c,-.35)}" stroke-width="2"/>
<ellipse cx="200" cy="74" rx="60" ry="10" fill="#c9ced6" stroke="#8d949e" stroke-width="2"/>
<ellipse cx="200" cy="72" rx="26" ry="5" fill="#9aa1ab"/>
<path d="M132 150 H268 M132 258 H268" stroke="{a}" stroke-width="8"/>
{txt(200, 214, brand.upper()[:10], 26 if len(brand) < 8 else 19, on(c), 900, spacing=.5)}
{txt(200, 238, _flavour(name, brand)[:14].upper(), 11, on(c), 800)}
<path d="M148 100 V300" stroke="#fff" stroke-width="7" opacity=".28"/>
'''


def _tin(c, a, brand, name="", v=0, **_):       # health-drink jar / tin
    return f'''
<rect x="116" y="70" width="168" height="40" rx="10" fill="{a}" stroke="{shade(a,-.4)}" stroke-width="2"/>
<path d="M122 110 H278 V312 Q278 330 260 330 H140 Q122 330 122 312Z" fill="{c}" stroke="{shade(c,-.3)}" stroke-width="2"/>
<ellipse cx="200" cy="168" rx="52" ry="26" fill="{a}" opacity=".95"/>
{txt(200, 175, brand.upper()[:10], 17 if len(brand) < 9 else 14, on(a), 900, spacing=.2)}
<rect x="136" y="214" width="128" height="92" rx="8" fill="#fffdf6"/>
{name_block(200, 240, _flavour(name, brand), 116, c, 14)}
<path d="M132 124 V316" stroke="#fff" stroke-width="6" opacity=".25"/>
'''


def _spice(c, a, brand, name="", v=0, **_):     # masala box
    return f'''
<rect x="124" y="82" width="152" height="244" rx="8" fill="{c}" stroke="{shade(c,-.3)}" stroke-width="2"/>
<rect x="124" y="82" width="152" height="34" fill="{a}"/>
{txt(200, 106, brand.upper()[:12], 18, on(a), 900, spacing=.5)}
<path d="M148 218 Q200 150 252 218Z" fill="{a}" opacity=".9"/>
<circle cx="172" cy="206" r="5" fill="{shade(a,-.3)}"/><circle cx="214" cy="198" r="5" fill="{shade(a,-.3)}"/><circle cx="236" cy="212" r="5" fill="{shade(a,-.3)}"/>
<rect x="136" y="236" width="128" height="70" rx="8" fill="#fffdf6"/>
{name_block(200, 260, _flavour(name, brand), 116, c, 13)}
'''


def _tube(c, a, brand, name="", v=0, **_):      # Pringles-style tube
    return f'''
<ellipse cx="200" cy="70" rx="58" ry="12" fill="{a}" stroke="{shade(a,-.4)}" stroke-width="2"/>
<path d="M142 70 V318 Q200 340 258 318 V70" fill="{c}" stroke="{shade(c,-.3)}" stroke-width="2"/>
<ellipse cx="200" cy="70" rx="58" ry="12" fill="{a}" opacity=".9"/>
<rect x="142" y="130" width="116" height="110" fill="{a}" opacity=".95"/>
<circle cx="184" cy="170" r="18" fill="#f6c453" stroke="#e0a22c" stroke-width="3"/><circle cx="220" cy="198" r="16" fill="#f2b93e" stroke="#e0a22c" stroke-width="3"/>
{txt(200, 114, brand.upper()[:10], 22, on(c), 900, spacing=.4)}
{txt(200, 264, _flavour(name, brand)[:14].upper(), 11, on(c), 800)}
<path d="M154 92 V310" stroke="#fff" stroke-width="6" opacity=".25"/>
'''


def _pasta(c, a, brand, name="", v=0, **_):     # window pack with pasta
    return f'''
<path d="M110 68 H290 L300 322 H100Z" fill="{c}" stroke="{shade(c,-.3)}" stroke-width="2"/>
<rect x="110" y="68" width="180" height="18" fill="{shade(c,-.2)}"/>
{txt(200, 118, brand.upper()[:12], 26 if len(brand) < 9 else 20, on(c), 900, spacing=.5)}
<rect x="130" y="144" width="140" height="120" rx="14" fill="#fff6d9" stroke="{shade(c,-.3)}" stroke-width="2"/>
<path d="M148 176 q12 -20 24 0 t24 0 t24 0 M148 204 q12 -20 24 0 t24 0 t24 0 M148 232 q12 -20 24 0 t24 0 t24 0" fill="none" stroke="#e0a93a" stroke-width="7" stroke-linecap="round"/>
{txt(200, 296, _flavour(name, brand)[:16].upper(), 11, on(c), 800)}
'''


DRAWERS = {
    "sneaker": _sneaker, "clog": _clog, "slide": _slide, "tee": _tee,
    "polo": lambda *a, **k: _tee(*a, polo=True, **k), "shirt": _shirt,
    "jeans": _jeans, "pants": _pants, "hoodie": _hoodie,
    "zip hoodie": lambda *a, **k: _hoodie(*a, zip_=True, **k),
    "jacket": _jacket, "denim jacket": lambda *a, **k: _jacket(*a, denim=True, **k),
    "shorts": _shorts, "backpack": _backpack, "rice": _bag, "atta": _bag,
    "dal": _pouch, "milk": _carton, "salt": _salt, "noodles": _noodles,
    "tea": _tea, "hair oil": _oil, "chips": _chips, "drink": _bottle,
    "perfume": _perfume, "mouse": _mouse, "headphones": _headphones,
    "speaker": _speaker, "watch": _watch,
    "biscuit": _biscuit, "chocolate": _choc, "cereal": _cereal, "jar": _jar,
    "sauce": _ketchup, "oil": _oilpouch, "juice": _juice, "can": _can,
    "tin": _tin, "spice": _spice, "tube": _tube, "pasta": _pasta,
    "sugar": _salt,
}

# pack colours: (main, accent) for products whose real-world packaging is iconic
PACK_COLORS = {
    "Fortune": ("#f39200", "#fff3d1"), "India Gate": ("#7b1e1e", "#e8c15a"),
    "Aashirvaad": ("#b5121b", "#ffd45c"), "Tata Sampann": ("#2e7d32", "#f1c40f"),
    "Amul": ("#0a5da8", "#e63946"), "Tata": ("#1f4e9c", "#e11b22"),
    "Maggi": ("#e2231a", "#ffd400"), "Tata Tea": ("#8e1b1b", "#e8b84a"),
    "Parachute": ("#0057b8", "#7ed0f7"), "Dabur": ("#00843d", "#d8f0c8"),
    "Indulekha": ("#2e7d32", "#a5d6a7"), "Lay's": ("#ffc400", "#d62828"),
    "Kurkure": ("#e65100", "#ffb74d"), "Bingo!": ("#0b3d91", "#e53935"),
    "Coca-Cola": ("#e61a27", "#9c0f18"), "Sprite": ("#00a651", "#c6f0d2"),
    "Thums Up": ("#2a2a2a", "#e61a27"), "Skybags": ("#e91e63", "#fce4ec"),
    "Logitech": ("#2b2f36", "#00b8fc"), "boAt": ("#1a1a1a", "#e4002b"),
    "JBL": ("#2a2a2a", "#ff6a00"),
    "Parle": ("#f2a900", "#d62828"), "Britannia": ("#d71920", "#ffd23f"), "Oreo": ("#1c3f94", "#ffffff"),
    "Sunfeast": ("#e31e24", "#ffcc00"), "Unibic": ("#6a1b9a", "#ffd23f"), "Cadbury": ("#4b1d7a", "#ffd34e"),
    "Nestlé": ("#c8102e", "#ffffff"), "Snickers": ("#7a3b1e", "#1c3f94"), "Bournville": ("#3b1d5e", "#c9a227"),
    "Haldiram's": ("#c8102e", "#ffd23f"), "Pringles": ("#d8232a", "#ffe066"), "Doritos": ("#d62828", "#ff8c1a"),
    "Uncle Chips": ("#2e4aa0", "#ffd23f"), "Act II": ("#e53935", "#ffd23f"), "Too Yumm": ("#2e7d32", "#ffd23f"),
    "Top Ramen": ("#d62828", "#ffd23f"), "Knorr": ("#2e7d32", "#ffd23f"), "Kissan": ("#d62828", "#2e7d32"),
    "Sundrop": ("#f39200", "#7b4a2a"), "Kellogg's": ("#e2231a", "#ffd23f"), "Quaker": ("#c8102e", "#f4d03f"),
    "Saffola": ("#c8102e", "#f7b500"), "Madhur": ("#1565c0", "#ffffff"), "MDH": ("#c8102e", "#ffd23f"),
    "Everest": ("#d62828", "#ffd23f"), "Daawat": ("#c2185b", "#ffd23f"), "Pepsi": ("#0b3d91", "#e61a27"),
    "Fanta": ("#f57c00", "#ffd23f"), "Limca": ("#7cb342", "#fff176"), "Mountain Dew": ("#7cb342", "#e61a27"),
    "Red Bull": ("#1f3b73", "#d62828"), "Frooti": ("#f9a825", "#2e7d32"), "Maaza": ("#f9a825", "#e65100"),
    "Real": ("#c8102e", "#ffd23f"), "Nescafé": ("#8b1a1a", "#ffffff"), "Bru": ("#5d3a1a", "#d62828"),
    "Brooke Bond": ("#c8102e", "#ffd23f"), "Tetley": ("#2e7d32", "#fff176"), "Horlicks": ("#1565c0", "#ffd23f"),
    "Bournvita": ("#7b1e1e", "#f5c542"), "Complan": ("#d62828", "#ffd23f"), "Boost": ("#0b3d91", "#ffd23f"),
}


FOOD_KINDS = {"rice", "atta", "dal", "milk", "salt", "noodles", "tea", "hair oil", "chips", "drink",
              "backpack", "mouse", "headphones", "speaker", "biscuit", "chocolate", "cereal", "jar",
              "sauce", "oil", "juice", "can", "tin", "spice", "tube", "pasta", "sugar"}


def render_svg(*, name: str, brand: str, kind: str, color_text: str = "", category: str = "") -> str:
    import zlib
    v = zlib.crc32(name.encode("utf-8"))          # per-product number -> every product differs
    brand_c = BRAND_COLORS.get(brand) or (PACK_COLORS.get(brand) or ("#555555",))[0]
    if color_text.startswith("#"):                # explicit flavour colour for packaged foods
        main = color_text
        acc = (PACK_COLORS.get(brand) or (None, "#ffd23f"))[1]
        if acc == main:
            acc = shade(main, -.35)
    elif brand in PACK_COLORS and kind in FOOD_KINDS:
        main, acc = PACK_COLORS[brand]
    else:
        main = color_from_text(color_text, brand_c)
        acc = accent_from_text(color_text, main)
        if kind in {"perfume"}:
            main, acc = BRAND_COLORS.get(brand, "#555"), "#2b2b2b"
    if kind == "watch":
        main, acc = "#caa24a", "#3a2a1a"
    draw = DRAWERS.get(kind, _bag)
    art = draw(main, acc, brand, name=name, v=v)

    bg1 = shade(brand_c if brand_c not in ("#111111", "#1b1b1b") else "#4a5568", 0.9)
    bg2 = shade(main, 0.82) if luma(main) < 0.9 else "#eceff4"
    badge_w = max(66, min(210, 18 + len(brand) * 12))
    badge_fg = on(brand_c)
    # name ribbon at the bottom: guarantees two different products never look identical
    rib = wrap(name, 34, 2)
    rib_svg = "".join(
        f'<text x="200" y="{371 + k * 15}" font-family="Arial,Helvetica,sans-serif" font-size="12.5" '
        f'font-weight="700" fill="#2b2f3a" text-anchor="middle">{escape(t)}</text>'
        for k, t in enumerate(rib)
    )
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 400" role="img" aria-label="{escape(name)}">
<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{bg1}"/><stop offset="1" stop-color="{bg2}"/></linearGradient></defs>
<rect width="400" height="400" fill="url(#g)"/>
<ellipse cx="200" cy="338" rx="118" ry="12" fill="#000" opacity=".12"/>
<g transform="translate(0 -6)">{art}</g>
<rect x="0" y="352" width="400" height="48" fill="#ffffff" opacity=".82"/>
{rib_svg}
<rect x="14" y="14" width="{badge_w}" height="30" rx="15" fill="{brand_c}"/>
<text x="{14 + badge_w/2}" y="34" font-family="Arial,Helvetica,sans-serif" font-size="13" font-weight="800" fill="{badge_fg}" text-anchor="middle" letter-spacing=".4">{escape(brand.upper())}</text>
</svg>'''
