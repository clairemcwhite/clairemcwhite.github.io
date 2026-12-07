"""Add a per-array justification for the vertebrate-check Pass/Quarantine label in highlights.html.
Extends const ORTH with the evidence behind each call and shows one line of reasoning
in the expanded view (every repeat array in the side panel, and the highlight summary row).
usage: add_ortholog_reasons_to_highlights.py HIGHLIGHTS_HTML CROSSREF_TSV FILTERING_TSV UNBLINDED_TSV
Run after add_ortholog_class_to_highlights.py; re-runnable."""
import sys, csv, json, os, re
H, X, F, U = (os.path.expanduser(a) for a in sys.argv[1:5])
s = open(H).read()
CODE = {'PASS_CONSERVED_DEEP_VERTEBRATE': 0, 'PASS_CONSERVED_PLACENTAL_MAMMAL': 1, 'PASS_PRIMATE_EXPANSION': 2,
        'PASS_HUMAN_LINEAGE_EXPANSION': 3, 'QUARANTINE_UNCONSERVED_MEDIUM': 4, 'QUARANTINE_UNCONSERVED_DISPERSED_SINGLETON': 4}
MODE = {'strict': 0, 'tol_chain': 1, 'anchor_core': 2}
onsite = {r['key'] for r in csv.DictReader(open(X), delimiter='\t') if r['site_group'] != 'unmatched'}
seqid = {(r['accession'], r['family_idx']): r['seq_id'] for r in csv.DictReader(open(U), delimiter='\t')}
num = lambda x: float(x) if x not in ('', 'nan', 'NA') else 0.0
orth = {}
for r in csv.DictReader(open(F), delimiter='\t'):
    k = f"{seqid.get((r['accession'], r['family_idx']))}_F{r['family_idx']}"
    if k not in onsite: continue
    # [tier, plac, deep, prim, obs outside primates, expected from shuffles, human self-enrichment fold,
    #  high confidence?, spacing, copies, match mode, quarantine subtype (1 = dispersed/singleton)]
    orth[k] = [CODE[r['filter_tier']], f"{r['plac_ret_tol']}/{r['n_placental_orthos']}", f"{r['deep_ret_tol']}/{r['n_deep_orthos']}",
               f"{r['prim_ret_tol']}/{r['n_primate_orthos']}", int(num(r['nonprimate_obs_tol'])), round(num(r['nonprimate_shuf_tol']), 1),
               round(num(r['human_self_fold']), 1), 1 if r['confidence'] == 'high' else 0, r['spacing'], int(r['human_copies']),
               MODE.get(r['match_mode'], 0), 1 if r['filter_tier'].endswith('SINGLETON') else 0]
assert len(orth) == len(onsite), (len(orth), len(onsite))
i = s.find('const ORTH='); j = s.find(';\n', i); assert i > 0
s = s[:i] + 'const ORTH=' + json.dumps(orth, separators=(',', ':')) + s[j:]

