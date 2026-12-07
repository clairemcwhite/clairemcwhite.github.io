"""Ortholog check on the organism viewers (human, yeast, Arabidopsis, Drosophila).

Every disordered/mixed repeat array in the Carbon run gets its Pass/Quarantine class from
results/<dir>/<species>_idr_ortholog_filtering.tsv and one sentence saying why: how many
orthologs in each clade carry it, observed vs shuffle-expected copies, and for lineage
expansions / quarantines the array properties that decided it. Wording follows the
highlights page (add_ortholog_reasons_to_highlights.py). Called from build_species_app.build.
"""
import csv
import os

MODE = {"tol_chain": " (matched by physicochemical pattern)", "anchor_core": " (matched on the conserved core)"}

# tiers: (label, ret column prefix, n column, short clade name) ordered close -> deep.
# close: index of the tier that does not count as "outside" (None = every tier counts).
SPECIES = {
    "human": dict(
        tsv="results/screen_idr100/human_idr_ortholog_filtering.tsv",
        tiers=[("primate", "prim", "n_primate_orthos"), ("placental-mammal", "plac", "n_placental_orthos"),
               ("deeper-vertebrate", "deep", "n_deep_orthos")],
        close=0, obs="nonprimate", self="human_self_fold", copies="human_copies", outside="outside primates",
        classes={
            "PASS_CONSERVED_DEEP_VERTEBRATE": ("Pass · vertebrates", "cons"),
            "PASS_CONSERVED_PLACENTAL_MAMMAL": ("Pass · mammals", "cons"),
            "PASS_PRIMATE_EXPANSION": ("Pass · primate expansion", "exp", "a primate expansion"),
            "PASS_HUMAN_LINEAGE_EXPANSION": ("Pass · human-lineage expansion", "lin", "a human-lineage expansion"),
        },
        method=("Each disordered or mixed repeat array was searched for in Ensembl Compara orthologs from 16 vertebrates "
                "(3 primates: macaque, marmoset, mouse lemur; 7 other placental mammals; 6 deeper vertebrates: opossum, "
                "chicken, zebra finch, anole, Xenopus, zebrafish) and compared with shuffles of the same segments."),
        outgroup="primates",
    ),
    "yeast": dict(
        tsv="results/yeast/yeast_idr_ortholog_filtering.tsv",
        tiers=[("sensu stricto", "sensu", "n_sensu_stricto_orthos"),
               ("deeper Saccharomycetaceae", "deep", "n_deep_saccharo_orthos")],
        close=None, obs="ortho", self="yeast_self_fold", copies="yeast_copies", outside="in orthologs",
        classes={
            "PASS_CONSERVED_DEEP_SACCHAROMYCETACEAE": ("Pass · Saccharomycetaceae", "cons"),
            "PASS_CONSERVED_SENSU_STRICTO": ("Pass · sensu stricto", "cons"),
            "PASS_SCER_LINEAGE_EXPANSION": ("Pass · S. cerevisiae expansion", "lin", "an S. cerevisiae expansion"),
            "PASS_SUBTELOMERIC_OR_NONSYNTENIC_EXPANSION": ("Pass · no-ortholog expansion", "lin",
                                                           "a subtelomeric or non-syntenic expansion"),
        },
        method=("Each disordered or mixed repeat array was searched for in orthologs from the Saccharomyces sensu stricto "
                "species and from deeper Saccharomycetaceae, and compared with shuffles of the same segments."),
        outgroup="S. cerevisiae",
    ),
    "arabidopsis": dict(
        tsv="results/arabidopsis/arabidopsis_idr_ortholog_filtering.tsv",
        tiers=[("Brassicaceae", "brass", "n_brassicaceae_orthos"), ("other rosid", "rosid", "n_rosid_orthos"),
               ("deeper angiosperm", "deep", "n_deep_angiosperm_orthos")],
        close=0, obs="noncam", self="atha_self_fold", copies="atha_copies", outside="outside the close Camelineae relatives",
        outgroup_out="outside the Brassicaceae",
        classes={
            "PASS_CONSERVED_DEEP_ANGIOSPERM": ("Pass · angiosperms", "cons"),
            "PASS_CONSERVED_ROSID": ("Pass · rosids", "cons"),
            "PASS_CONSERVED_BRASSICACEAE": ("Pass · Brassicaceae", "cons"),
            "PASS_BRASSICACEAE_EXPANSION": ("Pass · Brassicaceae expansion", "exp", "a Brassicaceae expansion"),
            "PASS_ATHA_LINEAGE_EXPANSION": ("Pass · A. thaliana expansion", "lin", "an A. thaliana-lineage expansion"),
        },
        method=("Each disordered or mixed repeat array was searched for in orthologs from Brassicaceae (A. lyrata, "
                "A. halleri, Camelina, Eutrema, Arabis, Brassica), other rosids (cacao, citrus, poplar, cassava, peach, soybean) "
                "and deeper angiosperms (grape, tomato, carrot, sunflower, rice, Amborella), and compared with shuffles of the same segments."),
        outgroup="the Brassicaceae",
    ),
    "drosophila": dict(
        tsv="results/drosophila/drosophila_idr_ortholog_filtering.tsv",
        tiers=[("melanogaster-subgroup", "mel", "n_mel_sub_orthos"), ("other Drosophila", "dros", "n_dros_genus_orthos"),
               ("deeper insect", "deep", "n_deep_insect_orthos")],
        close=0, obs="nonmel", self="dmel_self_fold", copies="dmel_copies", outside="outside the melanogaster subgroup",
        classes={
            "PASS_CONSERVED_DEEP_INSECT": ("Pass · insects", "cons"),
            "PASS_CONSERVED_DROSOPHILA_GENUS": ("Pass · Drosophila", "cons"),
            "PASS_MELANOGASTER_SUBGROUP_EXPANSION": ("Pass · melanogaster-subgroup expansion", "exp",
                                                     "a melanogaster-subgroup expansion"),
            "PASS_DMEL_LINEAGE_EXPANSION": ("Pass · D. melanogaster expansion", "lin", "a D. melanogaster-lineage expansion"),
        },
        method=("Each disordered or mixed repeat array was searched for in orthologs from 16 insects (3 melanogaster-subgroup "
                "species: D. yakuba, D. erecta, D. eugracilis; 7 other Drosophila; 6 deeper insects: Bactrocera, Anopheles, "
                "Aedes, Tribolium, Bombyx, Apis) and compared with shuffles of the same segments."),
        outgroup="the melanogaster subgroup",
    ),
}
RULE = (" Found outside {g} above the shuffled expectation: pass. Not found: pass as a lineage expansion only if it is a "
        "high-confidence tandem, periodic or 4+-copy array strongly enriched over shuffled sequence of the same protein; "
        "otherwise quarantine. Long consensus patterns can miss divergent orthologs, so a quarantine marks a weaker hit, "
        "not a false one.")


