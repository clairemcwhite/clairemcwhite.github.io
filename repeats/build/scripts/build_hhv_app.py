#!/usr/bin/env python3
"""Build herpesviruses.html: the four human-herpesvirus runs in one viewer.

Same read-only viewer as the per-organism pages, but the selector that holds
model runs there holds the four viruses here (HSV-1, EBV, HCMV, KSHV), and each
repeat array carries the cross-virus conservation call from
results/hhv_conservation/hhv_repeat_conservation.tsv.

    python3 scripts/build_hhv_app.py
"""
import csv
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_species_app as B  # noqa: E402
from viewer_theme import restyle  # noqa: E402

PAGE = "herpesviruses"
VIRUSES = [
    ("hhv1", "HSV-1 (HHV-1)"),
    ("hhv4_ebv", "EBV (HHV-4)"),
    ("hhv5_cmv", "HCMV (HHV-5)"),
    ("hhv8_kshv", "KSHV (HHV-8)"),
]
CONS_TSV = "results/hhv_conservation/hhv_repeat_conservation.tsv"
TSV_VIRUS = {"hhv1": "hhv1", "hhv4_ebv": "ebv", "hhv5_cmv": "hcmv", "hhv8_kshv": "kshv"}

CLS = {
    "CONSERVED_DEEP": ("Conserved beyond the genus", "deep"),
    "CONSERVED_GENUS": ("Conserved in the genus", "genus"),
    "LINEAGE_SPECIFIC": ("Not found in relatives", "lineage"),
    "NO_ORTHOLOG": ("No ortholog to check", "none"),
}
COMPARATORS = {
    "hhv1": "Genus (Simplexvirus): HSV-2, chimpanzee herpesvirus, B virus, SA8. Subfamily (Alphaherpesvirinae): VZV, BoHV-1.",
    "hhv4_ebv": "Genus (Lymphocryptovirus): rhesus LCV, marmoset LCV. Subfamily (Gammaherpesvirinae): KSHV.",
    "hhv5_cmv": "Genus (Cytomegalovirus): chimpanzee CMV, rhesus CMV, owl monkey CMV, squirrel monkey CMV. Subfamily (Betaherpesvirinae): HHV-6B, HHV-7.",
    "hhv8_kshv": "Genus (Rhadinovirus): rhesus rhadinovirus. Subfamily (Gammaherpesvirinae): herpesvirus saimiri, MHV-68, EBV.",
}
METHOD_NOTE = (
    "Each repeat-bearing protein was matched to its reciprocal best hit in the reference proteome of every "
    "comparator virus, with low-complexity masking so that compositional bias alone cannot pair two proteins. "
    "The repeat region was then transferred onto the ortholog by alignment and scanned twice: once for the "
    "consensus pattern, allowing a fifth of the specified positions to mismatch, and once for the ortholog's own "
    "residues at the positions of the query copies, scored by BLOSUM62. Each scan is compared with shuffles of "
    "the same window, so an array counts as retained only when it is both present and more frequent than "
    "composition alone would give."
)


