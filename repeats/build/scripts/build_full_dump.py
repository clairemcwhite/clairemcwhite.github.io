"""Build a full dump of the repeat screen: every repeat array from every organism
screened with Gemini Carbon, plus every protein screened (including those with no repeats).

usage: python3 scripts/build_full_dump.py [RESULTS_DIR] [SITE_REPEATS_DIR] [OUT_DIR]
defaults: results  ..  exports/full_dump   (run from the website's repeats/build/)

Writes OUT_DIR/{all_repeat_arrays.tsv, all_proteins_screened.tsv,
all_screen_records.jsonl.gz, README.md} and OUT_DIR/../repeats_full_dump.zip,
and copies the zip into SITE_REPEATS_DIR (linked from highlights.html).
Re-run whenever results or the site's groups change."""
import csv, gzip, json, os, sys, zipfile, collections, datetime, shutil

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'results'))
SITE = os.path.abspath(sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, '..'))
OUT = os.path.abspath(sys.argv[3] if len(sys.argv) > 3 else os.path.join(HERE, 'exports', 'full_dump'))
os.makedirs(OUT, exist_ok=True)

# results dir -> (organism key, organism name, input searched)
SCREENS = [
    ('screen_idr100', 'human', 'Homo sapiens', 'full sequence'),
    ('yeast', 'yeast', 'Saccharomyces cerevisiae', 'predicted IDRs'),
    ('arabidopsis', 'arabidopsis', 'Arabidopsis thaliana', 'predicted IDRs'),
    ('drosophila', 'drosophila', 'Drosophila melanogaster', 'predicted IDRs'),
    ('celegans', 'celegans', 'Caenorhabditis elegans', 'predicted IDRs'),
    ('ecoli', 'ecoli', 'Escherichia coli (strain K-12)', 'predicted IDRs'),
    ('bsubtilis', 'bsubtilis', 'Bacillus subtilis (strain 168)', 'predicted IDRs'),
    ('haloferax', 'haloferax', 'Haloferax volcanii (strain DS2)', 'predicted IDRs'),
    ('mjannaschii', 'mjannaschii', 'Methanocaldococcus jannaschii (strain DSM 2661)', 'predicted IDRs'),
    ('gemmata', 'gemmata', 'Gemmata obscuriglobus (UP000245802)', 'predicted IDRs'),
    ('mimivirus', 'mimivirus', 'Acanthamoeba polyphaga mimivirus', 'predicted IDRs'),
    ('vaccinia', 'vaccinia', 'Vaccinia virus (strain WR)', 'predicted IDRs'),
    ('hhv1', 'hhv1', 'Human herpesvirus 1 (HSV-1)', 'predicted IDRs'),
    ('hhv4_ebv', 'hhv4_ebv', 'Human herpesvirus 4 (EBV)', 'predicted IDRs'),
    ('hhv5_cmv', 'hhv5_cmv', 'Human herpesvirus 5 (HCMV)', 'predicted IDRs'),
    ('hhv8_kshv', 'hhv8_kshv', 'Human herpesvirus 8 (KSHV)', 'predicted IDRs'),
]
ORTHO_FILES = {'human': 'screen_idr100/human_idr_ortholog_filtering.tsv',
               'yeast': 'yeast/yeast_idr_ortholog_filtering.tsv',
               'arabidopsis': 'arabidopsis/arabidopsis_idr_ortholog_filtering.tsv',
               'drosophila': 'drosophila/drosophila_idr_ortholog_filtering.tsv'}
CLADE = {'prim': 'primate', 'plac': 'placental mammal', 'deep': 'deeper', 'brass': 'Brassicaceae',
         'rosid': 'rosid', 'mel': 'melanogaster subgroup', 'dros': 'Drosophila genus', 'sensu': 'sensu stricto'}

def tsv(path):
    with open(path, newline='') as f:
        return list(csv.DictReader(f, delimiter='\t'))

# ---- ortholog filter (human, yeast, arabidopsis, drosophila), keyed (organism, accession, family_idx)
ortho = {}
for org, rel in ORTHO_FILES.items():
    for r in tsv(os.path.join(RES, rel)):
        nkeys = [k for k in r if k.startswith('n_') and k.endswith('_orthos')]
        rkeys = [k for k in r if k.endswith('_ret_tol')]
        parts = []
        for rk, nk in zip(rkeys, nkeys):
            c = rk.split('_')[0]
            parts.append(f"{CLADE.get(c, c)} {r[rk]}/{r[nk]}")
        ortho[(org, r['accession'], r['family_idx'])] = (r['filter_decision'], r['filter_tier'], '; '.join(parts))