def _num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return 0.0


def _cp(n):
    return f"{n} cop{'y' if n == 1 else 'ies'}"


def reason(c, r):
    tiers = [(lab, int(r[f"{p}_ret_tol"]), int(r[n])) for lab, p, n in c["tiers"]]
    out_tiers = [t for i, t in enumerate(tiers) if i != c["close"]]
    fmt = lambda ts: ", ".join(f"{k}/{n} {lab}" for lab, k, n in ts if n)
    obs, exp = int(_num(r[f"{c['obs']}_obs_tol"])), round(_num(r[f"{c['obs']}_shuf_tol"]), 1)
    hits = f"{_cp(obs)} of the repeat {c['outside']} vs {exp or '~0'} expected from shuffled sequence"
    mm = MODE.get(r["match_mode"], "")
    tier = r["filter_tier"]
    if tier.startswith("QUARANTINE"):
        lab, kind = "Quarantine", "q"
    else:
        lab, kind, *exp_name = c["classes"][tier]
    if kind == "cons":
        found = [t for t in reversed(tiers) if t[2]]
        return lab, kind, f"Found in {fmt(found)} orthologs{mm}; {hits}."
    none = not any(n for _, _, n in out_tiers)
    seen = any(k for _, k, _ in out_tiers)
    grp = c.get("outgroup_out", c["outside"])
    who = "orthologs" if c["close"] is None else f"orthologs {grp}"
    if none:
        absent = "No orthologs found to test" if c["close"] is None else f"No orthologs {grp} to test"
    elif seen:
        absent = f"Seen in {who} ({fmt(out_tiers)}) but no more often than in shuffled sequence ({_cp(obs)} vs {exp or '~0'} expected)"
    else:
        absent = f"Absent from {who} ({fmt(out_tiers)})"
    arr = (f"{'high-confidence ' if r['confidence'] == 'high' else ''}{r['spacing']} array of {r[c['copies']]} copies, "
           f"{round(_num(r[c['self']]), 1)}× enriched over shuffled sequence of the same protein")
    if kind in ("exp", "lin"):
        if c["close"] is not None:
            clab, k, n = tiers[c["close"]]
            if kind == "exp":
                absent += f"; kept in {k}/{n} {clab} orthologs"
            else:
                absent += f"; no {clab} ortholog to compare" if not n else f"; not in the {n} {clab} ortholog{'s' if n != 1 else ''}"
        return lab, kind, f"{absent}. Passes as {exp_name[0]}: {arr}."
    if r["confidence"] != "high":
        why = "a medium-confidence call"
    elif r["spacing"] == "dispersed" and int(r[c["copies"]]) < 4:
        why = f"a dispersed array of only {r[c['copies']]} copies"
    else:
        why = f"too little enrichment over shuffled sequence of the same protein ({round(_num(r[c['self']]), 1)}×)"
    extra = f"; {_cp(obs)} vs {exp or '~0'} expected" if obs and not seen else ""
    return lab, kind, f"{absent}{extra}. Not kept as a lineage expansion: {why}."


