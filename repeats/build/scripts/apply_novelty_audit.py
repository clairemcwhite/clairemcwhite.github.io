#!/usr/bin/env python3
"""Apply reports/novelty_audit_master.csv to repeats/highlights.html.

Reassigns the 449 Novel arrays and the 39 Novel arrays in mapped functional
regions to the audited group (Known / Known motif, new place / Other / Novel),
attaches the audit's references as citation badges (evidence behind a "?"),
updates the Known, Known-motif-new-place and Novel tables, the highlight cards,
and recomputes the group counts.

usage: apply_novelty_audit.py AUDIT_CSV HIGHLIGHTS_HTML
"""
import csv, json, re, sys, collections

AUDIT, HTML = sys.argv[1], sys.argv[2]
T = open(HTML, encoding='utf-8').read()
L = T.split('\n')
dec = json.JSONDecoder()


def find_line(prefix):
    idx = [i for i, l in enumerate(L) if l.startswith(prefix)]
    assert len(idx) == 1, (prefix, idx)
    return idx[0]


def load(prefix):
    i = find_line(prefix)
    s = L[i]
    eq = s.index('=') + 1
    while s[eq] == ' ':
        eq += 1
    obj, end = dec.raw_decode(s, eq)
    return i, obj, s[:eq], s[end:]


def dump(i, obj, pre, post):
    L[i] = pre + json.dumps(obj, ensure_ascii=False, separators=(',', ':')) + post


iD, D, pD, sD = load('const DATA = ')
iX, X2, pX, sX = load('const X2 = ')
iH, H, pH, sH = load('const HIGHLIGHTS = ')
iK, KS, pK, sK = load('const KNOWNSET=')
iN, NO, pN, sN = load('const NEWOCCSET=')
ORTH = load('const ORTH=')[1]

A = list(csv.DictReader(open(AUDIT, encoding='utf-8')))
assert len(A) == 488

# ---------- reference labels ----------
JOURNAL = {'mbe': 'Mol Biol Evol', 'hmg': 'Hum Mol Genet', 'mend': 'Mol Endocrinol', 'nar': 'Nucleic Acids Res'}


def label(u):
    m = re.search(r'pubmed\.ncbi\.nlm\.nih\.gov/(\d+)', u)
    if m: return 'PMID ' + m[1]
    m = re.search(r'(PMC\d+)', u)
    if m: return m[1]
    m = re.search(r'doi\.org/(.+?)/?$', u)
    if m: return 'doi:' + m[1]
    m = re.search(r'uniprot\.org/uniprotkb/(\w+)', u)
    if m: return 'UniProt ' + m[1]
    m = re.search(r'ncbi\.nlm\.nih\.gov/gene/(\d+)', u)
    if m: return 'NCBI Gene ' + m[1]
    m = re.search(r'interpro/entry/InterPro/(IPR\d+)', u)
    if m: return 'InterPro ' + m[1]
    m = re.search(r'academic\.oup\.com/(\w+)/article(?:-pdf)?/(\d+)/(\d+)/(\w+)', u)
    if m: return f'{JOURNAL.get(m[1], m[1])} {m[2]}({m[3]}):{m[4]}'
    m = re.search(r'journals\.plos\.org/plosone/article\?id=(.+)$', u)
    if m: return 'doi:' + m[1]
    m = re.search(r'nature\.com/articles/(s41598[\w-]+)', u)
    if m: return 'Sci Rep ' + m[1]
    m = re.search(r'jlr\.org/article/(S[\w%-]+)', u)
    if m: return 'J Lipid Res ' + m[1].replace('%28', '(').replace('%29', ')')
    m = re.search(r'sciencedirect\.com/science/article/(?:abs/)?pii/(\w+)', u)
    if m: return 'ScienceDirect ' + m[1]
    m = re.search(r'biorxiv\.org/content/([\d.]+/[\d.v]+)', u)
    if m: return 'bioRxiv ' + m[1]
    if 'refubium.fu-berlin.de' in u: return 'Wartenberg 2013, dissertation, FU Berlin'
    host = re.sub(r'https?://(www\.)?', '', u).split('/')[0]
    return host


DB_HOSTS = ('uniprot.org', 'ncbi.nlm.nih.gov/gene', 'ebi.ac.uk/interpro', 'seq2fun', 'pubchem', 'guidetopharmacology', 'katonalab', 'ncbi.nlm.nih.gov/clinvar')


