"""Move a viewer page's embedded data into separate script files.

Cloudflare Pages (mcwhitelab.org) refuses any single file over 25 MiB, so a
viewer whose EMBEDDED_BUNDLE is too large is rewritten to load the bundle from
<name>_data/partN.js files (each well under the limit) via plain <script src>,
which also works when the page is opened straight from disk.

    python3 scripts/split_bundle.py path/to/human.html [--chunk-mb 12]
"""
import argparse, json, os, re, shutil

MARK = "const EMBEDDED_BUNDLE = "


def split(path, chunk_mb=12.0):
    with open(path, encoding="utf-8") as f:
        html = f.read()
    i = html.find(MARK)
    if i < 0:
        print(f"{path}: no embedded bundle (already split?)")
        return
    j = i + len(MARK)
    _, end = json.JSONDecoder().raw_decode(html, j)
    text = html[j:end]
    base = os.path.splitext(os.path.basename(path))[0]
    d = os.path.join(os.path.dirname(path) or ".", f"{base}_data")
    if os.path.isdir(d):
        for fn in os.listdir(d):
            if re.fullmatch(r"part\d+\.js", fn):
                os.replace(os.path.join(d, fn), os.path.join(d, fn + ".old"))
    os.makedirs(d, exist_ok=True)
    n = max(1, int(chunk_mb * 1e6))
    parts = [text[k:k + n] for k in range(0, len(text), n)]
    tags = []
    for k, p in enumerate(parts, 1):
        fn = f"part{k}.js"
        with open(os.path.join(d, fn), "w", encoding="utf-8") as f:
            f.write("(window.__RB=window.__RB||[]).push(" + json.dumps(p) + ");\n")
        tags.append(f'<script src="{base}_data/{fn}"></script>')
    html = html[:i] + "const EMBEDDED_BUNDLE = JSON.parse(window.__RB.join(''));" + html[end:]
    s = html.rfind("<script", 0, i)
    html = html[:s] + "\n".join(tags) + "\n" + html[s:]
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    sizes = [os.path.getsize(os.path.join(d, f"part{k}.js")) / 1e6 for k in range(1, len(parts) + 1)]
    print(f"{path}: {os.path.getsize(path) / 1e6:.2f} MB page + {len(parts)} data files "
          f"({', '.join(f'{x:.1f}' for x in sizes)} MB) in {base}_data/")


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("paths", nargs="+")
    a.add_argument("--chunk-mb", type=float, default=12.0)
    x = a.parse_args()
    for p in x.paths:
        split(p, x.chunk_mb)