def load_conservation():
    """(virus, accession, consensus) -> record for the page."""
    out = {}
    with open(CONS_TSV, encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            comps = []
            for part in (r["comparators"] or "").split(" | "):
                part = part.strip()
                if not part:
                    continue
                name, rest = part.split("=", 1)
                ident, rest = rest.split(":", 1)
                acc, _, gn = ident.partition("/")
                def num(tag, blob=rest):
                    seg = [p for p in blob.split(";") if p.startswith(tag)]
                    if not seg:
                        return None
                    body = seg[0][len(tag):]
                    n, _, exp = body.partition("(exp")
                    return (n, exp.rstrip(")"))
                cons = num("cons") or ("0", "0")
                unit = num("unit") or ("0", "0")
                pid = (num("pid") or ("", ""))[0]
                comps.append({
                    "name": name, "acc": acc, "gn": gn,
                    "cons": int(cons[0]), "consExp": float(cons[1]),
                    "unit": int(unit[0]), "unitExp": float(unit[1]),
                    "pid": None if pid in ("null", "") else float(pid),
                    "keep": part.endswith(";REPEAT"),
                })
            label, tone = CLS[r["conservation_class"]]
            out[(r["virus"], r["accession"], r["consensus"])] = {
                "cls": r["conservation_class"], "label": label, "tone": tone,
                "genus": [int(r["genus_with_repeat"]), int(r["genus_orthologs"])],
                "sub": [int(r["subfamily_with_repeat"]), int(r["subfamily_orthologs"])],
                "comps": comps,
            }
    return out


BADGE = """              <span class="attr-badge cons-badge cons-${rep._cons ? rep._cons.tone : 'na'}" title="${rep._cons ? escapeHtml(rep._cons.label) : 'Not checked'}">${rep._cons ? escapeHtml(rep._cons.label) : 'Conservation not checked'}</span>
"""

CONS_BLOCK = """            ${rep._cons ? `
              <div class="cons-box">
                <div class="cons-head">
                  <span class="cons-dot cons-${rep._cons.tone}"></span>
                  <strong>${escapeHtml(rep._cons.label)}</strong>
                  <span class="cons-counts">${rep._cons.genus[0]} of ${rep._cons.genus[1]} in the genus${rep._cons.sub[1] ? ` · ${rep._cons.sub[0]} of ${rep._cons.sub[1]} further out` : ''}</span>
                </div>
                ${rep._cons.comps.length ? `
                <table class="cons-table">
                  <thead><tr><th>Virus</th><th>Ortholog</th><th>Identity</th><th>Consensus copies</th><th>Unit copies</th><th>Array</th></tr></thead>
                  <tbody>
                    ${rep._cons.comps.map(c => `
                      <tr>
                        <td>${escapeHtml(c.name)}</td>
                        <td><a href="https://www.uniprot.org/uniprotkb/${escapeHtml(c.acc)}" target="_blank" rel="noopener">${escapeHtml(c.gn || c.acc)}</a></td>
                        <td>${c.pid === null ? '&mdash;' : Math.round(c.pid * 100) + '%'}</td>
                        <td>${c.cons} <span class="cons-exp">(${c.consExp} by chance)</span></td>
                        <td>${c.unit} <span class="cons-exp">(${c.unitExp} by chance)</span></td>
                        <td>${c.keep ? '<span class="cons-yes">retained</span>' : '<span class="cons-no">no</span>'}</td>
                      </tr>`).join('')}
                  </tbody>
                </table>` : '<div class="cons-empty">No ortholog in the comparator proteomes passed the reciprocal best-hit check, so this array could not be tested.</div>'}
              </div>
            ` : ''}

"""

CONS_CSS = """
    .cons-badge { border-color: transparent; }
    .cons-badge.cons-deep { background: rgba(22,122,80,.14); color: #11624a; }
    .cons-badge.cons-genus { background: rgba(43,108,176,.14); color: #1f5380; }
    .cons-badge.cons-lineage { background: rgba(176,96,20,.14); color: #8a5010; }
    .cons-badge.cons-none, .cons-badge.cons-na { background: rgba(120,120,120,.12); color: var(--text-muted); }
    .cons-box { border: 1px solid var(--border); border-radius: 8px; padding: 12px 14px; margin: 12px 0 4px; background: var(--surface-2, rgba(127,127,127,.05)); }
    .cons-head { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; font-size: 13px; margin-bottom: 8px; }
    .cons-counts { color: var(--text-muted); font-size: 12px; }
    .cons-dot { width: 9px; height: 9px; border-radius: 50%; display: inline-block; }
    .cons-dot.cons-deep { background: #167a50; } .cons-dot.cons-genus { background: #2b6cb0; }
    .cons-dot.cons-lineage { background: #b06014; } .cons-dot.cons-none { background: #9aa0a6; }
    .cons-table { width: 100%; border-collapse: collapse; font-size: 12px; }
    .cons-table th { text-align: left; font-weight: 600; color: var(--text-muted); padding: 4px 8px 4px 0; border-bottom: 1px solid var(--border); }
    .cons-table td { padding: 4px 8px 4px 0; border-bottom: 1px solid var(--border); vertical-align: top; }
    .cons-exp { color: var(--text-muted); }
    .cons-yes { color: #167a50; font-weight: 600; }
    .cons-no { color: var(--text-muted); }
    .cons-empty { font-size: 12px; color: var(--text-muted); }
"""


# --- conservation filter in the protein list -------------------------------
FILTER_PILLS = ("""          <button class="filter-pill" data-filter="cons" data-val="conserved" title="Proteins with a repeat array found in at least one related herpesvirus">Conserved</button>\n"""
                """          <button class="filter-pill" data-filter="cons" data-val="lineage" title="Proteins whose repeat arrays were not found in any related herpesvirus checked">Not in relatives</button>\n""")
FILTER_STATE = "        cons: 'all',\n"
FILTER_PRED = """        if (state.filters.cons !== 'all') {
          const reps = rec.repeats || [];
          const kept = reps.some(r => r._cons && (r._cons.cls === 'CONSERVED_DEEP' || r._cons.cls === 'CONSERVED_GENUS'));
          if (state.filters.cons === 'conserved' && !kept) return false;
          if (state.filters.cons === 'lineage' && (kept || !reps.length)) return false;
        }

"""


def main():
    out_dir = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else B.OUT_DIR  # resolve before chdir
    os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    cons = load_conservation()
    B.SPECIES_SHORT[PAGE] = "Herpesviruses"
    # same organism nav as the other viewers (human and yeast first, as published)
    others = sorted(d for d in os.listdir("data/datasets") if d in B.SPECIES_SHORT and d not in ("human", "yeast") and B.find_runs(d))
    siblings = ["human", "yeast"] + others + [PAGE]

    datasets, sequences, keys = [], {}, {}
    matched = total = 0
    for dataset, label in VIRUSES:
        key = B.load_key(dataset)
        seqs, problems = B.load_full_length_sequences(dataset, key)
        with open(f"results/{dataset}/verified_unblinded.json", encoding="utf-8") as f:
            data = json.load(f)
        reduced = any(k.get("segs") for k in key.values())
        for rec in data:
            sid = rec["seq_id"]
            new = f"{dataset}:{sid}"
            rec["seq_id"] = new
            if sid in seqs:
                sequences[new] = seqs[sid]
            if sid in key:
                keys[new] = key[sid]
            if reduced and rec.get("repeats"):
                rec["repeats"] = [r for r in rec["repeats"] if r.get("sequence_context") != B.DROP_CONTEXT_REDUCED]
                rec["has_repeat"] = bool(rec["repeats"])
            acc = (rec.get("uniprot") or {}).get("accession", "")
            for rep in rec.get("repeats") or []:
                total += 1
                c = cons.get((TSV_VIRUS[dataset], acc, rep.get("consensus", "")))
                if c:
                    rep["_cons"] = c
                    matched += 1
        datasets.append({"id": dataset, "label": label, "data": data})
        if problems:
            print(f"  WARNING {dataset}: {len(problems)} sequences did not match their segment map")

    html = B.patch_template(PAGE, "Human herpesviruses", n_runs=1, siblings=siblings, reduced=True)
    # four viruses in the run selector, and no model-comparison button
    html = html.replace('<body class="single-run">', "<body>", 1)
    html = html.replace('<label for="datasetSelect">Model:</label>', '<label for="datasetSelect">Virus:</label>', 1)
    # filter the protein list by conservation
    old_pill = '          <button class="filter-pill" data-filter="context" data-val="disordered_like">Disordered</button>\n'
    assert html.count(old_pill) == 1, "context pill not found"
    html = html.replace(old_pill, old_pill + FILTER_PILLS)
    old_state = "        context: 'all',\n"
    assert html.count(old_state) == 1
    html = html.replace(old_state, old_state + FILTER_STATE)
    old_pred = "        if (state.filters.hideKnown && cur.novelty === 'known') {\n"
    assert html.count(old_pred) == 1
    html = html.replace(old_pred, FILTER_PRED + old_pred)
    old_toggle = "          if (filterType === 'context' && state.filters.context === val) {\n"
    assert html.count(old_toggle) == 1
    html = html.replace(old_toggle, "          if ((filterType === 'context' || filterType === 'cons') && state.filters[filterType] === val) {\n")
    html = html.replace("            state.filters.context = 'all';\n", "            state.filters[filterType] = 'all';\n", 1)
    # conservation badge + per-comparator table on every repeat array card
    old_badge = '              <span class="attr-badge">${numCopies} copies</span>\n'
    assert html.count(old_badge) == 1
    html = html.replace(old_badge, old_badge + BADGE)
    old_body = '          <div class="repeat-body-content">\n'
    assert html.count(old_body) == 1
    html = html.replace(old_body, old_body + CONS_BLOCK)
    # methods note next to the scope note in the header
    note = (f"Conservation: {METHOD_NOTE} " + " ".join(f"{lab} — {COMPARATORS[d]}" for d, lab in VIRUSES)).replace('"', "&quot;")
    old_scope = '<div class="metric-item scope-note"'
    assert html.count(old_scope) == 1
    html = html.replace(old_scope, f'''<div class="metric-item scope-note" style="cursor: help;" title="{note}">
      <span class="metric-label">Repeat arrays checked against related herpesviruses <span aria-hidden="true">(?)</span></span>
    </div>

    <div class="metric-item scope-note"''')
    html = B.wording(restyle(html)).replace("'family' : 'families'", "'array' : 'arrays'")
    html = html.replace("</style>", CONS_CSS + "\n</style>", 1)

    bundle = {"datasets": datasets, "sequences": sequences, "uniprot_keys": keys}
    html = html.replace("__BUNDLE_JSON__", json.dumps(bundle))
    out = os.path.join(out_dir, f"{PAGE}.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"{out}: {len(html) / 1e6:.1f} MB")
    for d in datasets:
        n_pos = sum(bool(r.get("repeats")) for r in d["data"])
        n_arr = sum(len(r.get("repeats") or []) for r in d["data"])
        print(f"  {d['label']}: {len(d['data'])} screened, {n_pos} with repeats, {n_arr} arrays")
    print(f"  conservation attached to {matched}/{total} arrays")


if __name__ == "__main__":
    main()