# ---- herpesvirus cross-virus conservation, keyed (virus, accession, consensus)
hhv = {}
VIRUS = {'hhv1': 'hhv1', 'ebv': 'hhv4_ebv', 'hcmv': 'hhv5_cmv', 'kshv': 'hhv8_kshv'}
for r in tsv(os.path.join(RES, 'hhv_conservation/hhv_repeat_conservation.tsv')):
    hhv[(VIRUS.get(r['virus'], r['virus']), r['accession'], r['consensus'])] = (
        r['conservation_class'],
        f"genus {r['genus_with_repeat']}/{r['genus_orthologs']}; subfamily {r['subfamily_with_repeat']}/{r['subfamily_orthologs']}")

# ---- eggNOG orthology (per protein) and cross-species repeat comparison (per array), where available
EGG = os.path.join(HERE, 'data', 'orthologs', 'eggnog')
egg, xs = {}, {}
if os.path.exists(os.path.join(EGG, 'eggnog_per_protein.tsv.gz')):
    with gzip.open(os.path.join(EGG, 'eggnog_per_protein.tsv.gz'), 'rt', newline='') as f:
        for r in csv.DictReader(f, delimiter='\t'):
            egg[(r['species'], r['accession'])] = r
if os.path.exists(os.path.join(EGG, 'repeat_cross_species_summary.tsv')):
    for r in tsv(os.path.join(EGG, 'repeat_cross_species_summary.tsv')):
        xs[(r['species'], r['accession'], r['family_idx'])] = r
EGG_ORGS = {k[0] for k in egg}
def egg_cols(org, acc):
    e = egg.get((org, acc))
    if not e:
        return dict(eggnog_og_cellular='', eggnog_og_eukaryota='', eggnog_seed_is_self='') if org not in EGG_ORGS else \
               dict(eggnog_og_cellular='not mapped', eggnog_og_eukaryota='', eggnog_seed_is_self='')
    return dict(eggnog_og_cellular=e['og_luca'], eggnog_og_eukaryota=e['og_euk'],
                eggnog_seed_is_self={'True': 'yes', 'False': 'no'}.get(e['seed_is_own_species'], ''))

# ---- human site groups, read from the live highlights page
GROUP = ['Known', 'Known motif, new place', 'Novel', 'Other']
s = open(os.path.join(SITE, 'highlights.html')).read()
dec = json.JSONDecoder()
def grab(name):
    i = s.find(f'const {name}'); assert i >= 0, name
    i = s.find('=', i) + 1
    return dec.raw_decode(s[i:].lstrip())[0]
D, X2 = grab('DATA'), grab('X2')
freg = {r[0]: r for r in X2['freg']}
cites = X2['cites']; cited = X2['cited']
def site_cols(key):
    g = D['grp'].get(key)
    if g is None:
        return dict(site_group='not on highlights page', in_functional_region='', functional_region='', citation='', other_reason='')
    fr = freg.get(key)
    grp = 'In a functional region' if (fr and not fr[10]) else GROUP[g[0]]
    c = cites.get(cited.get(key, ''), {})
    cit = f"{c['n']}: {c['c']} {c['u']}".strip() if c else ''
    if c.get('w'): cit += f" (caveat: {c['w']})"
    why = D['otherReasons'][g[2]] if g[0] == 3 and len(g) > 2 else ''
    return dict(site_group=grp, in_functional_region='yes' if fr else 'no',
                functional_region=fr[8] if fr else '', citation=cit, other_reason=why)

# ---- build
ARR_COLS = ['organism', 'organism_name', 'input_searched', 'array_id', 'seq_id', 'accession', 'gene_name',
            'description', 'seq_length', 'array_idx', 'consensus', 'unit_length', 'copy_count', 'spacing',
            'sequence_context', 'confidence', 'flags', 'coordinates', 'instances', 'rationale',
            'site_group', 'in_functional_region', 'functional_region', 'citation', 'other_reason',
            'ortholog_decision', 'ortholog_tier', 'ortholog_retention',
            'herpesvirus_conservation', 'herpesvirus_conservation_detail',
            'eggnog_og_cellular', 'eggnog_og_eukaryota', 'eggnog_seed_is_self',
            'cross_species_repeat_present_in', 'cross_species_repeat_absent_in', 'cross_species_no_ortholog_in']
