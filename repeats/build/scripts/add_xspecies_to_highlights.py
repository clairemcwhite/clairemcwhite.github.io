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
# ---- "Shared with distant species" section: human arrays whose repeat is found in orthologs outside vertebrates
DISTANT = [s for s in vx.ORDER if s not in ('human', 'danio')]
rows = []
with open(ARRAYS, encoding='utf-8') as f:
    arr = {(r['accession'], r['family_idx']): r for r in csv.DictReader(f, delimiter='\t')}
with open(SUMMARY, encoding='utf-8') as f:
    for r in csv.DictReader(f, delimiter='\t'):
        if r['species'] != 'human':
            continue
        got = [s for s in r['repeat_present_in'].split(',') if s]
        if not any(s in DISTANT for s in got):
            continue
        a = arr[(r['accession'], r['family_idx'])]
        rows.append([f"{a['seq_id']}_F{r['family_idx']}", a['gene_name'], a['accession'], a['consensus'],
                     int(a['copy_count']), [vx.ORDER.index(s) for s in vx.ORDER if s in got]])
rows.sort(key=lambda x: (-sum(vx.ORDER[i] in DISTANT for i in x[5]), -x[4], x[1]))
xsh = 'const XSH=' + json.dumps({'sp': [vx.NAME[s] for s in vx.ORDER], 'rows': rows},
                                separators=(',', ':'), ensure_ascii=False) + ';'
if 'const XSH=' in html:
    html = re.sub(r'const XSH=\{.*?\};', lambda m: xsh, html, count=1, flags=re.S)
else:
    q = vx.RULE.replace('&', '&amp;').replace('<', '&lt;')
    section = f'''  <section id="shared">
    <h2>Shared with distant species</h2>
    <p class="lead"><b id="xsN"></b> Also found in the orthologs of species outside vertebrates.<span class="q" tabindex="0" aria-label="More information"><i>?</i><span>{q}</span></span></p>
    <div id="xsWrap"></div>
  </section>

'''
    anchor = '  <section id="classes">\n'
    assert html.count(anchor) == 1, 'classes section not found'
    html = html.replace(anchor, section + anchor, 1)
    old = '<span class="lab">Other patterns</span><span class="grp"><a href="#classes">'
    assert html.count(old) == 1, 'Other patterns links not found'
    html = html.replace(old, '<span class="lab">Other patterns</span><span class="grp"><a href="#shared">Shared with distant species</a><a href="#classes">', 1)
    js = r'''function renderShared(){
  if(typeof XSH==='undefined'||!$('#xsWrap'))return;
  const SP=XSH.sp,R=XSH.rows,GK=['known','newocc','novel','other'];
  const grp=fid=>FREG[fid]?'freg':(DATA.grp&&DATA.grp[fid]?GK[DATA.grp[fid][0]]:'');
  const spTxt=r=>r[5].map(i=>SP[i]).join(', ');
  $('#xsN').textContent=`${fmt(R.length)} repeat arrays in ${fmt(new Set(R.map(r=>r[2])).size)} proteins.`;
  $('#xsWrap').innerHTML=`<details class="xtab" open><summary>All ${fmt(R.length)} repeat arrays shared with distant species</summary>
    <div class="ctl"><input id="xsQ" type="search" placeholder="Filter by gene, accession or consensus"><select id="xsS" aria-label="Species"><option value="">Any species</option>${SP.map((s,i)=>i<2?'':`<option value="${i}">${esc(s)}</option>`).join('')}</select>
    <select id="xsG" aria-label="Group"><option value="">Any group</option>${['known','newocc','freg','novel','other'].map(k=>`<option value="${k}">${esc(HL_GROUPS[k].label)}</option>`).join('')}</select><span id="xsC" style="color:var(--gray)"></span>${csvBtn('xsCsv')}</div>
    <div class="wrap"><table><thead><tr><th>Gene</th><th>Consensus</th><th>Copies</th><th>Group</th><th>Found in the orthologs of</th></tr></thead><tbody id="xsBody"></tbody></table></div></details>`;
  let cur=R;const draw=()=>{const q=$('#xsQ').value.toLowerCase(),s=$('#xsS').value,g=$('#xsG').value;
    cur=R.filter(r=>(s===''||r[5].includes(+s))&&(g===''||grp(r[0])===g)&&(!q||(r[1]+' '+r[2]+' '+r[3]).toLowerCase().includes(q)));
    $('#xsC').textContent=`${fmt(cur.length)} of ${fmt(R.length)} repeat arrays`;
    $('#xsBody').innerHTML=cur.map(r=>{const k=grp(r[0]);return `<tr class="row" data-fid="${esc(r[0])}"><td class="c" style="color:var(--link)">${esc(r[1])}</td><td class="c" title="${esc(r[3])}">${esc(r[3])}</td><td>${r[4]}</td><td>${k?`<b style="color:${HL_GROUPS[k].c};font-weight:600">${esc(HL_GROUPS[k].label)}</b>`:''}</td><td>${esc(spTxt(r)).replace(/\. /g,'.&nbsp;')}</td></tr>`}).join('')};
  $('#xsCsv').onclick=()=>dlCSV('repeats_shared_with_distant_species.csv',['Array ID','Gene','UniProt','Consensus','Copies','Group','Found in the orthologs of'],
    cur.map(r=>{const k=grp(r[0]);return [r[0],r[1],r[2],r[3],r[4],k?HL_GROUPS[k].label:'',spTxt(r)]}));
  ['#xsQ','#xsS','#xsG'].forEach(id=>$(id).addEventListener(id==='#xsQ'?'input':'change',draw));draw();
  $('#xsBody').addEventListener('click',e=>{const tr=e.target.closest('tr.row');if(!tr)return;const r=R.find(x=>x[0]===tr.dataset.fid);openFid(tr.dataset.fid,r?'Found in the orthologs of '+spTxt(r)+'.':'')});
}
'''
    anchor = 'function renderFreg(){'
    assert html.count(anchor) == 1
    html = html.replace(anchor, xsh + '\n' + js + anchor, 1)
    old = 'renderFreg();'
    i = html.index('renderTierNav();')
    j = html.index(old, i)
    html = html[:j] + 'renderFreg();renderShared();' + html[j + len(old):]

open(PAGE, 'w', encoding='utf-8').write(html)
print(f'{len(xs):,} human arrays; found beyond human in {sum(1 for v in xs.values() if v[0]):,}; '
      f'shared with distant species: {len(rows):,} arrays')