def is_db(u):
    return any(h in u for h in DB_HOSTS)


# References for the mapped-functional-region audit (reports/functional_region_novelty_audit.md)
FR_REFS = {
    'POM121': [('Rasala et al. 2008', 'https://pmc.ncbi.nlm.nih.gov/articles/PMC2526682/'), ('Funakoshi et al. 2011', 'https://pmc.ncbi.nlm.nih.gov/articles/PMC3069009/')],
    'POM121C': [('Rasala et al. 2008', 'https://pmc.ncbi.nlm.nih.gov/articles/PMC2526682/'), ('Funakoshi et al. 2011', 'https://pmc.ncbi.nlm.nih.gov/articles/PMC3069009/')],
    'HRG': [('Borza & Morgan 1998', 'https://pubmed.ncbi.nlm.nih.gov/9488672/')],
    'CA9': [('Závada et al. 2000', 'https://pmc.ncbi.nlm.nih.gov/articles/PMC2363230/'), ('Hilvo et al. 2023', 'https://pubmed.ncbi.nlm.nih.gov/37622732/')],
    'APC': [('Spink et al. 2001', 'https://pubmed.ncbi.nlm.nih.gov/11707392/'), ('Liu et al. 2006', 'https://doi.org/10.1016/j.jmb.2006.04.064')],
    'SHB': [('FEBS Lett 2026', 'https://doi.org/10.1002/1873-3468.70398')],
    'KRT1': [('Strnad et al. 2012', 'https://pubmed.ncbi.nlm.nih.gov/22215855/')],
    'KRT2': [('Strnad et al. 2012', 'https://pubmed.ncbi.nlm.nih.gov/22215855/')],
    'KRT9': [('Strnad et al. 2012', 'https://pubmed.ncbi.nlm.nih.gov/22215855/')],
    'KRT10': [('Strnad et al. 2012', 'https://pubmed.ncbi.nlm.nih.gov/22215855/')],
    'KRT76': [('Strnad et al. 2012', 'https://pubmed.ncbi.nlm.nih.gov/22215855/')],
    'ACAN': [('Doege et al. 1991', 'https://pubmed.ncbi.nlm.nih.gov/1985970/'), ('Rodriguez et al. 2006', 'https://pubmed.ncbi.nlm.nih.gov/16679517/')],
    'LUZP4': [('Hautbergue et al. 2015', 'https://pmc.ncbi.nlm.nih.gov/articles/PMC4344508/')],
    'TTN': [('Gautel et al. 1996', 'https://pubmed.ncbi.nlm.nih.gov/8937992/')],
    'DOCK1': [('Tu et al. 2001', 'https://pubmed.ncbi.nlm.nih.gov/11240126/')],
    # COL17A1 F1/F2, COL6A3 F2: no reference given ("need a closer protein-specific audit")
}

GKEY = {'Known': 'known', 'Known repeat, new location': 'newocc', 'Other': 'other', 'Novel': 'novel'}
GIDX = {'known': 0, 'newocc': 1, 'novel': 2, 'other': 3}
NAME = {'known': 'Repeat described', 'newocc': 'Known repeat described', 'other': 'Related literature'}

reasons = D['otherReasons']
AUDIT_REASON = 'set aside by a literature check: described in part, a paralogue copy of another array, a structural repeat, or uncertain protein-coding status'
if AUDIT_REASON not in reasons:
    reasons.append(AUDIT_REASON)
RIDX = reasons.index(AUDIT_REASON)

freg = {r[0]: r for r in X2['freg']}
ks_ids = {r[0] for r in KS}
no_ids = {r[0] for r in NO}
moved = collections.Counter()
novel_keep = set()
audit_of = {}