PROT_COLS = ['organism', 'seq_id', 'accession', 'entry_name', 'gene_name', 'description', 'seq_length',
             'residues_searched', 'idr_segments', 'has_repeat', 'n_arrays', 'flags',
             'eggnog_og_cellular', 'eggnog_og_eukaryota', 'eggnog_seed_is_self']
arrays, prots, counts = [], [], []
rec_path = os.path.join(OUT, 'all_screen_records.jsonl.gz')
with gzip.open(rec_path, 'wt') as rec:
    for d, org, name, inp in SCREENS:
        cat = tsv(os.path.join(RES, d, 'repeats_catalog_unblinded.tsv'))
        for r in cat:
            key = f"{r['seq_id']}_F{r['family_idx']}"
            row = {c: r.get(c, '') for c in ARR_COLS}
            row.update(organism=org, organism_name=name, input_searched=inp, array_id=key, array_idx=r['family_idx'])
            row.update({c: '' for c in ARR_COLS[20:]})
            if org == 'human':
                row.update(site_cols(key))
            o = ortho.get((org, r['accession'], r['family_idx']))
            if o:
                row.update(ortholog_decision=o[0], ortholog_tier=o[1], ortholog_retention=o[2])
            elif org in ORTHO_FILES:
                row.update(ortholog_decision='not checked')
            h = hhv.get((org, r['accession'], r['consensus']))
            if h:
                row.update(herpesvirus_conservation=h[0], herpesvirus_conservation_detail=h[1])
            elif org.startswith('hhv'):
                row.update(herpesvirus_conservation='not checked')
            row.update(egg_cols(org, r['accession']))
            x = xs.get((org, r['accession'], r['family_idx']))
            if x:
                row.update(cross_species_repeat_present_in=x['repeat_present_in'],
                           cross_species_repeat_absent_in=x['repeat_absent_in'],
                           cross_species_no_ortholog_in=x['no_ortholog_in'])
            elif org in EGG_ORGS:
                for c in ('cross_species_repeat_present_in', 'cross_species_repeat_absent_in', 'cross_species_no_ortholog_in'):
                    row[c] = 'not compared'
            arrays.append(row)
        ver = json.load(open(os.path.join(RES, d, 'verified_unblinded.json')))
        for p in ver:
            u = p.get('uniprot') or {}
            prots.append(dict(organism=org, seq_id=p['seq_id'], accession=u.get('accession', ''),
                              entry_name=u.get('entry_name', ''), gene_name=u.get('gene_name', ''),
                              description=u.get('description', ''), seq_length=p['seq_length'],
                              residues_searched=p.get('retained_aa', p['seq_length']),
                              idr_segments=u.get('segs', '') if org != 'human' else '',
                              has_repeat=str(bool(p['has_repeat'])).lower(), n_arrays=len(p['repeats']),
                              flags=','.join(p.get('flags') or []), **egg_cols(org, u.get('accession', ''))))
            rec.write(json.dumps(dict(organism=org, organism_name=name, input_searched=inp, **p)) + '\n')
        counts.append((org, name, inp, len(ver), sum(1 for p in ver if p['repeats']), len(cat)))

def write(path, cols, rows):
    with open(path, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=cols, delimiter='\t', lineterminator='\n')
        w.writeheader(); w.writerows(rows)
write(os.path.join(OUT, 'all_repeat_arrays.tsv'), ARR_COLS, arrays)
write(os.path.join(OUT, 'all_proteins_screened.tsv'), PROT_COLS, prots)

