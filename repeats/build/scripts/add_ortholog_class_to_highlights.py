"""Add the vertebrate ortholog pass/quarantine class to highlights.html tables.
usage: add_ortholog_class_to_highlights.py HIGHLIGHTS_HTML CROSSREF_TSV"""
import sys, csv, json, os
H, T = (os.path.expanduser(a) for a in sys.argv[1:3])
s = open(H).read()
CODE = {'PASS_CONSERVED_DEEP_VERTEBRATE': 0, 'PASS_CONSERVED_PLACENTAL_MAMMAL': 1, 'PASS_PRIMATE_EXPANSION': 2,
        'PASS_HUMAN_LINEAGE_EXPANSION': 3, 'QUARANTINE_UNCONSERVED_MEDIUM': 4, 'QUARANTINE_UNCONSERVED_DISPERSED_SINGLETON': 4}
orth = {r['key']: [CODE[r['filter_tier']], r['plac_ret'], r['deep_ret']]
        for r in csv.DictReader(open(T), delimiter='\t') if r['site_group'] != 'unmatched'}
nOtherQ = sum(1 for r in csv.DictReader(open(T), delimiter='\t') if r['site_group'] == 'other' and r['filter_decision'] == 'QUARANTINE')
def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (old[:80], s.count(old)); s = s.replace(old, new)
if 'const ORTH=' in s:  # re-run: replace data only
    i = s.find('const ORTH='); j = s.find(';\n', i); s = s[:i] + 'const ORTH=' + json.dumps(orth, separators=(',', ':')) + s[j:]
else:
    helper = ('const ORTH=' + json.dumps(orth, separators=(',', ':')) + ';\n'
      "const ORTH_L=['Pass · vertebrates','Pass · mammals','Pass · primate expansion','Pass · human-lineage expansion','Quarantine'];\n"
      "const orthOrd=fid=>{const o=ORTH[fid];return o?o[0]:9};\n"
      "function orthCell(fid){const o=ORTH[fid];if(!o)return '<span style=\"color:var(--gray)\" title=\"Structured context; not checked\">—</span>';\n"
      "  const t=`Repeat found in ${o[1]} placental-mammal and ${o[2]} deeper-vertebrate orthologs`+(o[0]===2||o[0]===3?'; lineage-specific array, enriched over shuffled human sequence':o[0]===4?'; weaker hit, not conserved outside primates':'');\n"
      "  return `<span title=\"${esc(t)}\" style=\"white-space:nowrap;${o[0]===4?'font-weight:600;color:var(--strong)':'color:var(--gray)'}\">${ORTH_L[o[0]]}</span>`}\n")
    rep('const ELM3=', helper + 'const ELM3=')
    # novel table: ELM column -> vertebrate check
    rep('<th data-k="10">ELM</th>', '<th data-k="13">Vertebrate check</th>')
    rep("<td>${r[10]<0?'':esc(ELM3[r[10]][0])}</td></tr>`).join('')};", "<td>${orthCell(r[0])}</td></tr>`).join('')};")
    rep("function initNovelSet(){\n", "function initNovelSet(){\n  DATA.novelset.forEach(r=>r[13]=orthOrd(r[0]));\n")
    rep("{const k=+th.dataset.k;nsSort=nsSort.k===k?{k,d:-nsSort.d}:{k,d:k>=4&&k!==7&&k!==8?-1:1};draw()}",
        "{const k=+th.dataset.k;nsSort=nsSort.k===k?{k,d:-nsSort.d}:{k,d:k>=4&&k!==7&&k!==8&&k!==13?-1:1};draw()}")
    # PTM table
    rep('<th>Context</th><th>Group</th><th></th>', '<th>Context</th><th>Group</th><th>Vertebrate check</th><th></th>')
    rep('<td><b style="color:${g.c};font-weight:600">${esc(g.label)}</b></td><td><button class="mbtn"',
        '<td><b style="color:${g.c};font-weight:600">${esc(g.label)}</b></td><td>${orthCell(r[0])}</td><td><button class="mbtn"')
    rep('<tr><td colspan="8" style="color:var(--gray)">Showing the first 400', '<tr><td colspan="9" style="color:var(--gray)">Showing the first 400')
    # functional-region table
    rep('<th>UniProt region</th><th>Context</th><th>Class</th></tr>', '<th>UniProt region</th><th>Context</th><th>Class</th><th>Vertebrate check</th></tr>')
    rep(":`<b style=\"color:${HL_GROUPS[FC[r[11]]].c};font-weight:600\">${esc(HL_GROUPS[FC[r[11]]].label)}</b>`}</td></tr>`).join('')};",
        ":`<b style=\"color:${HL_GROUPS[FC[r[11]]].c};font-weight:600\">${esc(HL_GROUPS[FC[r[11]]].label)}</b>`}</td><td>${orthCell(r[0])}</td></tr>`).join('')};")
    # detail panel: say when a highlighted array is a weaker hit
    rep("if(gc&&gc[0]===3)rows.unshift(['Why Other',esc(DATA.otherReasons[gc[2]])]);}",
        "if(gc&&gc[0]===3)rows.unshift(['Why Other',esc(DATA.otherReasons[gc[2]])]);const fo=`${h.sid}_F${h.f}`;if(ORTH[fo])rows.push(['Vertebrate check',orthCell(fo)]);}")
# Other note: name the weaker hits
_i = s.find("${qm('Reasons a repeat array is Other:")
if _i < 0:
    sys.exit("Other-note marker not found: the page has changed since this script was written; nothing written.")
old_q = s[_i:]
old_q = old_q[:old_q.find("')}</p>`;") + 9]
new_q = ("${qm('Reasons a repeat array is Other: compositional bias, low complexity, a generic motif only, a motif below the fixed-offset threshold, too few copies to call, or a structured context. A protein with several arrays can fall in more than one group.')} "
         f"{nOtherQ:,} of them are weaker hits: medium-confidence or two-to-three-copy dispersed arrays not found in non-primate vertebrate orthologs."
         "${qm('Vertebrate check: each disordered or mixed repeat array was matched in Ensembl Compara orthologs from 16 vertebrates (3 primates, 7 other placental mammals, 6 deeper vertebrates) and compared with shuffles of the same disordered segment. Arrays found outside primates pass. High-confidence tandem or many-copy arrays restricted to primates or humans pass as lineage expansions. The rest are quarantined. Long, many-position consensus patterns can miss divergent orthologs, so a quarantine marks a weaker hit, not a false one.')}</p>`;")
s = s.replace(old_q, new_q, 1)
open(H, 'w').write(s)
print('ok', len(orth), 'other quarantined', nOtherQ)