for a in A:
    fid = a['array_id']
    g = GKEY[a['audited_site_group']]
    fr = a['audit_scope'] == 'mapped functional region'
    audit_of[fid] = (g, a)
    if g == 'novel':
        if not fr:
            novel_keep.add(fid)
        continue
    # references
    if fr:
        refs = FR_REFS.get(a['gene_name'], [])
    else:
        urls = [u.strip() for u in re.split(r';\s*', a['audit_source']) if u.strip().startswith('http')]
        refs = [(label(u), u) for u in urls]
    ev = a['audit_evidence'].strip()
    ctx = 'd' if a['sequence_context'] == 'disordered_like' else 'm'
    gene = a['gene_name'] or a['accession']
    key = None
    if refs or g == 'other':
        key = 'au_' + fid
        c = {'n': NAME[g], 'c': refs[0][0] if refs else '', 'u': refs[0][1] if refs else '', 'g': g}
        if len(refs) > 1:
            c['x'] = [[l, u] for l, u in refs[1:]]
        if ev:
            c['w'] = ev
        X2['cites'][key] = c
        X2['cited'][fid] = key
    if fr:
        r = freg[fid]
        if key:  # cited: leaves the functional-region group for its own group
            r[10] = key
        r[11] = GIDX[g]
    if fr and not key:
        moved['freg->newocc(uncited, stays in freg)'] += 1
        continue
    D['grp'][fid] = [GIDX[g], 0] + ([RIDX] if g == 'other' else [])
    moved[('fr ' if fr else '') + 'novel->' + g] += 1
    row = [fid, a['accession'], gene, a['consensus'], int(a['copy_count']), a['unit_length'], ctx, a['spacing']]
    if g == 'known' and fid not in ks_ids:
        basis = 2 if refs and not is_db(refs[0][1]) else (0 if refs and 'uniprot.org' in refs[0][1] else 3)
        KS.append(row + [basis, key or ''])
    if g == 'newocc' and fid not in no_ids:
        NO.append(row + [0, key or ''])

D['novelset'] = [r for r in D['novelset'] if r[0] in novel_keep]
assert len(D['novelset']) == len(novel_keep) == 284, len(D['novelset'])

# ---------- counts ----------
FREG = {r[0] for r in X2['freg'] if not r[10]}
GN = ['known', 'newocc', 'novel', 'other']


def grp(f):
    return 'freg' if f in FREG else GN[D['grp'][f][0]]


def tally(keys):
    c, p = collections.Counter(), collections.defaultdict(set)
    for f in keys:
        k = grp(f); c[k] += 1; p[k].add(f.rsplit('_F', 1)[0])
    out = {k: [c[k], len(p[k])] for k in ['known', 'newocc', 'freg', 'novel', 'other']}
    return out, len({f.rsplit('_F', 1)[0] for f in keys})


allc, nprot = tally(D['grp'])
dmk = [f for f in D['grp'] if f in ORTH]
dmc, ndm = tally(dmk)
old = (dict(D['grpCounts']), dict(D['grpCountsDM']))
for k, v in allc.items(): D['grpCounts'][k] = v
D['grpCounts']['total'] = [len(D['grp']), nprot]
anc = [r for r in D['novelset'] if r[11]]
D['grpCounts']['anchored'] = [len(anc), len({r[0].rsplit('_F', 1)[0] for r in anc})]
for k, v in dmc.items(): D['grpCountsDM'][k] = v
D['grpCountsDM']['total'] = [len(dmk), ndm]
fs = [r for r in X2['freg'] if not r[10] and r[7] == 0]
D['grpCountsDM']['fregStruct'] = [len(fs), len({r[1] for r in fs})]
assert D['grpCountsDM']['known'][0] == len(KS) and D['grpCountsDM']['newocc'][0] == len(NO), (D['grpCountsDM'], len(KS), len(NO))
assert D['grpCountsDM']['novel'][0] == len(D['novelset'])

# ---------- highlight cards ----------
LITNOTE = 'Found by a literature check after the screen.'
for h in H:
    fid = f"{h['sid']}_F{h['f']}"
    if fid not in audit_of or h['grp'] == 'freg':
        continue
    g, a = audit_of[fid]
    if g == 'novel':
        continue
    c = X2['cites'].get(X2['cited'].get(fid, ''), {})
    h['grp'] = g
    h['sub'] = 'lit' if g == 'known' else ''
    h['lit'] = {'st': 'confirmed_in_literature_not_in_databases' if g == 'known' else 'related_in_literature',
                'doi': '', 'pmid': '', 'year': '', 'title': c.get('c', ''), 'url': c.get('u', ''),
                'note': a['audit_evidence'].strip()}
    if h.get('caveat'):
        h['caveat'] = ''
    moved['highlight card ' + h['gene'] + ' -> ' + g] += 1

