#!/usr/bin/env python3
"""Add the cross-species line (eggNOG orthologs in ten species) to ../highlights.html.

Embeds `const XS={array_id:[badge, sentence]}` for the human disordered/mixed arrays, plus XS_Q (the rule) and
xsLine(), and shows it under the vertebrate check: in the expanded side panel and in the summary rows of a
highlighted array. Re-runnable: on a page that already has XS it replaces only the data.
usage (from repeats/build): python3 scripts/add_xspecies_to_highlights.py
"""
import csv, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import viewer_xspecies as vx

BUILD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = os.path.join(BUILD, '..', 'highlights.html')
SUMMARY = os.path.join(BUILD, vx.SUMMARY)
ARRAYS = os.path.join(BUILD, 'results', 'screen_idr100', 'disordered_repeats_unblinded.tsv')

sid = {}
with open(ARRAYS, encoding='utf-8') as f:
    for r in csv.DictReader(f, delimiter='\t'):
        sid[(r['accession'], r['family_idx'])] = (r['seq_id'], r['consensus'])
xs = {}
with open(SUMMARY, encoding='utf-8') as f:
    for r in csv.DictReader(f, delimiter='\t'):
        if r['species'] != 'human':
            continue
        s, cons = sid[(r['accession'], r['family_idx'])]
        assert cons == r['consensus'], (r['accession'], r['family_idx'])
        xs[f"{s}_F{r['family_idx']}"] = list(vx.sentence(r))

html = open(PAGE, encoding='utf-8').read()
data = 'const XS=' + json.dumps(xs, separators=(',', ':'), ensure_ascii=False) + ';'
if 'const XS=' in html:
    html = re.sub(r'const XS=\{.*?\};', lambda m: data, html, count=1, flags=re.S)
else:
    rule = json.dumps(vx.RULE, ensure_ascii=False)
    anchor = 'function orthLine(fid){'
    assert html.count(anchor) == 1, 'orthLine not found'
    block = (data + '\nconst XS_Q=' + rule + ';\n'
             "function xsLine(fid){const x=XS[fid];if(!x)return '';\n"
             "  return `<p class=\"elmline xsline\"><b style=\"background:var(--gray)\">${x[0]||'Across species'}</b>"
             "${esc(x[1])}${qm(XS_Q)}</p>`}\n")
    html = html.replace(anchor, block + anchor, 1)
    old = "    ${hl?'':orthLine(famId(v,m))}\n"
    assert html.count(old) == 1, 'side-panel orthLine call not found'
    html = html.replace(old, old + "    ${hl?'':xsLine(famId(v,m))}\n")
    old = "if(ORTH[fo])rows.push(['Vertebrate check',`${orthCell(fo)}<br><span style=\"color:var(--gray)\">${esc(orthWhy(ORTH[fo]))}</span>${qm(ORTH_Q)}`]);"
    assert html.count(old) == 1, 'summary Vertebrate check row not found'
    html = html.replace(old, old + "if(XS[fo])rows.push(['Across species',`${XS[fo][0]?`<b>${esc(XS[fo][0])}</b><br>`:''}"
                                   "<span style=\"color:var(--gray)\">${esc(XS[fo][1])}</span>${qm(XS_Q)}`]);")
open(PAGE, 'w', encoding='utf-8').write(html)
print(f'{len(xs):,} human arrays; found beyond human in {sum(1 for v in xs.values() if v[0]):,}')