WHY = r'''function orthWhy(o){
  const has=x=>!x.endsWith('/0'),none=!has(o[1])&&!has(o[2]);
  const out=[has(o[1])?`${o[1]} placental-mammal`:'',has(o[2])?`${o[2]} deeper-vertebrate`:''].filter(Boolean).join(', ');
  const mm=['',' (matched by physicochemical pattern)',' (matched on the conserved core)'][o[10]];
  const cp=n=>`${n} cop${n===1?'y':'ies'}`,ex=o[5]||'~0';
  const hits=`${cp(o[4])} of the repeat outside primates vs ${ex} expected from shuffled sequence`;
  const seen=/^[1-9]/.test(o[1])||/^[1-9]/.test(o[2]);
  const arr=`${o[7]?'high-confidence ':''}${o[8]} array of ${o[9]} copies, ${o[6]}× enriched over shuffled human sequence`;
  const absent=none?'No non-primate orthologs to test':seen?`Seen in non-primate orthologs (${out}) but no more often than in shuffled sequence (${cp(o[4])} vs ${ex} expected)`:`Absent from non-primate orthologs (${out})`;
  const prim=o[3].split('/');
  if(o[0]===0)return `Found in ${o[2]} deeper-vertebrate and ${o[1]} placental-mammal orthologs${mm}; ${hits}.`;
  if(o[0]===1)return `Found in ${o[1]} placental-mammal orthologs${has(o[2])?` (${o[2]} deeper vertebrates)`:''}${mm}; ${hits}.`;
  if(o[0]===2)return `${absent}; kept in ${o[3]} other primates. Passes as a primate expansion: ${arr}.`;
  if(o[0]===3)return `${absent}; ${prim[1]==='0'?'no other primate ortholog to compare':`not in ${prim[1]==='1'?'the other primate':`the ${prim[1]} other primates`}`}. Passes as a human-lineage expansion: ${arr}.`;
  const why=!o[7]?'a medium-confidence call':(o[8]==='dispersed'&&o[9]<4)?`a dispersed array of only ${o[9]} copies`:`too little enrichment over shuffled human sequence (${o[6]}×)`;
  return `${absent}${o[4]&&!seen?`; ${cp(o[4])} vs ${ex} expected`:''}. Not kept as a lineage expansion: ${why}.`}
const ORTH_Q='Each disordered or mixed repeat array was searched for in Ensembl Compara orthologs from 16 vertebrates (3 primates, 7 other placental mammals, 6 deeper vertebrates) and compared with shuffles of the same segments. Found outside primates: pass. Not found outside primates: pass as a lineage expansion only if it is a high-confidence tandem, periodic or 4+-copy array strongly enriched over shuffled human sequence; otherwise quarantine. Long consensus patterns can miss divergent orthologs, so a quarantine marks a weaker hit, not a false one.';
function orthLine(fid){const o=ORTH[fid];if(!o)return '';
  return `<p class="elmline orthline"><b style="background:${o[0]===4?'var(--strong)':'var(--gray)'}">${ORTH_L[o[0]]}</b>${esc(orthWhy(o))}${qm(ORTH_Q)}</p>`}
'''
if 'function orthWhy(' in s:
    a = s.find('function orthWhy('); b = s.find('function orthLine(', a); b = s.find('}\n', b) + 2
    s = s[:a] + WHY + s[b:]
else:
    old = "const orthOrd="
    assert s.count(old) == 1; s = s.replace(old, WHY + old)
    # table hover: same reasoning as the expanded view
    old = "  const t=`Repeat found in ${o[1]} placental-mammal and ${o[2]} deeper-vertebrate orthologs`+(o[0]===2||o[0]===3?'; lineage-specific array, enriched over shuffled human sequence':o[0]===4?'; weaker hit, not conserved outside primates':'');\n"
    assert s.count(old) == 1; s = s.replace(old, "  const t=orthWhy(o);\n")
    # highlight summary row: label + reason
    old = "if(ORTH[fo])rows.push(['Vertebrate check',orthCell(fo)]);"
    assert s.count(old) == 1
    s = s.replace(old, "if(ORTH[fo])rows.push(['Vertebrate check',`${orthCell(fo)}<br><span style=\"color:var(--gray)\">${esc(orthWhy(ORTH[fo]))}</span>${qm(ORTH_Q)}`]);")
    # every array in the expanded view (the highlighted array already has it in the summary rows)
    old = '<div class="cons">${consHTML(m.c)}</div>\n    ${famLogo(v,m,focused)}'
    assert s.count(old) == 1
    s = s.replace(old, '<div class="cons">${consHTML(m.c)}</div>\n    ${hl?\'\':orthLine(famId(v,m))}\n    ${famLogo(v,m,focused)}')
open(H, 'w').write(s)
from collections import Counter
print('ok', len(orth), Counter(v[0] for v in orth.values()))