# ---------- write data back ----------
dump(iD, D, pD, sD); dump(iX, X2, pX, sX); dump(iH, H, pH, sH); dump(iK, KS, pK, sK); dump(iN, NO, pN, sN)
T = '\n'.join(L)


def rep(old, new, n=1):
    global T
    assert T.count(old) == n, (T.count(old), old[:80])
    T = T.replace(old, new)


# featured novel cards: drop the three that left Novel, add three remaining novel highlights
rep("novel:['PPP1R10','LRRC37A','ZNF598','PCNT','TNXB','WIPF2','PWWP4','RTL9','ZDBF2','NCOR2','GPRIN1','CCDC7'],",
    "novel:['PPP1R10','ZNF598','PCNT','TNXB','WIPF2','PWWP4','RTL9','ZDBF2','CCDC7','FAM120B','DIDO1','BOD1L1'],")
# literature status for related-but-not-same repeats
rep("  not_checked:['Literature not checked','l-na'],",
    "  related_in_literature:['Related repeat described','l-part'],\n  not_checked:['Literature not checked','l-na'],")
# literature row accepts a plain URL
rep("if(h.lit&&(h.lit.doi||h.lit.pmid)){const url=h.lit.doi?`https://doi.org/${h.lit.doi}`:`https://pubmed.ncbi.nlm.nih.gov/${h.lit.pmid}/`;",
    "if(h.lit&&(h.lit.doi||h.lit.pmid||h.lit.url)){const url=h.lit.doi?`https://doi.org/${h.lit.doi}`:h.lit.pmid?`https://pubmed.ncbi.nlm.nih.gov/${h.lit.pmid}/`:h.lit.url;")
# citation badge: coloured by group, extra references, no-link form
rep("""function citeBadge(fid){const k=X2.cited[fid],c=k&&X2.cites[k];return c?`<a class="famelm" style="background:${HL_GROUPS.known.c};color:var(--paper)" href="${esc(c.u)}" target="_blank" rel="noopener" title="Citation for the repeat itself">${esc(c.n)}: ${esc(c.c)}</a>${c.w?""",
    """function citeBadge(fid){const k=X2.cited[fid],c=k&&X2.cites[k];if(!c)return '';const col=HL_GROUPS[c.g||'known'].c,tt=c.g==='other'?'Related literature':'Citation for the repeat',st=`background:${col};color:var(--paper)`;
  return (c.u?`<a class="famelm" style="${st}" href="${esc(c.u)}" target="_blank" rel="noopener" title="${tt}">${esc(c.n)}: ${esc(c.c)}</a>`:`<span class="famelm" style="${st}">${esc(HL_GROUPS.other.label)}: literature check</span>`)+(c.x||[]).map(([l,u])=>`<a class="famelm" style="${st}" href="${esc(u)}" target="_blank" rel="noopener" title="${tt}">${esc(l)}</a>`).join('')+(c.w?""")
rep("""<span class="q" tabindex="0" aria-label="Caveat"><i>?</i><span>${esc(c.w)}</span></span>`:''}`:''}""",
    """<span class="q" tabindex="0" aria-label="Caveat"><i>?</i><span>${esc(c.w)}</span></span>`:'')}""")
# Known table: show the reference for any basis, plus a database-record basis
rep("const K=KNOWNSET,BL=['UniProt','ELM','Paper'];", "const K=KNOWNSET,BL=['UniProt','ELM','Paper','Database record'];")
rep('<option value="2">Paper</option></select>', '<option value="2">Paper</option><option value="3">Database record</option></select>')
rep("const basis=r=>r[8]===2&&X2.cites[r[9]]?`Paper<br>",
    "const basis=r=>r[8]!==1&&X2.cites[r[9]]?`${BL[r[8]]}<br>")
rep("ksRows.map(r=>{const c=r[8]===2&&X2.cites[r[9]];", "ksRows.map(r=>{const c=r[8]!==1&&X2.cites[r[9]];")
# Known motif, new place table: reference column
rep('<th data-k="7">Spacing</th><th data-k="8">Vertebrate check</th></tr></thead><tbody id="noBody">',
    '<th data-k="7">Spacing</th><th data-k="9">Reference</th><th data-k="8">Vertebrate check</th></tr></thead><tbody id="noBody">')
