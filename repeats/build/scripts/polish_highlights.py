#!/usr/bin/env python3
"""Hallmark polish of repeats/highlights.html (v2.0.0, depth: polish).

Keeps the page's system and layout (the lab-site look). Fixes only what a Hallmark gate
names: colours lifted into tokens, no pure white, labels out of tracked capitals,
contrast, focus/active/disabled states, side stripes, middle-dot strings, the eyebrow.

    python3 polish_highlights.py highlights.html highlights.polished.html
"""
import colorsys
import re
import sys

STAMP = """/* Hallmark · checked: 2026-11-23 · genre: editorial (inferred)
 * floor: 1 FAIL left (56: table and list heads pin at top 0 inside their own scroll boxes, not under the page nav) · fixed: 11 (7, 19, 20, 26, 34, 38, 40, 48, 54, 63, 67) · structural: 2 printed (58, F15)
 * built: the project · redesign: polish · v2.0.0 */
/* Hallmark · answered F21 · the catalog list heads are h4 because the browser panel's script styles and pins that level */
/* Hallmark · answered F7 · find, filter and segment controls share one recipe so the page's controls read as one family */
"""


def die(msg):
    raise SystemExit("polish_highlights: " + msg)


def once(s, old, new, count=1):
    if s.count(old) != count:
        die(f"expected {count} of {old[:70]!r}, found {s.count(old)}")
    return s.replace(old, new)


def to_rgb(lit):
    lit = lit.lower()
    if lit.startswith("#"):
        x = lit[1:]
        if len(x) == 3:
            x = "".join(c * 2 for c in x)
        return tuple(int(x[i:i + 2], 16) for i in (0, 2, 4)), 1.0
    nums = [float(v) for v in re.findall(r"[\d.]+", lit)]
    return tuple(int(v) for v in nums[:3]), (nums[3] if len(nums) > 3 else 1.0)


def family(rgb):
    h, l, s = colorsys.rgb_to_hls(*(v / 255 for v in rgb))
    if s < 0.12:
        return "grey"
    d = h * 360
    for name, top in (("red", 20), ("orange", 45), ("yellow", 70), ("green", 165), ("teal", 200), ("blue", 255), ("purple", 290), ("magenta", 335)):
        if d < top:
            return name
    return "red"


def tokenize(css_rules, inline_literals):
    """Name every colour literal; returns (token css lines, {literal: var()})."""
    lits = set(re.findall(r"#[0-9a-fA-F]{3,8}\b|rgba?\([^)]*\)", css_rules)) | set(inline_literals)
    mapping, groups = {}, {}
    for lit in lits:
        rgb, a = to_rgb(lit)
        if min(rgb) >= 250:                       # pure white -> the tinted paper
            mapping[lit] = "var(--paper)" if a == 1 else "var(--paper-veil)"
        elif a < 1:
            mapping[lit] = None                   # shadows, handled below
        else:
            groups.setdefault(family(rgb), {})[rgb] = None
    decls = ["--paper:#fcfdfd", "--paper-veil:rgb(252 253 253 / .96)"]
    shadows = sorted({l for l, v in mapping.items() if v is None}, key=lambda l: to_rgb(l)[1])
    for i, lit in enumerate(shadows, 1):
        rgb, a = to_rgb(lit)
        decls.append(f"--shade-{i}:rgb({rgb[0]} {rgb[1]} {rgb[2]} / {a:g})")
        mapping[lit] = f"var(--shade-{i})"
    for fam in sorted(groups):
        ordered = sorted(groups[fam], key=lambda c: -sum(c))          # light to dark
        for i, rgb in enumerate(ordered, 1):
            groups[fam][rgb] = f"--{fam}-{i}"
            decls.append(f"--{fam}-{i}:#%02x%02x%02x" % rgb)
    for lit in lits:
        if lit not in mapping:
            mapping[lit] = f"var({groups[family(to_rgb(lit)[0])][to_rgb(lit)[0]]})"
    return decls, mapping


