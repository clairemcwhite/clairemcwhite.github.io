"""Cross-species line for the organism viewers: in which other species' eggNOG orthologs a repeat array is found.

Reads data/orthologs/eggnog/repeat_cross_species_summary.tsv (from eggnog_cross_species_repeats.py) and sets
rep['_xs'] = [badge or '', sentence] on the Carbon run's records. patch() adds an "Also in ..." badge next to
"N copies" (only when found elsewhere) and an "Across species (?)" box in the expanded array.
Called from build_species_app.build; viewers without a row in the summary are left unchanged.
"""
import csv
import os

SUMMARY = "data/orthologs/eggnog/repeat_cross_species_summary.tsv"
NAME = {"human": "human", "yeast": "S. cerevisiae", "spombe": "S. pombe", "arabidopsis": "A. thaliana",
        "chlamydomonas": "C. reinhardtii", "bsubtilis": "B. subtilis", "celegans": "C. elegans",
        "danio": "zebrafish", "drosophila": "D. melanogaster", "dictyostelium": "D. discoideum"}
ORDER = ["human", "danio", "drosophila", "celegans", "yeast", "spombe", "dictyostelium", "arabidopsis",
         "chlamydomonas", "bsubtilis"]
RULE = ("Orthologs from eggNOG-mapper in ten species: human, zebrafish, D. melanogaster, C. elegans, S. cerevisiae, "
        "S. pombe, D. discoideum, A. thaliana, C. reinhardtii and B. subtilis. For each species, the orthologs are the "
        "members of the narrowest eggNOG group the two species share (up to 25 tested). The repeat counts as found "
        "when at least one ortholog has two or more copies in its predicted disordered regions and the copies "
        "outnumber those in shuffled sequence. Tested against random proteins instead of orthologs, the same rule "
        "finds the repeat in under 0.3% of cases. Not found does not mean absent: the repeat may lie outside the "
        "predicted disordered regions or have diverged beyond the pattern.")


def _names(field):
    got = [s for s in (field or "").split(",") if s]
    return [NAME[s] for s in ORDER if s in got]


def _join(xs):
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]


def sentence(r):
    pres, absn = _names(r["repeat_present_in"]), _names(r["repeat_absent_in"])
    noidr = _names(r.get("ortholog_outside_idr_set", ""))
    n_orth = len(pres) + len(absn) + len(noidr)
    if not n_orth:
        return "", "No eggNOG ortholog in the other nine species."
    if pres:
        s = f"Found in the orthologs of {_join(pres)}"
        s += f"; not found in {_join(absn)}." if absn else "."
        return (f"Also in {pres[0]}" if len(pres) == 1 else f"Also in {len(pres)} species"), s
    s = f"Not found in the orthologs of {_join(absn)}." if absn else ""
    if noidr:
        s += (" " if s else "") + f"Orthologs in {_join(noidr)} have no predicted disordered region to search."
    return "", s


def load(dataset):
    if not os.path.exists(SUMMARY):
        return None
    with open(SUMMARY, encoding="utf-8") as f:
        return {(r["accession"], int(r["family_idx"])): r for r in csv.DictReader(f, delimiter="\t")
                if r["species"] == dataset}


def attach(dataset, data, key):
    """family_idx in the summary is the 1-based position in the record's full repeat list (as for _orth)."""
    table = load(dataset)
    if not table:
        return None
    n = 0
    for rec in data:
        acc = (rec.get("uniprot") or {}).get("accession") or key.get(rec["seq_id"], {}).get("accession")
        for i, rep in enumerate(rec.get("repeats") or [], 1):
            r = table.get((acc, i))
            if r:
                assert r["consensus"] == rep.get("consensus"), (acc, i)
                rep["_xs"] = list(sentence(r))
                n += 1
    return n, len(table)


BADGE = """              ${rep._xs && rep._xs[0] ? `<span class="attr-badge xs-badge" title="${escapeHtml(rep._xs[1])}">${escapeHtml(rep._xs[0])}</span>` : ''}
"""
BLOCK = """            ${rep._xs ? `
              <div class="rationale-quote-box xs-box">
                <div class="rationale-title">Across species <span class="xs-q" tabindex="0" title="__RULE__">(?)</span></div>
                ${escapeHtml(rep._xs[1])}
              </div>
            ` : ''}
"""
CSS = """
.xs-box { margin-bottom: var(--space-sm); }
.xs-q { cursor: help; font-weight: 400; }
"""


def patch(html):
    """Apply before viewer_orthologs.patch so the ortholog check stays first."""
    old_badge = '              <span class="attr-badge">${numCopies} copies</span>\n'
    assert html.count(old_badge) == 1, "copies badge not found"
    html = html.replace(old_badge, old_badge + BADGE)
    old_body = '          <div class="repeat-body-content">\n'
    assert html.count(old_body) == 1, "repeat body not found"
    html = html.replace(old_body, old_body + BLOCK.replace("__RULE__", RULE.replace('"', "&quot;")))
    return html.replace("</style>", CSS + "\n</style>", 1)