rep("K.forEach(r=>r[8]=orthOrd(r[0]));let noRows=K;",
    "K.forEach(r=>{r[8]=orthOrd(r[0]);if(r[9]===undefined)r[9]=''});let noRows=K;const noRef=r=>{const c=X2.cites[r[9]];return c&&c.u?`<a href=\"${esc(c.u)}\" target=\"_blank\" rel=\"noopener\" style=\"font-size:.85em\">${esc(c.c)}</a>${c.w?qm(esc(c.w)):''}`:''};")
rep("<td>${esc(r[7])}</td><td>${orthCell(r[0])}</td></tr>`).join('')};\n  $('#noCsv')",
    "<td>${esc(r[7])}</td><td>${noRef(r)}</td><td>${orthCell(r[0])}</td></tr>`).join('')};\n  $('#noCsv')")
rep("['Array ID','Gene','UniProt','Consensus','Copies','Unit (aa)','Context','Spacing','Vertebrate check'],\n    noRows.map(r=>[r[0],r[2],r[1],r[3],r[4],r[5],r[6]==='d'?'Disordered':'Mixed',r[7],orthTxt(r[0])]));",
    "['Array ID','Gene','UniProt','Consensus','Copies','Unit (aa)','Context','Spacing','Reference','Reference link','Vertebrate check'],\n    noRows.map(r=>{const c=X2.cites[r[9]];return [r[0],r[2],r[1],r[3],r[4],r[5],r[6]==='d'?'Disordered':'Mixed',r[7],c?c.c:'',c?c.u:'',orthTxt(r[0])]}));")
rep("$('#noBody').addEventListener('click',e=>{const tr=", "$('#noBody').addEventListener('click',e=>{if(e.target.closest('a,.q'))return;const tr=")
# functional-region table: class from the citation's group
rep("nCited=F.filter(r=>r[10]).length;", "nCited=F.filter(r=>r[10]).length,frCls=r=>r[10]&&X2.cites[r[10]]?(X2.cites[r[10]].g||'known'):r[11]===4?'':FC[r[11]];")
rep('<option value="k">Known (cited)</option><option value="2">Novel</option><option value="1">Known motif, new place</option><option value="3">Other</option>',
    '<option value="known">Known</option><option value="newocc">Known motif, new place</option><option value="novel">Novel</option><option value="other">Other</option>')
rep("(c===''||(c==='k'?!!r[10]:!r[10]&&r[11]===+c))", "(c===''||frCls(r)===c)")
rep("""<td>${r[10]&&X2.cites[r[10]]?`<b style="color:${HL_GROUPS.known.c};font-weight:600">${esc(HL_GROUPS.known.label)}</b><br><a href="${esc(X2.cites[r[10]].u)}" target="_blank" rel="noopener" style="font-size:.85em">${esc(X2.cites[r[10]].c)}</a>`:r[11]===4?'':`<b style="color:${HL_GROUPS[FC[r[11]]].c};font-weight:600">${esc(HL_GROUPS[FC[r[11]]].label)}</b>`}</td>""",
    """<td>${(()=>{const k=frCls(r),c=r[10]&&X2.cites[r[10]];return k?`<b style="color:${HL_GROUPS[k].c};font-weight:600">${esc(HL_GROUPS[k].label)}</b>${c&&c.u?`<br><a href="${esc(c.u)}" target="_blank" rel="noopener" style="font-size:.85em">${esc(c.c)}</a>`:''}`:''})()}</td>""")
rep("c?HL_GROUPS.known.label:r[11]===4?'':HL_GROUPS[FC[r[11]]].label,c?c.c:'',c?c.u:''",
    "frCls(r)?HL_GROUPS[frCls(r)].label:'',c?c.c:'',c?c.u:''")
rep("${fmt(nCited)} of them have a paper describing the repeat itself; they are counted as Known and marked Known in the table below.",
    "${fmt(nCited)} of them have a reference for the repeat itself; they are counted in the group marked in the table below.")

open(HTML, 'w', encoding='utf-8').write(T)
print(json.dumps(moved, indent=1))
print('counts before', old)
print('counts after ', D['grpCounts'], D['grpCountsDM'])
print('KNOWNSET', len(KS), 'NEWOCCSET', len(NO), 'novelset', len(D['novelset']), 'cites', len(X2['cites']))