# ---- README
sg = collections.Counter(r['site_group'] for r in arrays if r['organism'] == 'human')
tab = '\n'.join(f"| {o} | {n} | {i} | {a:,} | {b:,} | {c:,} |" for o, n, i, a, b, c in counts)
tot = [sum(x[k] for x in counts) for k in (3, 4, 5)]
readme = f"""# Protein repeat screen: full data dump

Built {datetime.date.today().isoformat()} by `scripts/build_full_dump.py`. Repeats were found by Gemini Carbon
reading sequences alone (no tools, code or search); every copy's coordinates were checked against the sequence.
Access to Gemini Carbon was provided through the Antigravity Research Access Program.

| organism | name | input searched | proteins screened | proteins with repeats | repeat arrays |
|---|---|---|---:|---:|---:|
{tab}
| **total** | | | **{tot[0]:,}** | **{tot[1]:,}** | **{tot[2]:,}** |

## Files

- **all_repeat_arrays.tsv**: one row per repeat array (all organisms).
- **all_proteins_screened.tsv**: one row per protein screened, including those with no repeats.
- **all_screen_records.jsonl.gz**: the full verified record for every protein (one JSON object per line), with
  per-copy start/end, verification status and linker lengths.

## all_repeat_arrays.tsv columns

- `array_id`: `SEQ_xxxxx_Fn`, the ID used on the website. `seq_id` is the protein, `array_idx` the array within it.
- `consensus`: x = any residue; [..] = alternatives; φ hydrophobic, ψ aliphatic, o hydroxyl, + positive, Ω aromatic; (x){{a,b}} = variable gap.
- `coordinates` / `instances`: 1-based inclusive spans and the copy sequences, comma-separated, in order.
- `sequence_context`: structured_like / disordered_like / mixed. `spacing`: tandem / periodic / dispersed.
- `flags`: structural-class flags (coiled_coil_heptad, charged_helical_rod, collagen_gxy).
- `site_group` (human only): the group shown on the highlights page: Known, Known motif, new place, Novel,
  In a functional region, Other. Counts in this file: {', '.join(f'{k} {v:,}' for k, v in sg.most_common())}.
  "not on highlights page" = arrays in very long proteins that are in this dump but not on the highlights page.
- `in_functional_region` / `functional_region`: whether the array lies in an annotated UniProt functional region, and its name.
- `citation`: a citation for the repeat itself, where the Known call rests on one (with any caveat).
- `other_reason`: why an array is in the Other group.
- `ortholog_decision` / `ortholog_tier` / `ortholog_retention` (human, yeast, Arabidopsis, Drosophila;
  disordered/mixed arrays): PASS or QUARANTINE from the ortholog check, its tier, and how many orthologs per clade
  keep the repeat. "not checked" = not part of the ortholog check (e.g. structured arrays).
- `herpesvirus_conservation` (HHV-1, EBV, HCMV, KSHV): cross-virus conservation class and genus/subfamily counts.
- `eggnog_og_cellular` / `eggnog_og_eukaryota` (human, S. cerevisiae, A. thaliana, D. melanogaster, C. elegans,
  B. subtilis): the protein's eggNOG orthologous group at the cellular-organisms and Eukaryota levels, from
  eggNOG-mapper. `eggnog_seed_is_self`: whether eggNOG-mapper's best hit was the protein itself.
- `cross_species_repeat_present_in` / `_absent_in` / `_no_ortholog_in` (same organisms; disordered/mixed arrays):
  the repeat searched for in the predicted-IDR segments of the protein's eggNOG orthologs in ten species
  (human, D. rerio, D. melanogaster, C. elegans, S. cerevisiae, S. pombe, D. discoideum, A. thaliana,
  C. reinhardtii, B. subtilis). Orthologs are the members of the narrowest eggNOG group the two species share
  (up to 25 tested). Present = at least one ortholog has two or more matches and the copies outnumber shuffled
  sequence (exact pattern: fold >= 2 or z >= 2.5; tolerant pattern: fold >= 2.5 and z >= 3). Against random
  proteins the same test is positive in 0.26% of cases, against orthologs in 10.1%.

## all_proteins_screened.tsv columns

The `eggnog_*` columns are as in all_repeat_arrays.tsv.
`residues_searched` is the number of residues given to the model: the full length for human, the predicted-IDR
residues for every other organism (`idr_segments` gives the spans).
"""
open(os.path.join(OUT, 'README.md'), 'w').write(readme)

zp = os.path.join(os.path.dirname(OUT), 'repeats_full_dump.zip')
with zipfile.ZipFile(zp, 'w', zipfile.ZIP_DEFLATED) as z:
    for fn in ['README.md', 'all_repeat_arrays.tsv', 'all_proteins_screened.tsv', 'all_screen_records.jsonl.gz']:
        z.write(os.path.join(OUT, fn), f'repeats_full_dump/{fn}')
shutil.copyfile(zp, os.path.join(SITE, 'repeats_full_dump.zip'))  # served by the website
print(f"{tot[2]:,} arrays, {tot[0]:,} proteins -> {OUT}; zip {zp}")
for c in counts: print(c)
print(sg)