def load(dataset):
    c = SPECIES.get(dataset)
    if not c or not os.path.exists(c["tsv"]):
        return None
    with open(c["tsv"], encoding="utf-8") as f:
        return {(r["accession"], int(r["family_idx"])): (r, reason(c, r)) for r in csv.DictReader(f, delimiter="\t")}


def attach(dataset, data, key):
    """Set rep['_orth'] = [label, kind, sentence] on the run's records, before structured arrays are dropped.
    family_idx in the TSV is the 1-based position in the record's full repeat list."""
    table = load(dataset)
    if table is None:
        return None
    n = 0
    for rec in data:
        acc = (rec.get("uniprot") or {}).get("accession") or key.get(rec["seq_id"], {}).get("accession")
        for i, rep in enumerate(rec.get("repeats") or [], 1):
            hit = table.get((acc, i))
            if hit:
                r, (lab, kind, why) = hit
                assert r["consensus"] == rep.get("consensus"), (acc, i)
                rep["_orth"] = [lab, kind, why]
                n += 1
    return n, len(table)


BADGE = """              ${rep._orth ? `<span class="attr-badge orth-badge orth-${rep._orth[1]}" title="${escapeHtml(rep._orth[2])}">${escapeHtml(rep._orth[0])}</span>` : ''}
"""
BLOCK = """            ${rep._orth ? `
              <div class="rationale-quote-box orth-box">
                <div class="rationale-title">Ortholog check <span class="orth-q" tabindex="0" title="__RULE__">(?)</span></div>
                <span class="orth-lab orth-${rep._orth[1]}">${escapeHtml(rep._orth[0])}</span> ${escapeHtml(rep._orth[2])}
              </div>
            ` : ''}
"""
CSS = """
.orth-badge.orth-q, .orth-lab.orth-q { font-weight: 700; color: var(--color-ink); }
.orth-lab { font-weight: 600; color: var(--color-ink-2); margin-right: var(--space-2xs); }
.orth-box { margin-bottom: var(--space-sm); }
.orth-q { cursor: help; font-weight: 400; }
"""


def patch(html, dataset):
    c = SPECIES[dataset]
    rule = (c["method"] + RULE.format(g=c["outgroup"])).replace('"', "&quot;")
    old_badge = '              <span class="attr-badge">${numCopies} copies</span>\n'
    assert html.count(old_badge) == 1, "copies badge not found"
    html = html.replace(old_badge, old_badge + BADGE)
    old_body = '          <div class="repeat-body-content">\n'
    assert html.count(old_body) == 1, "repeat body not found"
    html = html.replace(old_body, old_body + BLOCK.replace("__RULE__", rule))
    return html.replace("</style>", CSS + "\n</style>", 1)