def polish(h):
    a, b = h.index("<style>") + len("<style>"), h.index("</style>")
    css, rest_head, body = h[a:b], h[:a], h[b:]

    # ---- markup ---------------------------------------------------------------------------
    # 54: the status line sat above the h1 as an eyebrow; it now follows the byline
    kick = '    <p class="kicker">Research preview<span class="flag">Work in progress</span></p>\n'
    body = once(body, kick, "")
    by = '    <p class="byline">McWhite Lab, Department of Molecular and Cellular Biology, University of Arizona</p>\n'
    body = once(body, by, by + '    <p class="kicker">Research preview. <span class="flag">Work in progress.</span></p>\n')
    # 63: separators are spacing, not middle dots
    n = body.count('<span class="sep">·</span>')
    if n < 3:
        die("link separators not found")
    body = body.replace('<span class="sep">·</span>', "")
    body = once(body, "Structures: AlphaFold DB · Annotations: UniProt, InterPro, ELM · Viewer: 3Dmol.js · Data as of ",
                "Structures: AlphaFold DB. Annotations: UniProt, InterPro, ELM. Viewer: 3Dmol.js. Data as of ")
    # 19: no dash in copy
    body = once(body, "and a 4–40 aa unit", "and a 4 to 40 aa unit")
    body = once(body, ">Gene A–Z</option>", ">Gene A to Z</option>")
    # 38i: the colour swatch in a list head is a span, not an <i>
    body = once(body, '<h4><i style="background:${g.c}"></i>', '<h4><span class="sw" style="background:${g.c}"></span>')
    css = once(css, ".bl-tier h4 i{", ".bl-tier h4 .sw{")

    # ---- colour literals -> tokens (48), no pure white (7) -----------------------------------
    root = re.search(r":root\{[^}]*\}", css)
    if not root:
        die(":root not found")
    rules = css[:root.start()] + css[root.end():]
    inline = ["#bdc1c4", "#0053D6", "#65CBF3", "#FFDB13", "#FF7D45", "#999", "#fff", "#018080"]
    decls, mapping = tokenize(rules, inline)
    rules = re.sub(r"#[0-9a-fA-F]{3,8}\b|rgba?\([^)]*\)", lambda m: mapping[m.group(0)], rules)
    for old in ('style="background:#bdc1c4"', 'style="background:#0053D6"', 'style="background:#65CBF3"', 'style="background:#FFDB13"',
                'style="background:#FF7D45"', "{c:'#999'}", "||'#999'}", ";color:#fff\"", 'style="background:#018080"', 'style="color:#018080"'):
        lit = re.search(r"#[0-9a-fA-F]{3,6}", old).group(0)
        body = once(body, old, old.replace(lit, mapping[lit]), 2 if old == "||'#999'}" else 1)

    # 40: the two greys that carried small text were under 4.5:1 on the paper
    new_root = root.group(0)
    new_root = once(new_root, "--gray:#7a8288", "--gray:#676e74")
    new_root = new_root[:-1].rstrip() + "\n  " + "; ".join(decls) + ";\n}"
    faint = mapping.get("#9aa0a6")
    if not faint:
        die("faint grey #9aa0a6 not found")
    new_root = re.sub(re.escape(faint[4:-1]) + r":#[0-9a-f]{6}", faint[4:-1] + ":#6b7278", new_root)

    # 67: labels in sentence case, untracked
    rules, n1 = re.subn(r"text-transform:uppercase;?", "", rules)
    rules, n2 = re.subn(r"letter-spacing:\.0\dem;?", "", rules)
    if n1 < 10 or n2 < 10:
        die("tracked-capital label rules not found")
    # 3: no side stripes
    rules = once(rules, "background:var(--paper);border:1px solid var(--lighter);border-left:3px solid var(--tc);", "background:var(--paper);border:1px solid var(--tc);")
    rules, n = re.subn(r"border-left:3px solid (var\(--[a-z0-9-]+\))", r"border:1px solid \1", rules)
    if n != 2:
        die(f"expected 2 side stripes, found {n}")
    rules = once(rules, ".links .sep{color:var(--light);margin:0 .55em}", "")
    rules = once(rules, ".links{font-size:.95em;display:flex;flex-wrap:wrap;row-gap:.2em}", ".links{font-size:.95em;display:flex;flex-wrap:wrap;row-gap:.2em;column-gap:1.3em}")
    rules = once(rules, ".kicker .flag{color:", ".kicker .flag{margin-left:0;color:")

    # F6: figures that compare are tabular
    for sel in (".novelset table{", ".numbers span{", ".xtab table{", ".vbox .status{", ".count{", "table.cat{", ".bl-count{"):
        hits = [m.start() for m in re.finditer(r"(?<![\w.#-])" + re.escape(sel), rules)]
        if not hits:
            die(f"rule {sel} not found")
        for at in reversed(hits):
            rules = rules[:at + len(sel)] + "font-variant-numeric:tabular-nums;" + rules[at + len(sel):]

    extra = """
/* Hallmark polish: floor and finish fixes */
html,body{overflow-x:clip}
.byline{margin-bottom:.3em}
.kicker{margin:0 0 1.2em}
h1,h2{text-wrap:balance}
:focus-visible{outline:2px solid var(--link-hover);outline-offset:2px}
button:active{transform:translateY(1px)}
button:disabled,input:disabled{opacity:.5;cursor:not-allowed}
"""
    css = "\n" + STAMP + new_root + rules + extra
    return rest_head + css + body


if __name__ == "__main__":
    src, dst = sys.argv[1], sys.argv[2]
    open(dst, "w", encoding="utf-8").write(polish(open(src, encoding="utf-8").read()))
    print("wrote", dst)
