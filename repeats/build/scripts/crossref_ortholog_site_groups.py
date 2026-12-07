"""Cross-reference the vertebrate ortholog filter (screen_idr100) with the
site's known / new-occurrence / novel / functional-region / other groups.
usage: crossref_ortholog_site_groups.py SITE_REPEATS_DIR RESULTS_DIR OUT_DIR"""
import json, csv, collections, sys, os
SITE, RES, OUT = (os.path.expanduser(a) for a in sys.argv[1:4])
s = open(f'{SITE}/highlights.html').read()
dec = json.JSONDecoder()
def grab(name):
    i = s.find(f'const {name}'); i = s.find('=', i) + 1
    return dec.raw_decode(s[i:].lstrip())[0]
D = grab('DATA'); X2 = grab('X2')
GK = ['known', 'newocc', 'novel', 'other']; CK = ['structured_like', 'disordered_like', 'mixed']
freg_all = {r[0]: r for r in X2['freg']}
freg_nocite = {k for k, r in freg_all.items() if not r[10]}
cat = {p['id']: p for p in json.load(open(f'{SITE}/catalog.json'))}
def site_group(k):
    g = D['grp'].get(k)
    if k in freg_nocite: return 'freg'
    return GK[g[0]] if g else 'NA'
seqid = {}
for r in csv.DictReader(open(f'{RES}/disordered_repeats_unblinded.tsv'), delimiter='\t'):
    seqid[(r['accession'], r['family_idx'])] = r['seq_id']
rows = []
for r in csv.DictReader(open(f'{RES}/human_idr_ortholog_filtering.tsv'), delimiter='\t'):
    sid = seqid.get((r['accession'], r['family_idx']))
    k = f"{sid}_F{r['family_idx']}"
    p = cat.get(sid); m = p and next((m for m in p['m'] if str(m['f']) == r['family_idx']), None)
    ok = bool(m and m['c'] == r['consensus'])
    rows.append(dict(key=k, accession=r['accession'], gene=r['gene_name'], consensus=r['consensus'],
                     confidence=r['confidence'], spacing=r['spacing'], context=r['sequence_context'],
                     site_group=site_group(k) if ok else 'unmatched', in_func_region=k in freg_all,
                     filter_decision=r['filter_decision'], filter_tier=r['filter_tier'],
                     plac_ret=f"{r['plac_ret_tol']}/{r['n_placental_orthos']}", deep_ret=f"{r['deep_ret_tol']}/{r['n_deep_orthos']}",
                     nonprim_z=r['nonprimate_z_tol'], self_z=r['human_self_z']))
with open(f'{OUT}/human_ortholog_x_site_groups.tsv', 'w') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter='\t'); w.writeheader(); w.writerows(rows)
ocoh = {r['key'] for r in rows}
ctx = {f"{p['id']}_F{m['f']}": m['x'] for p in cat.values() for m in p['m']}
dm_site = [k for k in D['grp'] if ctx.get(k) != 'structured_like']
missing = collections.Counter(site_group(k) for k in dm_site if k not in ocoh)
tiers = ['PASS_CONSERVED_DEEP_VERTEBRATE', 'PASS_CONSERVED_PLACENTAL_MAMMAL', 'PASS_PRIMATE_EXPANSION',
         'PASS_HUMAN_LINEAGE_EXPANSION', 'QUARANTINE_UNCONSERVED_MEDIUM', 'QUARANTINE_UNCONSERVED_DISPERSED_SINGLETON']
groups = ['known', 'freg', 'newocc', 'novel', 'other', 'unmatched', 'NA']
tab = collections.Counter((r['site_group'], r['filter_tier']) for r in rows)
summ = {'site_grpCountsDM': D['grpCountsDM'], 'ortholog_rows': len(rows),
        'site_DM_arrays_total': len(dm_site),
        'site_DM_arrays_not_in_ortholog_cohort': dict(missing),
        'crosstab': {g: {t: tab[(g, t)] for t in tiers} for g in groups if any(tab[(g, t)] for t in tiers)}}
json.dump(summ, open(f'{OUT}/human_ortholog_x_site_groups_summary.json', 'w'), indent=1)
print(json.dumps(summ, indent=1))
for g in ['known', 'freg', 'novel', 'newocc']:
    q = [r for r in rows if r['site_group'] == g and r['filter_decision'] == 'QUARANTINE']
    print(f'\n## quarantined {g}: {len(q)}')
    for r in q[:40]: print(r['gene'], r['consensus'], r['confidence'], r['spacing'], r['filter_tier'][11:], r['plac_ret'], r['deep_ret'], r['nonprim_z'], r['self_z'], sep='\t')
